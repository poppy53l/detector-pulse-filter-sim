"""Tests for pulse generation."""

from __future__ import annotations

import numpy as np
import pytest

from pulse_filter_sim.signal import biexponential_pulse, peak_index, time_axis


def test_time_axis_length_and_spacing() -> None:
    t = time_axis(duration_ms=10.0, sample_rate_hz=100_000.0)
    assert t.size == 1000
    assert t[0] == 0.0
    assert t[1] - t[0] == pytest.approx(1e-5)


def test_pulse_is_zero_before_onset() -> None:
    t = time_axis()
    pulse = biexponential_pulse(t, t0_s=0.002)
    assert np.all(pulse[t < 0.002] == 0.0)


def test_pulse_peak_amplitude_is_exact() -> None:
    t = time_axis()
    pulse = biexponential_pulse(t, amplitude=2.5)
    assert float(np.max(pulse)) == pytest.approx(2.5)


def test_peak_occurs_after_onset() -> None:
    t = time_axis()
    pulse = biexponential_pulse(t, t0_s=0.002)
    assert t[peak_index(pulse)] > 0.002


def test_pulse_decays_slower_than_it_rises() -> None:
    t = time_axis()
    pulse = biexponential_pulse(t, t0_s=0.002)
    idx = peak_index(pulse)
    rise_time = t[idx] - 0.002
    # Time to fall to half of the peak after the maximum.
    after = pulse[idx:]
    half_idx = int(np.argmax(after < after[0] * 0.5)) + idx
    fall_time = t[half_idx] - t[idx]
    assert fall_time > rise_time


def test_rejects_invalid_parameters() -> None:
    t = time_axis()
    with pytest.raises(ValueError):
        biexponential_pulse(t, tau_rise_s=0.001, tau_decay_s=0.0005)
    with pytest.raises(ValueError):
        biexponential_pulse(t, amplitude=0.0)
