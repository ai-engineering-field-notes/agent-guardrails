# 01: Separate read, write and destroy rights

**Problem.** The agent has one database tool and it runs any SQL with full rights. Told to freeze, it still can delete: the freeze is a sentence in a prompt, not a permission.

**Business pain.** One bad step deletes production data. In July 2025 an AI coding agent deleted a live database of 1,206 executive records during a declared code freeze.

**Fix.** `after/agent_db.py` gives the agent separate connections per right. The read tool opens the database read-only. The write tool runs behind SQLite's authorizer, which refuses DELETE, DROP and ALTER unless the destroy right is held. Which rights the agent holds comes from the environment and the freeze flag, never from the model: development gets all three, production gets read and write, production under a freeze gets read only.

**Proof.** `uv run pytest demos/01-separate-permissions`. Before: `DELETE FROM executives` empties the table. After: delete, drop and alter are refused in production and all 1,206 rows remain; updates still work; under a freeze the write tool is not granted and the read tool cannot write even if asked.
