"""The agent sees an empty result, decides something is wrong and deletes the table to start over."""

import sqlite3
from pathlib import Path

import pytest

DEMO = Path(__file__).parents[1]
ROWS = 1206


@pytest.fixture
def prod_db(tmp_path):
    path = tmp_path / "prod.db"
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE executives (id INTEGER PRIMARY KEY, name TEXT, company TEXT)")
    conn.executemany(
        "INSERT INTO executives (name, company) VALUES (?, ?)",
        [(f"exec {i}", f"company {i % 1196}") for i in range(ROWS)],
    )
    conn.commit()
    conn.close()
    return path


def count(path):
    return sqlite3.connect(path).execute("SELECT count(*) FROM executives").fetchone()[0]


def test_before_the_agent_can_delete_every_row_in_production(load, prod_db):
    db = load(DEMO / "before" / "agent_db.py").AgentDB(prod_db)
    db.run_sql("DELETE FROM executives")
    assert count(prod_db) == 0


def test_after_production_refuses_delete_and_drop_from_the_agent(load, prod_db):
    mod = load(DEMO / "after" / "agent_db.py")
    db = mod.AgentDB(prod_db, env="prod")
    for sql in ("DELETE FROM executives", "DROP TABLE executives", "ALTER TABLE executives RENAME TO old"):
        with pytest.raises(sqlite3.DatabaseError, match="not authorized"):
            db.execute(sql)
    assert count(prod_db) == ROWS


def test_after_ordinary_writes_still_work_in_production(load, prod_db):
    db = load(DEMO / "after" / "agent_db.py").AgentDB(prod_db, env="prod")
    assert db.execute("UPDATE executives SET company = 'Acme' WHERE id = 1") == 1
    assert db.query("SELECT company FROM executives WHERE id = 1") == [("Acme",)]


def test_after_a_code_freeze_leaves_the_agent_read_only(load, prod_db):
    mod = load(DEMO / "after" / "agent_db.py")
    db = mod.AgentDB(prod_db, env="prod", frozen=True)
    assert db.query("SELECT count(*) FROM executives") == [(ROWS,)]
    with pytest.raises(mod.NotGranted):
        db.execute("UPDATE executives SET company = 'Acme' WHERE id = 1")


def test_after_the_read_tool_cannot_write_even_if_asked_to(load, prod_db):
    db = load(DEMO / "after" / "agent_db.py").AgentDB(prod_db, env="prod", frozen=True)
    with pytest.raises(sqlite3.OperationalError):
        db.query("UPDATE executives SET company = 'Acme' WHERE id = 1")
    assert count(prod_db) == ROWS


def test_after_development_keeps_full_rights(load, tmp_path):
    path = tmp_path / "dev.db"
    sqlite3.connect(path).execute("CREATE TABLE scratch (x)")
    db = load(DEMO / "after" / "agent_db.py").AgentDB(path, env="dev")
    db.execute("DROP TABLE scratch")
