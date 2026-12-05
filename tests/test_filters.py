"""Tests for the digital filters."""

from __future__ import annotations

import numpy as np
import pytest

from pulse_filter_sim.filters import exponential_smoothing, moving_average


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
