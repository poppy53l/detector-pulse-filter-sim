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


def matched_filter(signal: FloatArray, template: FloatArray) -> FloatArray:
    """Correlate a signal with a known pulse shape and return an amplitude.

    The output is the least-squares amplitude of ``template`` at each possible
    start position, not the filtered waveform:

        y[n] = sum_k x[n + k] * h[k] / sum_k h[k]^2

    With ``x = A * h`` the output equals ``A`` at the start of the pulse, so the
    scale is preserved and no separate calibration is needed. Because the
    template spans the whole pulse, the output peak marks the pulse *onset*, not
    the pulse maximum. That is why this filter is compared on amplitude bias and
    timing jitter against its own response to the clean pulse; a pre-pulse
    baseline RMS, as used for the local smoothers, has no clean region here.
    """
    if signal.ndim != 1 or template.ndim != 1:
        raise ValueError("signal and template must be one-dimensional")
    if template.size == 0:
        raise ValueError("template must not be empty")
    if template.size > signal.size:
        raise ValueError("template must not be longer than the signal")
    energy = float(np.sum(template * template))
    if energy <= 0.0:
        raise ValueError("template must not be all zeros")

    full = np.correlate(signal, template, mode="full")
    start = template.size - 1
    return full[start : start + signal.size] / energy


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
