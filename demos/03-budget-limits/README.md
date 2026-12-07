# 03: Step, time and spend limits with a kill switch

**Problem.** The agent loop ends when the model says it is done. A failing tool plus a model that keeps retrying means it never says so, and the context it resends grows every turn.

**Business pain.** Runaway bills and jobs that hold resources for hours.

**Fix.** `after/loop.py` checks a budget before each model call: steps, wall-clock time, money (priced from token counts), the same tool call repeated more than three times in a row, and an operator kill switch.

**Proof.** `uv run pytest demos/03-budget-limits`. Before: the stuck agent makes 401 model calls costing $150.38 at $3 and $15 per million input and output tokens. After: the repeat detector stops it after 3 steps and $0.0708; a run that varies its calls stops at the $2 limit after 39 steps ($2.004, the overshoot is the one call that crossed it); step, time and kill-switch stops are tested too.
