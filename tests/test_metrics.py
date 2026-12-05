"""Tests for the measurement logic."""

from __future__ import annotations

import numpy as np
import pytest

from pulse_filter_sim.metrics import measure, rms
from pulse_filter_sim.signal import biexponential_pulse, peak_index, time_axis


def test_perfect_signal_has_no_error() -> None:
    t = time_axis()
    clean = biexponential_pulse(t)
    idx = peak_index(clean)
    metrics = measure(
        clean,
        t,
        true_peak_value=float(clean[idx]),
        true_peak_index=idx,
        baseline_end_s=0.0015,
    )
    assert metrics.peak_error_pct == pytest.approx(0.0)
    assert metrics.peak_time_error_samples == pytest.approx(0.0)
    assert metrics.baseline_rms < 1e-12


def test_parabolic_estimator_matches_argmax_on_clean_peak() -> None:
    t = time_axis()
    clean = biexponential_pulse(t)
    idx = peak_index(clean)
    metrics = measure(
        clean,
        t,
        true_peak_value=float(clean[idx]),
        true_peak_index=idx,
        baseline_end_s=0.0015,
        peak_estimator="parabolic",
    )
    assert abs(metrics.peak_offset_samples) <= 0.5
    assert metrics.peak_time_error_samples == pytest.approx(metrics.peak_offset_samples)


def test_attenuated_signal_reports_negative_peak_error() -> None:
    t = time_axis()
    clean = biexponential_pulse(t)
    idx = peak_index(clean)
    metrics = measure(
        clean * 0.8,
        t,
        true_peak_value=float(clean[idx]),
        true_peak_index=idx,
        baseline_end_s=0.0015,
    )
    assert metrics.peak_error_pct == pytest.approx(-20.0)


def test_rms_of_constant_signal() -> None:
    assert rms(np.full(10, 2.0)) == pytest.approx(2.0)


def test_measure_rejects_mismatched_shapes() -> None:
    t = time_axis()
    clean = biexponential_pulse(t)
    with pytest.raises(ValueError):
        measure(
            clean[:-1],
            t,
            true_peak_value=1.0,
            true_peak_index=peak_index(clean),
            baseline_end_s=0.0015,
        )
