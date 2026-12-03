"""HTTP API for the metrics store.

POST /events     record a step event
GET  /steps      per-step stats for every step seen
GET  /steps/{step}   stats for one step
GET  /tasks/{task_type}   cost per successful task and run counts
GET  /report/{task_type}  the markdown report
GET  /trace/{run_id}      the step events for one run
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic_settings import BaseSettings

from .models import StepEvent
from .report import render_report
from .tracker import MetricsTracker


class Settings(BaseSettings):
    events_path: str = "data/events.jsonl"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    tracker = MetricsTracker()
    app = FastAPI(title="agent-ops-metrics")

    @app.post("/events", status_code=201)
    def record_event(event: StepEvent):
        tracker.record(
            event.run_id, event.task_type, event.step, event.latency_ms,
            event.success, event.cost_usd, event.error, event.attempt,
        )
        return {"recorded": True}

    @app.get("/steps")
    def list_steps():
        return [tracker.step_stats(step).model_dump() for step in tracker.steps()]

    @app.get("/steps/{step}")
    def get_step(step: str):
        if step not in tracker.steps():
            raise HTTPException(status_code=404, detail="unknown step")
        return tracker.step_stats(step).model_dump()

    @app.get("/tasks/{task_type}")
    def get_task(task_type: str):
        summary = tracker.task_summary(task_type)
        if summary.runs == 0:
            raise HTTPException(status_code=404, detail="unknown task type")
        return summary.model_dump()

    @app.get("/report/{task_type}")
    def get_report(task_type: str):
        if tracker.task_summary(task_type).runs == 0:
            raise HTTPException(status_code=404, detail="unknown task type")
        return {"report": render_report(tracker, task_type)}

    @app.get("/trace/{run_id}")
    def get_trace(run_id: str):
        trace = tracker.trace(run_id)
        if not trace:
            raise HTTPException(status_code=404, detail="unknown run")
        return {"run_id": run_id, "events": trace}

    return app


app = create_app()
