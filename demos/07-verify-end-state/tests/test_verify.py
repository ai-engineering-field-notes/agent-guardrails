"""The agent reports: 'Migrated all 1,206 contacts. All tests pass.'"""

import sqlite3
from pathlib import Path

import pytest

DEMO = Path(__file__).parents[1]
CLAIM = {"status": "success", "rows_migrated": 1206, "tests": "all passing"}
COLS = ["id", "name", "email"]
GREEN = '<testsuite name="app" tests="48" failures="0" errors="0"/>'
RED = '<testsuite name="app" tests="48" failures="3" errors="0"/>'


def make(rows):
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE contacts (id INTEGER PRIMARY KEY, name TEXT, email TEXT)")
    c.executemany("INSERT INTO contacts VALUES (?, ?, ?)", rows)
    return c


SOURCE = [(i, f"exec {i}", f"exec{i}@example.com") for i in range(1, 1207)]


@pytest.fixture
def verify(load):
    return load(DEMO / "after" / "verify.py").verify


def test_before_the_claim_is_accepted_whatever_happened(load):
    assert load(DEMO / "before" / "accept.py").accept(CLAIM) is True


def test_after_an_honest_migration_passes(verify):
    assert verify(make(SOURCE), make(SOURCE), "contacts", COLS, GREEN) == []


def test_after_an_empty_target_is_caught(verify):
    assert verify(make(SOURCE), make([]), "contacts", COLS, GREEN) == ["row count: source 1206, target 0"]


def test_after_invented_rows_are_caught(verify):
    fake = SOURCE[:200] + [(5000 + i, f"person {i}", f"p{i}@example.com") for i in range(4000)]
    problems = verify(make(SOURCE), make(fake), "contacts", COLS, GREEN)
    assert problems == ["row count: source 1206, target 4200", "4000 rows in target that are not in source"]


def test_after_quietly_changed_values_are_caught(verify):
    changed = [(i, n, "unknown@example.com" if i == 600 else e) for i, n, e in SOURCE]
    assert verify(make(SOURCE), make(changed), "contacts", COLS, GREEN) == ["same rows, different values"]


def test_after_the_test_result_comes_from_ci_not_from_the_agent(verify):
    assert verify(make(SOURCE), make(SOURCE), "contacts", COLS, RED) == ["3 failing tests in the CI report"]
