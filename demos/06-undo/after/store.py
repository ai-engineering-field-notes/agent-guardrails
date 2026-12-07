"""Three ways back: a dry run before, a snapshot during, and soft delete after.

- dry_run shows what a change would do and changes nothing.
- Every applied change takes a snapshot first (SQLite's online backup), so one call restores it.
- delete only marks rows. purge removes marked rows once they are older than the retention period.
"""

import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path


class Store:
    def __init__(self, path, snapshot_dir, retention_days=30, now=lambda: datetime.now(timezone.utc)):
        self.path, self.snapshot_dir = Path(path), Path(snapshot_dir)
        self.snapshot_dir.mkdir(parents=True, exist_ok=True)
        self.retention, self.now = timedelta(days=retention_days), now
        self.conn = sqlite3.connect(path)
        cols = [r[1] for r in self.conn.execute("PRAGMA table_info(contacts)")]
        if "deleted_at" not in cols:
            self.conn.execute("ALTER TABLE contacts ADD COLUMN deleted_at TEXT")
            self.conn.commit()

    LIVE = "deleted_at IS NULL"

    def dry_run(self, action, where):
        rows = self.conn.execute(f"SELECT id FROM contacts WHERE {self.LIVE} AND ({where})").fetchall()
        return {"action": action, "rows": len(rows), "sample": [r[0] for r in rows[:5]]}

    def snapshot(self, label):
        name = f"{self.now():%Y%m%dT%H%M%S%f}-{label}.db"
        target = sqlite3.connect(self.snapshot_dir / name)
        self.conn.backup(target)
        target.close()
        return name

    def restore(self, name):
        source = sqlite3.connect(self.snapshot_dir / name)
        source.backup(self.conn)
        source.close()

    def delete(self, where):
        snap = self.snapshot("delete")
        n = self.conn.execute(
            f"UPDATE contacts SET deleted_at = ? WHERE {self.LIVE} AND ({where})", (self.now().isoformat(),)
        ).rowcount
        self.conn.commit()
        return {"rows": n, "snapshot": snap}

    def undelete(self, where="1=1"):
        n = self.conn.execute(f"UPDATE contacts SET deleted_at = NULL WHERE deleted_at IS NOT NULL AND ({where})").rowcount
        self.conn.commit()
        return n

    def update(self, set_sql, where):
        snap = self.snapshot("update")
        n = self.conn.execute(f"UPDATE contacts SET {set_sql} WHERE {self.LIVE} AND ({where})").rowcount
        self.conn.commit()
        return {"rows": n, "snapshot": snap}

    def purge(self):
        """Hard delete, only for rows soft-deleted longer ago than the retention period."""
        cutoff = (self.now() - self.retention).isoformat()
        n = self.conn.execute("DELETE FROM contacts WHERE deleted_at IS NOT NULL AND deleted_at < ?", (cutoff,)).rowcount
        self.conn.commit()
        return n

    def live_count(self):
        return self.conn.execute(f"SELECT count(*) FROM contacts WHERE {self.LIVE}").fetchone()[0]
