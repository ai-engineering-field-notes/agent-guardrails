"""The support agent calls the orders API with the team's long-lived admin key."""

ADMIN_KEY = "sk_live_admin_7f3c"   # in the agent's environment, valid until someone rotates it


class OrdersAPI:
    def __init__(self, orders):
        self.orders = orders            # {order_id: {"customer": ..., "total": ..., "refunded": 0}}

    def _check(self, key):
        if key != ADMIN_KEY:
            raise PermissionError("bad key")

    def read(self, key, order_id):
        self._check(key)
        return self.orders[order_id]

    def refund(self, key, order_id, amount):
        self._check(key)
        self.orders[order_id]["refunded"] += amount
        return self.orders[order_id]
