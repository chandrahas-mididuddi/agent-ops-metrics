"""Markdown report. It leads with the per-step table, then cost per
successful task, then the warnings a reviewer should actually read.
"""

from __future__ import annotations

from .tracker import MetricsTracker


def render_report(tracker: MetricsTracker, task_type: str) -> str:
    summary = tracker.task_summary(task_type)
    lines = [
        f"# Agent ops report — {task_type}",
        "",
        f"Runs: {summary.runs} · Successful: {summary.successful_runs} · "
        f"Failed: {summary.failed_runs}",
        f"Mean task latency: {summary.mean_latency_ms:.0f} ms",
        "",
        "## Cost per successful task",
        "",
        f"**${summary.cost_per_successful_task_usd:.4f} per successful task** "
        f"(total cost of successful runs divided by the number of successful runs).",
        f"Wasted cost on failed runs: ${summary.wasted_cost_usd:.4f}.",
        "",
        "## Per-step latency and failure rate",
        "",
        "| step | calls | p50 (ms) | p95 (ms) | failure rate | cost ($) |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for step in tracker.steps():
        stats = tracker.step_stats(step)
        lines.append(
            f"| {stats.step} | {stats.calls} | {stats.p50_ms:.0f} | {stats.p95_ms:.0f} | "
            f"{stats.failure_rate:.1%} | {stats.total_cost_usd:.4f} |"
        )
    lines.append("")
    small = [s for s in tracker.steps() if tracker.step_stats(s).calls < 20]
    if small:
        lines.append(
            "Note: steps with fewer than 20 calls have a p95 that is effectively "
            f"the slowest call, not a real percentile ({', '.join(small)})."
        )
        lines.append("")
    worst = sorted(
        (tracker.step_stats(s) for s in tracker.steps()),
        key=lambda s: s.failure_rate,
        reverse=True,
    )
    if worst and worst[0].failure_rate > 0:
        lines.append(
            f"Highest failure rate: **{worst[0].step}** at {worst[0].failure_rate:.1%} "
            f"({worst[0].calls} calls). That is where to look first."
        )
    return "\n".join(lines)
