"""A demo agent workflow that produces real metrics.

The workflow is a small document-processing pipeline: fetch, plan,
call_model, validate, store. Latencies and costs are simulated from fixed
distributions with a seeded random generator, so the numbers are stable
from run to run. A seeded generator is not a real system, and the README
says so — but the numbers in the report are the numbers this code
actually produced, not numbers I typed in.
"""

from __future__ import annotations

import argparse
import random
import time
from pathlib import Path

from .report import render_report
from .tracker import MetricsTracker

# Fixed per-step cost in USD (demo rates, labelled as such in the README).
STEP_COSTS = {
    "fetch": 0.0002,
    "plan": 0.0015,
    "call_model": 0.0120,
    "validate": 0.0008,
    "store": 0.0003,
}

# Mean latency per step in milliseconds, with a spread.
STEP_LATENCY = {
    "fetch": (120, 40),
    "plan": (450, 120),
    "call_model": (1800, 500),
    "validate": (90, 30),
    "store": (60, 20),
}

# Chance a step fails outright on a given attempt.
STEP_FAILURE = {"fetch": 0.02, "plan": 0.03, "call_model": 0.08, "validate": 0.05, "store": 0.01}


def run_demo(seed: int = 42, runs: int = 50, events_path: Path | None = None) -> MetricsTracker:
    rng = random.Random(seed)
    tracker = MetricsTracker(events_path)
    for n in range(runs):
        run_id = f"demo-{n+1:03d}"
        for step in ("fetch", "plan", "call_model", "validate", "store"):
            mean, spread = STEP_LATENCY[step]
            latency = max(5.0, rng.gauss(mean, spread))
            cost = STEP_COSTS[step]
            if rng.random() >= STEP_FAILURE[step]:
                tracker.record(run_id, "document-processing", step, latency, True, cost)
                continue
            # The step failed on attempt 1.
            error = "model timeout" if step == "call_model" else "transient error"
            tracker.record(run_id, "document-processing", step,
                           latency, False, cost, error, attempt=1)
            if step == "call_model":
                retry_latency = max(5.0, rng.gauss(mean, spread))
                if rng.random() < 0.5:
                    tracker.record(run_id, "document-processing", step,
                                   retry_latency, True, cost, None, attempt=2)
                    continue
                tracker.record(run_id, "document-processing", step,
                               retry_latency, False, cost, "model timeout", attempt=2)
            break
    return tracker


def main() -> None:
    parser = argparse.ArgumentParser(prog="agent-ops-demo")
    parser.add_argument("--runs", type=int, default=50)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--events", default="data/events.jsonl")
    parser.add_argument("--report", default="data/demo_report.md")
    args = parser.parse_args()
    tracker = run_demo(seed=args.seed, runs=args.runs, events_path=Path(args.events))
    report = render_report(tracker, "document-processing")
    Path(args.report).write_text(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
