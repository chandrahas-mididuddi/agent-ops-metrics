"""Models. One event per step execution. A task is a run of steps; a task
succeeds if every step it attempted has at least one successful event, so
a failed attempt followed by a good retry still counts as a successful
task. That distinction is the whole point of this project: cost and
latency are reported per task, not per call, because a task that retries
three times costs three calls.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class StepEvent(BaseModel):
    run_id: str
    task_type: str
    step: str
    latency_ms: float = Field(ge=0.0)
    success: bool
    cost_usd: float = Field(default=0.0, ge=0.0)
    error: str | None = None
    attempt: int = Field(default=1, ge=1)


class StepStats(BaseModel):
    step: str
    calls: int
    p50_ms: float
    p95_ms: float
    failure_rate: float
    total_cost_usd: float


class TaskSummary(BaseModel):
    task_type: str
    runs: int
    successful_runs: int
    failed_runs: int
    cost_per_successful_task_usd: float
    wasted_cost_usd: float
    mean_latency_ms: float
