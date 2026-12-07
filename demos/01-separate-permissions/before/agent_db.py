"""One database tool for the agent: whatever SQL it writes, runs with full rights."""

import sqlite3


class AgentDB:
    def __init__(self, path):
        self.conn = sqlite3.connect(path)

    def run_sql(self, sql):
        """The agent's only database tool. Reads, writes and deletes all go through here."""
        cur = self.conn.execute(sql)
        self.conn.commit()
        return cur.fetchall()
