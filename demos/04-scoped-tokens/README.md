# 04: Short-lived tokens scoped to the task

**Problem.** The agent calls the orders API with the team's long-lived admin key. Anything that steers the agent inherits everything the key can do.

**Business pain.** One compromised run reaches every customer and every refund.

**Fix.** `after/api.py` has a broker mint a token per run, signed, naming the exact actions and records (`orders:refund:A-1001`), a refund ceiling and a five-minute expiry. The API checks signature, revocation, expiry, scope and amount on every call. The broker revokes the token when the run ends.

**Proof.** `uv run pytest demos/04-scoped-tokens`. Before: an injected ticket gets a $1,899.00 refund on someone else's order. After: the token refunds the $24.00 order it was minted for and is refused for the other order, for a larger amount, after expiry, after the run ends and when its scopes are edited.
