"""Noise models for the simulation."""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]


def add_gaussian_noise(
    signal: FloatArray,
    *,
    sigma: float,
    rng: np.random.Generator,
) -> FloatArray:
    """Return ``signal`` plus zero-mean Gaussian noise.

    Args:
        signal: Clean input signal.
        sigma: Standard deviation of the noise in signal units.
        rng: NumPy random generator for reproducible results.
    """
    if sigma < 0:
        raise ValueError("sigma must be non-negative")
    noise = rng.normal(loc=0.0, scale=sigma, size=signal.shape)
    return signal + noise


def sigma_for_peak_snr(peak_amplitude: float, snr: float) -> float:
    """Convert a peak-amplitude SNR target into a noise sigma.

    SNR is defined here as:

        SNR = peak_amplitude / sigma

    This definition is simple and explicit: a value of 5 means the pulse peak
    is five times the noise standard deviation.
    """
    if peak_amplitude <= 0:
        raise ValueError("peak_amplitude must be positive")
    if snr <= 0:
        raise ValueError("snr must be positive")
    return peak_amplitude / snr
