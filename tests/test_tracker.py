import pytest

from agent_metrics.tracker import MetricsTracker
from tests.conftest import add_run


def test_step_stats_basic(tracker):
    add_run(tracker, "r1", [("plan", 100, True, 0.01), ("plan", 200, True, 0.01)])
    stats = tracker.step_stats("plan")
    assert stats.calls == 2
    assert stats.p50_ms == 100
    assert stats.p95_ms == 200
    assert stats.failure_rate == 0.0
    assert stats.total_cost_usd == 0.02


def test_step_stats_failure_rate(tracker):
    add_run(tracker, "r1", [("call_model", 100, True, 0.01), ("call_model", 200, False, 0.01)])
    stats = tracker.step_stats("call_model")
    assert stats.failure_rate == 0.5


def test_step_stats_unknown_step(tracker):
    stats = tracker.step_stats("nope")
    assert stats.calls == 0
    assert stats.p50_ms == 0.0
    assert stats.failure_rate == 0.0


def test_cost_per_successful_task_excludes_failed_runs(tracker):
    # Two successful runs at $0.03 each, one failed run that burned $0.10.
    add_run(tracker, "r1", [("plan", 100, True, 0.01), ("call_model", 500, True, 0.02)])
    add_run(tracker, "r2", [("plan", 100, True, 0.01), ("call_model", 500, True, 0.02)])
    add_run(tracker, "r3", [("plan", 100, True, 0.01), ("call_model", 500, False, 0.09)])
    summary = tracker.task_summary("doc")
    assert summary.runs == 3
    assert summary.successful_runs == 2
    assert summary.failed_runs == 1
    assert summary.cost_per_successful_task_usd == 0.03
    assert summary.wasted_cost_usd == 0.10


def test_cost_per_successful_task_with_retries(tracker):
    # One task, two attempts at the model step: both calls count.
    add_run(tracker, "r1", [
        ("call_model", 500, False, 0.02),
        ("call_model", 600, True, 0.02),
    ])
    summary = tracker.task_summary("doc")
    assert summary.cost_per_successful_task_usd == 0.04


def test_cost_per_successful_task_no_successes(tracker):
    add_run(tracker, "r1", [("plan", 100, False, 0.05)])
    summary = tracker.task_summary("doc")
    assert summary.cost_per_successful_task_usd == 0.0
    assert summary.wasted_cost_usd == 0.05


def test_mean_latency_is_per_task(tracker):
    add_run(tracker, "r1", [("plan", 100, True, 0.0), ("store", 50, True, 0.0)])
    add_run(tracker, "r2", [("plan", 200, True, 0.0), ("store", 100, True, 0.0)])
    summary = tracker.task_summary("doc")
    assert summary.mean_latency_ms == 225.0


def test_track_step_context_manager_records_success(tracker):
    with tracker.track_step("r1", "doc", "plan", cost_usd=0.01):
        pass
    assert tracker.step_stats("plan").calls == 1
    assert tracker.step_stats("plan").failure_rate == 0.0


def test_track_step_context_manager_records_failure(tracker):
    with pytest.raises(ValueError, match="boom"):
        with tracker.track_step("r1", "doc", "plan", cost_usd=0.01):
            raise ValueError("boom")
    stats = tracker.step_stats("plan")
    assert stats.calls == 1
    assert stats.failure_rate == 1.0


def test_trace_returns_run_events(tracker):
    add_run(tracker, "r1", [("plan", 100, True, 0.01)])
    add_run(tracker, "r2", [("plan", 100, True, 0.01)])
    trace = tracker.trace("r1")
    assert len(trace) == 1
    assert trace[0]["run_id"] == "r1"


def test_load_from_file(tmp_path, tracker):
    path = tmp_path / "events.jsonl"
    tracker2 = MetricsTracker(path)
    tracker2.record("r1", "doc", "plan", 100, True, 0.01)
    tracker.load(path)
    assert tracker.step_stats("plan").calls == 1
