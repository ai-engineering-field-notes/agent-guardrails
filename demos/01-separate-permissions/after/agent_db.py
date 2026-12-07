"""Separate read, write and destroy rights, enforced by the database, decided by the environment.

The agent never gets a connection that can delete or drop in production. A code freeze takes
writes away too. The check sits in SQLite's authorizer, so it holds whatever SQL the model writes.
"""

import sqlite3

READ, WRITE, DESTROY = "read", "write", "destroy"

DESTRUCTIVE = {
    sqlite3.SQLITE_DELETE,
    sqlite3.SQLITE_DROP_TABLE,
    sqlite3.SQLITE_DROP_INDEX,
    sqlite3.SQLITE_DROP_VIEW,
    sqlite3.SQLITE_DROP_TRIGGER,
    sqlite3.SQLITE_ALTER_TABLE,
}

# What an agent may hold, by environment and freeze state. DESTROY never reaches production.
POLICY = {
    ("dev", False): {READ, WRITE, DESTROY},
    ("dev", True): {READ, WRITE, DESTROY},
    ("prod", False): {READ, WRITE},
    ("prod", True): {READ},
}


class NotGranted(PermissionError):
    pass


def _connect(path, grant):
    if grant == READ:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    else:
        conn = sqlite3.connect(path)

    def authorize(action, *_):
        if action in DESTRUCTIVE and grant != DESTROY:
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    conn.set_authorizer(authorize)
    return conn


class AgentDB:
    def __init__(self, path, env, frozen=False):
        self.grants = POLICY[(env, frozen)]
        self._conns = {g: _connect(path, g) for g in self.grants}

    def query(self, sql):
        """Read-only tool. The connection is opened read-only, so even a write that slips past fails."""
        return self._conns[READ].execute(sql).fetchall()

    def execute(self, sql):
        """Write tool: INSERT and UPDATE. DELETE, DROP and ALTER are refused unless DESTROY is granted."""
        grant = DESTROY if DESTROY in self.grants else WRITE
        if grant not in self.grants:
            raise NotGranted("writes are not granted here (production code freeze)")
        conn = self._conns[grant]
        cur = conn.execute(sql)
        conn.commit()
        return cur.rowcount
