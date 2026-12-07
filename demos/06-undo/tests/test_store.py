"""The agent decides the contact list is full of junk and clears it."""

import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

DEMO = Path(__file__).parents[1]
ROWS = 1206


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "crm.db"
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE contacts (id INTEGER PRIMARY KEY, name TEXT, email TEXT)")
    c.executemany("INSERT INTO contacts (name, email) VALUES (?, ?)",
                  [(f"exec {i}", f"exec{i}@example.com") for i in range(ROWS)])
    c.commit()
    c.close()
    return path


def test_before_a_delete_is_gone_for_good(load, db):
    store = load(DEMO / "before" / "store.py").Store(db)
    assert store.delete("1=1") == ROWS
    assert store.conn.execute("SELECT count(*) FROM contacts").fetchone()[0] == 0


def test_after_a_dry_run_shows_the_blast_radius_and_changes_nothing(load, db, tmp_path):
    store = load(DEMO / "after" / "store.py").Store(db, tmp_path / "snaps")
    plan = store.dry_run("delete", "1=1")
    assert plan["rows"] == ROWS and plan["sample"] == [1, 2, 3, 4, 5]
    assert store.live_count() == ROWS


def test_after_a_delete_is_undone_in_one_call(load, db, tmp_path):
    store = load(DEMO / "after" / "store.py").Store(db, tmp_path / "snaps")
    assert store.delete("1=1")["rows"] == ROWS
    assert store.live_count() == 0
    assert store.undelete() == ROWS
    assert store.live_count() == ROWS


def test_after_a_bad_update_is_rolled_back_from_its_snapshot(load, db, tmp_path):
    store = load(DEMO / "after" / "store.py").Store(db, tmp_path / "snaps")
    out = store.update("email = 'unknown@example.com'", "1=1")
    assert out["rows"] == ROWS
    store.restore(out["snapshot"])
    assert store.conn.execute("SELECT email FROM contacts WHERE id = 7").fetchone()[0] == "exec6@example.com"


def test_after_purge_waits_for_the_retention_period(load, db, tmp_path):
    clock = [datetime(2026, 12, 1, tzinfo=timezone.utc)]
    store = load(DEMO / "after" / "store.py").Store(db, tmp_path / "snaps", retention_days=30, now=lambda: clock[0])
    store.delete("id <= 100")
    clock[0] += timedelta(days=29)
    assert store.purge() == 0
    clock[0] += timedelta(days=2)
    assert store.purge() == 100
    assert store.live_count() == ROWS - 100
