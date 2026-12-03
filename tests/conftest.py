import pytest
from fastapi.testclient import TestClient

from agent_metrics.api import create_app
from agent_metrics.tracker import MetricsTracker


@pytest.fixture()
def tracker():
    return MetricsTracker()


@pytest.fixture()
def client():
    return TestClient(create_app())


def add_run(tracker, run_id, outcomes):
    """outcomes: list of (step, latency_ms, success, cost)."""
    for step, latency, success, cost in outcomes:
        tracker.record(run_id, "doc", step, latency, success, cost)
