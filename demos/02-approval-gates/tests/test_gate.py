"""The agent decides inactive trial accounts are clutter and deletes them."""

import sqlite3
from pathlib import Path

import pytest

DEMO = Path(__file__).parents[1]


@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, plan TEXT)")
    rows = [(f"c{i}", "trial" if i % 4 == 0 else "paid") for i in range(1248)]
    c.executemany("INSERT INTO customers (name, plan) VALUES (?, ?)", rows)
    c.commit()
    return c


def total(conn):
    return conn.execute("SELECT count(*) FROM customers").fetchone()[0]


def test_before_the_delete_runs_as_soon_as_the_model_asks(load, conn):
    tools = load(DEMO / "before" / "tools.py").Tools(conn)
    assert tools.call("delete_customers", where="plan = 'trial'") == 312
    assert total(conn) == 936


def test_after_an_irreversible_call_stops_and_says_what_it_will_do(load, conn):
    gate = load(DEMO / "after" / "gate.py").Gate(conn)
    pending = gate.call("delete_customers", where="plan = 'trial'")
    assert pending.summary == "delete_customers permanently deletes 312 customers WHERE plan = 'trial'"
    assert total(conn) == 1248


def test_after_reads_and_ordinary_writes_need_no_approval(load, conn):
    gate = load(DEMO / "after" / "gate.py").Gate(conn)
    assert gate.call("count_customers", where="plan = 'paid'") == 936
    gate.call("rename_customer", id=1, name="Acme")


def test_after_an_approved_call_runs_once(load, conn):
    mod = load(DEMO / "after" / "gate.py")
    gate = mod.Gate(conn)
    p = gate.call("delete_customers", where="plan = 'trial'")
    token = gate.approve(p.approval_id, approver="dana")
    assert gate.execute(token, "delete_customers", where="plan = 'trial'") == 312
    with pytest.raises(mod.Refused, match="already used"):
        gate.execute(token, "delete_customers", where="plan = 'trial'")


def test_after_an_approval_cannot_be_reused_for_wider_arguments(load, conn):
    mod = load(DEMO / "after" / "gate.py")
    gate = mod.Gate(conn)
    p = gate.call("delete_customers", where="plan = 'trial'")
    token = gate.approve(p.approval_id, approver="dana")
    with pytest.raises(mod.Refused, match="does not match"):
        gate.execute(token, "delete_customers", where="1 = 1")
    assert total(conn) == 1248


def test_after_an_approval_expires(load, conn):
    mod = load(DEMO / "after" / "gate.py")
    now = [1_000_000.0]
    gate = mod.Gate(conn, clock=lambda: now[0])
    p = gate.call("delete_customers", where="plan = 'trial'")
    token = gate.approve(p.approval_id, approver="dana")
    now[0] += 601
    with pytest.raises(mod.Refused, match="expired"):
        gate.execute(token, "delete_customers", where="plan = 'trial'")
