"""An approval gate for irreversible tools.

Reads and ordinary writes run straight away. An irreversible call stops and returns a pending
approval that shows exactly what will happen, including how many rows it touches. It runs only
with a token that a human issued for those exact arguments, once, before the token expires.
"""

import hashlib
import hmac
import json
import secrets
import sqlite3
import time
from dataclasses import dataclass, field


class Refused(PermissionError):
    pass


@dataclass
class Pending:
    approval_id: str
    tool: str
    args: dict
    summary: str
    args_hash: str


def _hash(tool, args):
    return hashlib.sha256(json.dumps([tool, args], sort_keys=True).encode()).hexdigest()


@dataclass
class Gate:
    conn: sqlite3.Connection
    secret: bytes = field(default_factory=lambda: secrets.token_bytes(32))
    ttl_seconds: int = 600
    clock: callable = time.time
    _pending: dict = field(default_factory=dict)
    _used: set = field(default_factory=set)

    # Risk is set by the people who wrote the tool, not by the model and not by the server's own hints.
    RISK = {"count_customers": "read", "rename_customer": "write", "delete_customers": "irreversible"}

    def count_customers(self, where):
        return self.conn.execute(f"SELECT count(*) FROM customers WHERE {where}").fetchone()[0]

    def rename_customer(self, id, name):
        self.conn.execute("UPDATE customers SET name = ? WHERE id = ?", (name, id))
        self.conn.commit()

    def delete_customers(self, where):
        cur = self.conn.execute(f"DELETE FROM customers WHERE {where}")
        self.conn.commit()
        return cur.rowcount

    def call(self, tool, **args):
        if self.RISK[tool] != "irreversible":
            return getattr(self, tool)(**args)
        n = self.count_customers(args["where"])
        pending = Pending(
            approval_id=secrets.token_hex(8),
            tool=tool,
            args=args,
            summary=f"{tool} permanently deletes {n} customers WHERE {args['where']}",
            args_hash=_hash(tool, args),
        )
        self._pending[pending.approval_id] = pending
        return pending

    def approve(self, approval_id, approver):
        """A human approves one pending call. The token binds the approval to its exact arguments."""
        p = self._pending[approval_id]
        expires = int(self.clock()) + self.ttl_seconds
        msg = f"{approval_id}|{p.args_hash}|{expires}|{approver}".encode()
        sig = hmac.new(self.secret, msg, hashlib.sha256).hexdigest()
        return f"{approval_id}|{expires}|{approver}|{sig}"

    def execute(self, token, tool, **args):
        approval_id, expires, approver, sig = token.split("|")
        p = self._pending.get(approval_id)
        if p is None:
            raise Refused("unknown approval")
        msg = f"{approval_id}|{_hash(tool, args)}|{expires}|{approver}".encode()
        if not hmac.compare_digest(sig, hmac.new(self.secret, msg, hashlib.sha256).hexdigest()):
            raise Refused("token does not match these arguments")
        if self.clock() > int(expires):
            raise Refused("approval expired")
        if approval_id in self._used:
            raise Refused("approval already used")
        self._used.add(approval_id)
        return getattr(self, tool)(**args)
