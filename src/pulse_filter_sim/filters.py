"""Simple digital filters used in the study."""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]


def moving_average(signal: FloatArray, window: int) -> FloatArray:
    """Apply a centered moving-average filter with edge padding.

    The symmetric kernel has zero phase, but smoothing can still move the
    maximum of an asymmetric pulse; a centered window is not shape-preserving.

    Zero padding (``mode='same'``) would make a constant signal dip at the
    boundaries and bias the baseline region, so the signal is edge-padded
    before the valid convolution. The output keeps the input length.
    """
    if window < 1:
        raise ValueError("window must be at least 1")
    if window % 2 == 0:
        raise ValueError("window must be odd to keep the filter centered")
    if window > signal.size:
        raise ValueError("window must not be larger than the signal")
    kernel = np.ones(window, dtype=np.float64) / float(window)
    pad = window // 2
    padded = np.pad(signal, (pad, pad), mode="edge")
    return np.convolve(padded, kernel, mode="valid")


def exponential_smoothing(signal: FloatArray, alpha: float) -> FloatArray:
    """Apply a causal single-pole exponential smoother.

    This filter is intentionally causal (it uses only current and past
    samples), so it demonstrates a timing/latency trade-off compared with the
    centered moving average.
    """
    if not 0.0 < alpha <= 1.0:
        raise ValueError("alpha must be in (0, 1]")
    out = np.empty_like(signal, dtype=np.float64)
    out[0] = signal[0]
    for i in range(1, signal.size):
        out[i] = alpha * signal[i] + (1.0 - alpha) * out[i - 1]
    return out
