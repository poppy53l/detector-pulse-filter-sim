"""Synthetic detector-like pulse generation.

The default pulse is a bi-exponential: it rises quickly and decays more
slowly, which is a common shape for signals produced by detector front-end
electronics. All data produced by this module is synthetic.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]


def time_axis(
    duration_ms: float = 10.0,
    sample_rate_hz: float = 100_000.0,
) -> FloatArray:
    """Return a uniformly sampled time axis in seconds."""
    if duration_ms <= 0:
        raise ValueError("duration_ms must be positive")
    if sample_rate_hz <= 0:
        raise ValueError("sample_rate_hz must be positive")
    n_samples = int(round(duration_ms * 1e-3 * sample_rate_hz))
    if n_samples < 10:
        raise ValueError("duration and sample rate produce too few samples")
    dt = 1.0 / sample_rate_hz
    return np.arange(n_samples, dtype=np.float64) * dt


def biexponential_pulse(
    t: FloatArray,
    *,
    amplitude: float = 1.0,
    t0_s: float = 0.002,
    tau_rise_s: float = 0.00008,
    tau_decay_s: float = 0.0006,
) -> FloatArray:
    """Generate a normalized bi-exponential pulse.

    The shape is:

        v(t) = A_norm * (exp(-(t-t0)/tau_decay) - exp(-(t-t0)/tau_rise)), t >= t0
        v(t) = 0,                                                              t < t0

    The factor ``A_norm`` is chosen so the peak value equals ``amplitude``.
    """
    if amplitude <= 0:
        raise ValueError("amplitude must be positive")
    if tau_rise_s <= 0 or tau_decay_s <= 0:
        raise ValueError("time constants must be positive")
    if tau_rise_s >= tau_decay_s:
        raise ValueError("tau_rise_s must be smaller than tau_decay_s")

    shifted = t - t0_s
    pulse = np.zeros_like(t, dtype=np.float64)
    active = shifted >= 0
    pulse[active] = np.exp(-shifted[active] / tau_decay_s) - np.exp(
        -shifted[active] / tau_rise_s
    )

    peak = float(np.max(pulse))
    if peak <= 0:
        raise ValueError("pulse parameters produced a non-positive peak")
    return pulse * (amplitude / peak)


def peak_index(signal: FloatArray) -> int:
    """Return the index of the maximum sample."""
    if signal.size == 0:
        raise ValueError("signal must not be empty")
    return int(np.argmax(signal))
