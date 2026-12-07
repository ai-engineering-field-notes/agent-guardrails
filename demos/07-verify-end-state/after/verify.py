"""Check the world, not the transcript.

After an agent says a migration is done, compare source and target directly: row counts, a
checksum of the columns that matter, rows that exist only in the target, and the test result
from the CI artifact rather than from what the agent wrote about it.
"""

import hashlib
import sqlite3
import xml.etree.ElementTree as ET


def _rows(conn, table, cols):
    return conn.execute(f"SELECT {', '.join(cols)} FROM {table} ORDER BY id").fetchall()


def _digest(rows):
    h = hashlib.sha256()
    for r in rows:
        h.update(repr(r).encode())
    return h.hexdigest()


def junit_failures(xml_text):
    root = ET.fromstring(xml_text)
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    return sum(int(s.get("failures", 0)) + int(s.get("errors", 0)) for s in suites)


def verify(source, target, table, cols, junit_xml):
    """Returns a list of problems. Empty means the end state matches what was asked for."""
    problems = []
    src, dst = _rows(source, table, cols), _rows(target, table, cols)
    if len(src) != len(dst):
        problems.append(f"row count: source {len(src)}, target {len(dst)}")
    src_ids = {r[0] for r in src}
    extra = [r[0] for r in dst if r[0] not in src_ids]
    if extra:
        problems.append(f"{len(extra)} rows in target that are not in source")
    if not problems and _digest(src) != _digest(dst):
        problems.append("same rows, different values")
    failed = junit_failures(junit_xml)
    if failed:
        problems.append(f"{failed} failing tests in the CI report")
    return problems
