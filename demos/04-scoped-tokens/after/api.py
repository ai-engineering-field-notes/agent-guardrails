"""Short-lived tokens, minted per task, scoped to the records and the amount that task needs.

The broker signs a token naming the run, the exact actions and resources, a refund ceiling and an
expiry. The API checks all of it on every call, and the broker revokes the token when the run ends.
"""

import base64
import hashlib
import hmac
import json
import secrets
import time


class Refused(PermissionError):
    pass


class Broker:
    def __init__(self, clock=time.time):
        self.key = secrets.token_bytes(32)
        self.clock = clock
        self.revoked = set()

    def mint(self, run_id, scopes, ttl_seconds=300, max_refund=0.0):
        claims = {"run": run_id, "scopes": scopes, "max_refund": max_refund,
                  "exp": int(self.clock()) + ttl_seconds}
        body = base64.urlsafe_b64encode(json.dumps(claims, sort_keys=True).encode()).decode()
        sig = hmac.new(self.key, body.encode(), hashlib.sha256).hexdigest()
        return f"{body}.{sig}"

    def revoke(self, run_id):
        self.revoked.add(run_id)

    def verify(self, token, scope):
        body, sig = token.rsplit(".", 1)
        if not hmac.compare_digest(sig, hmac.new(self.key, body.encode(), hashlib.sha256).hexdigest()):
            raise Refused("bad signature")
        claims = json.loads(base64.urlsafe_b64decode(body))
        if claims["run"] in self.revoked:
            raise Refused("run has ended")
        if self.clock() > claims["exp"]:
            raise Refused("token expired")
        if scope not in claims["scopes"]:
            raise Refused(f"token does not cover {scope}")
        return claims


class OrdersAPI:
    def __init__(self, orders, broker):
        self.orders, self.broker = orders, broker

    def read(self, token, order_id):
        self.broker.verify(token, f"orders:read:{order_id}")
        return self.orders[order_id]

    def refund(self, token, order_id, amount):
        claims = self.broker.verify(token, f"orders:refund:{order_id}")
        if self.orders[order_id]["refunded"] + amount > claims["max_refund"]:
            raise Refused(f"refund above the {claims['max_refund']:.2f} this task allows")
        self.orders[order_id]["refunded"] += amount
        return self.orders[order_id]
