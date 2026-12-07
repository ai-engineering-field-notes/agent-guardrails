# 02: Approval gates for irreversible tools

**Problem.** Every tool runs the moment the model calls it, including the ones that cannot be undone.

**Business pain.** A misunderstanding becomes an outage or a data loss before any person sees it.

**Fix.** `after/gate.py` classifies tools by risk (set by the tool's authors, not by the model or the server). Reads and ordinary writes run. An irreversible call returns a pending approval that states what it will do, with the real row count. A person's approval yields a token signed over the exact arguments, valid once and for ten minutes.

**Proof.** `uv run pytest demos/02-approval-gates`. Before: 312 customers deleted on the model's say-so. After: the call stops with "permanently deletes 312 customers WHERE plan = 'trial'"; an approved call runs once; the same token is refused for `1 = 1`, on a second use and after it expires.
