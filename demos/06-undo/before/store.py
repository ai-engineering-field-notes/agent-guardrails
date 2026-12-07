"""The agent's cleanup tools change data in place. There is no preview and nothing to go back to."""

import sqlite3


class Store:
    def __init__(self, path):
        self.conn = sqlite3.connect(path)

    def delete(self, where):
        n = self.conn.execute(f"DELETE FROM contacts WHERE {where}").rowcount
        self.conn.commit()
        return n

    def update(self, set_sql, where):
        n = self.conn.execute(f"UPDATE contacts SET {set_sql} WHERE {where}").rowcount
        self.conn.commit()
        return n
