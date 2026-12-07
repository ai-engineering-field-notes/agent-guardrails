"""The same loop with a budget: steps, wall-clock time, money, a repeat detector and a kill switch.

Every limit is checked before the next model call, so a stuck agent stops at a number you chose
instead of the number your provider bills you for.
"""

import json
import time
from dataclasses import dataclass, field


@dataclass
class Budget:
    max_steps: int = 25
    max_seconds: float = 300.0
    max_usd: float = 1.00
    max_repeats: int = 3          # identical tool calls in a row
    usd_per_m_input: float = 3.00
    usd_per_m_output: float = 15.00


@dataclass
class Stopped:
    reason: str
    steps: int
    usd: float
    history: list = field(default_factory=list)


def run(model, tools, budget=Budget(), clock=time.monotonic, kill_switch=lambda: False):
    history, usd, started, last, repeats = [], 0.0, clock(), None, 0
    while True:
        if kill_switch():
            return Stopped("kill switch", len(history), round(usd, 4), history)
        if len(history) >= budget.max_steps:
            return Stopped("step limit", len(history), round(usd, 4), history)
        if clock() - started >= budget.max_seconds:
            return Stopped("time limit", len(history), round(usd, 4), history)

        step = model(history)
        usd += (step["input_tokens"] * budget.usd_per_m_input + step["output_tokens"] * budget.usd_per_m_output) / 1e6
        if usd > budget.max_usd:
            return Stopped("spend limit", len(history), round(usd, 4), history)
        if step["done"]:
            return Stopped("done", len(history), round(usd, 4), history)

        call = json.dumps([step["tool"], step["args"]], sort_keys=True)
        repeats = repeats + 1 if call == last else 1
        last = call
        if repeats > budget.max_repeats:
            return Stopped("repeating the same call", len(history), round(usd, 4), history)

        result = tools[step["tool"]](**step["args"])
        history.append({**step, "result": result})
