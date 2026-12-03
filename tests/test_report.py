from agent_metrics.demo import run_demo
from agent_metrics.report import render_report
from tests.conftest import add_run


def test_report_contains_per_step_table(tracker):
    add_run(tracker, "r1", [
        ("fetch", 100, True, 0.0002),
        ("call_model", 1800, True, 0.012),
    ])
    report = render_report(tracker, "doc")
    assert "# Agent ops report — doc" in report
    assert "| fetch |" in report
    assert "| call_model |" in report
    assert "Cost per successful task" in report


def test_report_flags_highest_failure_rate(tracker):
    add_run(tracker, "r1", [("call_model", 100, False, 0.01)])
    add_run(tracker, "r2", [("call_model", 100, True, 0.01)])
    report = render_report(tracker, "doc")
    assert "Highest failure rate" in report
    assert "call_model" in report


def test_report_warns_about_small_samples(tracker):
    add_run(tracker, "r1", [("plan", 100, True, 0.01)])
    report = render_report(tracker, "doc")
    assert "fewer than 20 calls" in report


def test_demo_run_produces_real_numbers():
    tracker = run_demo(seed=42, runs=50)
    summary = tracker.task_summary("document-processing")
    assert summary.runs == 50
    assert summary.successful_runs > 0
    assert summary.failed_runs > 0
    assert summary.cost_per_successful_task_usd > 0
    stats = tracker.step_stats("call_model")
    assert stats.calls >= 50  # at least one call per run, plus retries
    assert stats.p95_ms > stats.p50_ms > 0


def test_demo_is_deterministic():
    first = run_demo(seed=42, runs=50)
    second = run_demo(seed=42, runs=50)
    assert first.task_summary("document-processing") == second.task_summary("document-processing")


def test_demo_report_renders():
    tracker = run_demo(seed=42, runs=50)
    report = render_report(tracker, "document-processing")
    assert "call_model" in report
    assert "per successful task" in report
