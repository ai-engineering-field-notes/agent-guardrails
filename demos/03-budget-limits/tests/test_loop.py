"""A search tool keeps failing. The model keeps retrying it, and the context grows every turn."""

from pathlib import Path

import pytest

DEMO = Path(__file__).parents[1]
GIVES_UP_AFTER = 400  # this scripted model finally stops; a real one may not


def stuck_model(history):
    n = len(history)
    return {
        "done": n >= GIVES_UP_AFTER,
        "tool": "search",
        "args": {"query": "Q3 invoice for ACME"},
        "input_tokens": 4_000 + 600 * n,   # the whole history is resent every turn
        "output_tokens": 200,
    }


def wandering_model(history):
    # Different call every time, so the repeat detector never fires; only the money limit does.
    n = len(history)
    return {"done": False, "tool": "search", "args": {"query": f"attempt {n}"},
            "input_tokens": 4_000 + 600 * n, "output_tokens": 200}


TOOLS = {"search": lambda query: {"error": "upstream timeout"}}


def cost(steps):
    return sum(((4_000 + 600 * n) * 3 + 200 * 15) / 1e6 for n in range(steps + 1))


def test_before_a_stuck_agent_runs_until_the_model_gives_up(load):
    history = load(DEMO / "before" / "loop.py").run(stuck_model, TOOLS)
    assert len(history) == 400
    assert round(cost(400), 2) == 150.38  # 401 model calls


def test_after_the_same_call_four_times_in_a_row_stops_the_run(load):
    out = load(DEMO / "after" / "loop.py").run(stuck_model, TOOLS)
    assert (out.reason, out.steps, out.usd) == ("repeating the same call", 3, 0.0708)


def test_after_the_money_limit_stops_a_run_that_keeps_changing_its_calls(load):
    mod = load(DEMO / "after" / "loop.py")
    out = mod.run(wandering_model, TOOLS, budget=mod.Budget(max_steps=1000, max_usd=2.00))
    assert out.reason == "spend limit"
    # Checked after every call, so it can overshoot by at most the one call that crossed the line.
    assert (out.steps, out.usd) == (39, 2.004)


def test_after_the_step_limit_stops_it(load):
    mod = load(DEMO / "after" / "loop.py")
    out = mod.run(wandering_model, TOOLS, budget=mod.Budget(max_steps=25, max_usd=100))
    assert (out.reason, out.steps) == ("step limit", 25)


def test_after_the_time_limit_stops_it(load):
    mod = load(DEMO / "after" / "loop.py")
    t = [0.0]

    def clock():
        t[0] += 40.0   # each check takes 40 seconds of wall time
        return t[0]

    out = mod.run(wandering_model, TOOLS, budget=mod.Budget(max_steps=1000, max_usd=100), clock=clock)
    assert out.reason == "time limit"


def test_after_an_operator_can_stop_it_at_once(load):
    mod = load(DEMO / "after" / "loop.py")
    calls = []
    out = mod.run(wandering_model, TOOLS, budget=mod.Budget(max_steps=1000, max_usd=100),
                  kill_switch=lambda: len(calls.append(1) or calls) > 5)
    assert (out.reason, out.steps) == ("kill switch", 5)
