# agent-guardrails

Guardrails and least agency for AI agents. Seven demos, each a way an agent with real tools causes real damage, and a fix you can copy, with a test that shows the failure and the fix.

Part of [AI Engineering Field Notes](https://github.com/ai-engineering-field-notes). Written from scratch for teaching; nothing here comes from an employer or client.

## Run the proof

```
uv run pytest
```

Runs on Linux, macOS and Windows with Python 3.11 or newer. No network, model or API key needed: each test replays the tool calls a misbehaving agent makes, so the results are the same on every run. The guardrails sit around the model, so they hold whatever the model does.

## Demos

| # | Problem | Fix |
| --- | --- | --- |
| [01](demos/01-separate-permissions) | An agent deletes a production table during a code freeze | Read, write and destroy rights enforced by the database, set by environment and freeze state |
| [02](demos/02-approval-gates) | Irreversible tools run the moment the model calls them | An approval gate that shows the blast radius and binds a single-use, expiring token to the exact arguments |
| [03](demos/03-budget-limits) | A stuck agent loops and keeps billing | Step, time and spend limits, a repeat detector and a kill switch |
| [04](demos/04-scoped-tokens) | The agent holds a long-lived admin key | Short-lived tokens minted per task, scoped to records and amounts, revoked when the run ends |
| [05](demos/05-sandbox-allowlist) | File, network and shell tools reach anything the host can | One workspace folder, an exact host allowlist, a command allowlist and a clean environment |
| [06](demos/06-undo) | No way back after an agent's change | Dry runs, a snapshot before every change, soft delete with a retention period |
| [07](demos/07-verify-end-state) | The agent says it succeeded | Verify the end state: counts, checksums, invented rows and the CI report |

## Layout

```
demos/<nn>-<name>/
  README.md    problem, business pain, fix, proof
  before/      the failure, reproduced
  after/       the fix
  tests/       shows the failure against before/ and the fix holding against after/
```

## How this was made

The code and tests were written with Claude and reviewed by hand. Every number in the READMEs comes from these tests or from the cited source.

## Licence

MIT
