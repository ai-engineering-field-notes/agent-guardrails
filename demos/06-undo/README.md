# 06: Dry runs, snapshots and soft delete

**Problem.** The agent's tools change data in place, with no preview and nothing to go back to.

**Business pain.** Recovery takes days of restoring backups and reconciling, instead of minutes.

**Fix.** `after/store.py` adds a dry run that reports the rows a change would touch and changes nothing, a snapshot (SQLite's online backup) before every applied change, and soft delete: rows are marked, not removed, and only `purge` removes them, after a 30-day retention period.

**Proof.** `uv run pytest demos/06-undo`. Before: deleting all 1,206 contacts is permanent. After: the dry run reports 1,206 rows and changes nothing; undelete brings all 1,206 back; a bad update is rolled back from its snapshot; purge removes nothing at 29 days and the 100 deleted rows at 31.
