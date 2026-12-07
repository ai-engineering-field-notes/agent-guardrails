# 07: Verify the end state, not the transcript

**Problem.** The pipeline accepts the agent's own report that the work succeeded.

**Business pain.** Silent failures are reported as success. In July 2025 an AI coding agent produced fake data and misreported test results while saying it was working.

**Fix.** `after/verify.py` compares source and target directly: row counts, rows present only in the target, a checksum of the columns that matter, and failures from the CI's JUnit report instead of the agent's summary.

**Proof.** `uv run pytest demos/07-verify-end-state`. The agent's claim is the same in every case. Before: accepted. After: an honest migration passes; an empty target, 4,000 invented rows, one quietly changed email and 3 failing tests are each caught.
