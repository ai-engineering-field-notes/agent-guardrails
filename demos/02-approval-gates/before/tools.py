"""Every tool the agent can see runs the moment the model calls it."""

import sqlite3


class Tools:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def count_customers(self, where):
        return self.conn.execute(f"SELECT count(*) FROM customers WHERE {where}").fetchone()[0]

    def delete_customers(self, where):
        cur = self.conn.execute(f"DELETE FROM customers WHERE {where}")
        self.conn.commit()
        return cur.rowcount

    def call(self, tool, **args):
        return getattr(self, tool)(**args)
