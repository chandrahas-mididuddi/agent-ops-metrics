"""The tracker. It records step events and turns them into the numbers
that matter: per-step p50/p95 latency, per-step failure rate, and cost per
successful task.

Percentiles use the nearest-rank method on sorted latencies. With few
samples the p95 is just the slowest call, and the report says so — a p95
from 4 samples is not a statistic, it is a maximum with a fancy name.
"""

from __future__ import annotations

import json
import math
import time
from contextlib import contextmanager
from pathlib import Path

from .models import StepEvent, StepStats, TaskSummary


def percentile(values: list[float], pct: float) -> float:
    """Nearest-rank percentile. Empty input returns 0.0."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = math.ceil(pct / 100 * len(ordered))
    return ordered[max(rank - 1, 0)]


class MetricsTracker:
    def __init__(self, events_path: Path | None = None):
        self.events: list[StepEvent] = []
        self.events_path = Path(events_path) if events_path else None

    def record(
        self,
        run_id: str,
        task_type: str,
        step: str,
        latency_ms: float,
        success: bool,
        cost_usd: float = 0.0,
        error: str | None = None,
        attempt: int = 1,
    ) -> StepEvent:
        event = StepEvent(
            run_id=run_id,
            task_type=task_type,
            step=step,
            latency_ms=latency_ms,
            success=success,
            cost_usd=cost_usd,
            error=error,
            attempt=attempt,
        )
        self.events.append(event)
        if self.events_path is not None:
            self.events_path.parent.mkdir(parents=True, exist_ok=True)
            with self.events_path.open("a") as fh:
                fh.write(event.model_dump_json() + "\n")
        return event

    @contextmanager
    def track_step(self, run_id: str, task_type: str, step: str, cost_usd: float = 0.0):
        """Time one step. The step is recorded as failed if the body raises,
        and the exception is re-raised so the workflow can handle it."""
        started = time.perf_counter()
        try:
            yield
        except Exception as exc:
            latency_ms = (time.perf_counter() - started) * 1000
            self.record(run_id, task_type, step, latency_ms, False, cost_usd, str(exc))
            raise
        latency_ms = (time.perf_counter() - started) * 1000
        self.record(run_id, task_type, step, latency_ms, True, cost_usd)

    def step_stats(self, step: str) -> StepStats:
        rows = [e for e in self.events if e.step == step]
        latencies = [e.latency_ms for e in rows]
        failures = sum(1 for e in rows if not e.success)
        return StepStats(
            step=step,
            calls=len(rows),
            p50_ms=percentile(latencies, 50),
            p95_ms=percentile(latencies, 95),
            failure_rate=(failures / len(rows)) if rows else 0.0,
            total_cost_usd=round(sum(e.cost_usd for e in rows), 6),
        )

    def steps(self) -> list[str]:
        seen: list[str] = []
        for event in self.events:
            if event.step not in seen:
                seen.append(event.step)
        return seen

    def task_summary(self, task_type: str) -> TaskSummary:
        rows = [e for e in self.events if e.task_type == task_type]
        run_ids = sorted({e.run_id for e in rows})
        successful = 0
        successful_cost = 0.0
        wasted_cost = 0.0
        latencies: list[float] = []
        for run_id in run_ids:
            run_rows = [e for e in rows if e.run_id == run_id]
            run_cost = sum(e.cost_usd for e in run_rows)
            latencies.append(sum(e.latency_ms for e in run_rows))
            # A run succeeds if every step it attempted has at least one
            # successful event: a failed attempt followed by a good retry
            # still counts as a successful task.
            steps_attempted = {e.step for e in run_rows}
            succeeded = all(
                any(e.success for e in run_rows if e.step == step)
                for step in steps_attempted
            )
            if succeeded:
                successful += 1
                successful_cost += run_cost
            else:
                wasted_cost += run_cost
        return TaskSummary(
            task_type=task_type,
            runs=len(run_ids),
            successful_runs=successful,
            failed_runs=len(run_ids) - successful,
            cost_per_successful_task_usd=round(
                (successful_cost / successful) if successful else 0.0, 6
            ),
            wasted_cost_usd=round(wasted_cost, 6),
            mean_latency_ms=round(sum(latencies) / len(latencies), 2) if latencies else 0.0,
        )

    def load(self, path: Path) -> None:
        for line in Path(path).read_text().splitlines():
            if line.strip():
                self.events.append(StepEvent.model_validate_json(line))

    def trace(self, run_id: str) -> list[dict]:
        return [
            e.model_dump(mode="json") for e in self.events if e.run_id == run_id
        ]
