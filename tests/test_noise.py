"""Tests for noise generation."""

from __future__ import annotations

import numpy as np
import pytest

from pulse_filter_sim.noise import add_gaussian_noise, sigma_for_peak_snr
from pulse_filter_sim.signal import biexponential_pulse, time_axis


def test_zero_sigma_returns_original_signal() -> None:
    t = time_axis()
    signal = biexponential_pulse(t)
    rng = np.random.default_rng(1)
    noisy = add_gaussian_noise(signal, sigma=0.0, rng=rng)
    assert np.array_equal(noisy, signal)


def test_same_seed_produces_same_noise() -> None:
    t = time_axis()
    signal = biexponential_pulse(t)
    first = add_gaussian_noise(signal, sigma=0.1, rng=np.random.default_rng(3))
    second = add_gaussian_noise(signal, sigma=0.1, rng=np.random.default_rng(3))
    assert np.array_equal(first, second)


def test_sigma_for_peak_snr() -> None:
    assert sigma_for_peak_snr(1.0, 5.0) == pytest.approx(0.2)


def test_sigma_for_peak_snr_rejects_invalid_values() -> None:
    with pytest.raises(ValueError):
        sigma_for_peak_snr(0.0, 5.0)
    with pytest.raises(ValueError):
        sigma_for_peak_snr(1.0, 0.0)
