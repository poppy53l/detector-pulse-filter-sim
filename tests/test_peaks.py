"""Tests for sub-sample peak estimators."""

from __future__ import annotations

import numpy as np
import pytest

from pulse_filter_sim.peaks import estimate_peak


def test_argmax_returns_largest_sample() -> None:
    signal = np.array([0.0, 1.0, 3.0, 2.0, 0.0])
    estimate = estimate_peak(signal, method="argmax")
    assert estimate.index == 2
    assert estimate.offset_samples == 0.0
    assert estimate.position_samples == pytest.approx(2.0)
    assert estimate.value == pytest.approx(3.0)


def test_parabolic_recovers_sub_sample_vertex() -> None:
    x = np.arange(11, dtype=np.float64)
    signal = -((x - 5.3) ** 2) + 10.0
    estimate = estimate_peak(signal, method="parabolic")
    assert estimate.index == 5
    assert estimate.offset_samples == pytest.approx(0.3)
    assert estimate.position_samples == pytest.approx(5.3)
    assert estimate.value == pytest.approx(10.0)


def test_parabolic_symmetric_peak_has_zero_offset() -> None:
    signal = np.array([0.0, 3.0, 4.0, 3.0, 0.0])
    estimate = estimate_peak(signal, method="parabolic")
    assert estimate.index == 2
    assert estimate.offset_samples == pytest.approx(0.0)
    assert estimate.value == pytest.approx(4.0)


def test_parabolic_flat_top_returns_integer_position() -> None:
    signal = np.array([0.0, 1.0, 1.0, 1.0, 0.0])
    estimate = estimate_peak(signal, method="parabolic")
    assert estimate.offset_samples == 0.0
    assert estimate.position_samples == float(estimate.index)


def test_parabolic_edge_peak_is_not_extrapolated() -> None:
    signal = np.array([3.0, 2.0, 1.0])
    estimate = estimate_peak(signal, method="parabolic")
    assert estimate.index == 0
    assert estimate.offset_samples == 0.0
    assert estimate.value == pytest.approx(3.0)


def test_invalid_estimator_raises() -> None:
    with pytest.raises(ValueError):
        estimate_peak(np.ones(3), method="cubic")  # type: ignore[arg-type]
