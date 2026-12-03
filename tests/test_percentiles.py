import pytest

from agent_metrics.tracker import percentile


def test_percentile_empty():
    assert percentile([], 95) == 0.0


def test_percentile_single_value():
    assert percentile([42.0], 50) == 42.0
    assert percentile([42.0], 95) == 42.0


def test_percentile_known_values():
    values = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
    assert percentile(values, 50) == 50
    assert percentile(values, 95) == 100
    assert percentile(values, 90) == 90


def test_percentile_unsorted_input():
    assert percentile([100, 10, 50], 50) == 50


def test_percentile_p95_is_max_for_small_samples():
    # With 4 samples, p95 is just the slowest call.
    assert percentile([5, 10, 15, 100], 95) == 100
