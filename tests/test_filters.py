"""Tests for the digital filters."""

from __future__ import annotations

import numpy as np
import pytest

from pulse_filter_sim.filters import (
    exponential_smoothing,
    matched_filter,
    moving_average,
)
from pulse_filter_sim.signal import biexponential_pulse, time_axis


def test_moving_average_preserves_constant_signal() -> None:
    signal = np.ones(201, dtype=np.float64) * 3.0
    filtered = moving_average(signal, window=21)
    assert np.allclose(filtered, 3.0)


def test_moving_average_requires_odd_window() -> None:
    signal = np.ones(101, dtype=np.float64)
    with pytest.raises(ValueError):
        moving_average(signal, window=4)


def test_exponential_smoothing_preserves_constant_signal() -> None:
    signal = np.ones(101, dtype=np.float64) * 2.0
    filtered = exponential_smoothing(signal, alpha=0.2)
    assert np.allclose(filtered, 2.0)


def test_exponential_smoothing_rejects_bad_alpha() -> None:
    signal = np.ones(10, dtype=np.float64)
    with pytest.raises(ValueError):
        exponential_smoothing(signal, alpha=0.0)
    with pytest.raises(ValueError):
        exponential_smoothing(signal, alpha=1.5)


def _pulse_template() -> np.ndarray:
    t = time_axis()
    clean = biexponential_pulse(t)
    onset = int(np.flatnonzero(clean > 0.0)[0])
    return clean[onset:]


def test_matched_filter_recovers_known_amplitude() -> None:
    t = time_axis()
    template = _pulse_template()
    clean = biexponential_pulse(t, amplitude=2.5)
    filtered = matched_filter(clean, template)
    assert filtered.shape == clean.shape
    assert np.isclose(float(np.max(filtered)), 2.5)


def test_matched_filter_scales_with_template_amplitude() -> None:
    t = time_axis()
    template = _pulse_template()
    noisy = np.random.default_rng(3).normal(0.0, 0.05, t.size) + biexponential_pulse(t)
    base = matched_filter(noisy, template)
    scaled = matched_filter(noisy, 7.0 * template)
    # The output is the coefficient c in x ~= c * template, so a template that
    # is seven times larger yields a coefficient seven times smaller.
    assert np.allclose(base, 7.0 * scaled)


def test_matched_filter_rejects_invalid_inputs() -> None:
    signal = np.ones(50, dtype=np.float64)
    with pytest.raises(ValueError):
        matched_filter(signal, np.zeros(10, dtype=np.float64))
    with pytest.raises(ValueError):
        matched_filter(signal, np.ones(51, dtype=np.float64))
    with pytest.raises(ValueError):
        matched_filter(signal, np.ones(0, dtype=np.float64))
