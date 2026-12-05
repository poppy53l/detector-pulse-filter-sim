"""Metrics for comparing filter performance."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from .peaks import PeakEstimator, estimate_peak

FloatArray = NDArray[np.float64]


@dataclass(frozen=True, slots=True)
class Metrics:
    """Measured quality of a filtered signal."""

    baseline_rms: float
    peak_value: float
    peak_error_pct: float
    peak_index: int
    peak_offset_samples: float
    peak_position_samples: float
    peak_time_error_samples: float
    peak_time_error_us: float


def rms(signal: FloatArray) -> float:
    """Root-mean-square value of a signal."""
    if signal.size == 0:
        raise ValueError("signal must not be empty")
    value = float(np.sqrt(np.mean(np.square(signal))))
    return value


def baseline_mask(t: FloatArray, *, end_s: float) -> NDArray[np.bool_]:
    """Select samples before ``end_s`` as the pre-pulse baseline region."""
    mask = t < end_s
    if not np.any(mask):
        raise ValueError("baseline region is empty; adjust end_s")
    return mask


def measure(
    filtered: FloatArray,
    t: FloatArray,
    *,
    true_peak_value: float,
    true_peak_index: int,
    baseline_end_s: float,
    peak_estimator: PeakEstimator = "argmax",
) -> Metrics:
    """Measure noise and peak accuracy for a filtered signal."""
    if filtered.shape != t.shape:
        raise ValueError("filtered and t must have the same shape")
    if true_peak_value == 0:
        raise ValueError("true_peak_value must not be zero")

    mask = baseline_mask(t, end_s=baseline_end_s)
    baseline = filtered[mask]
    estimate = estimate_peak(filtered, method=peak_estimator)
    dt_us = float((t[1] - t[0]) * 1e6) if t.size > 1 else 0.0

    peak_error_pct = ((estimate.value - true_peak_value) / true_peak_value) * 100.0
    timing_error_samples = estimate.position_samples - true_peak_index
    timing_error_us = timing_error_samples * dt_us

    return Metrics(
        baseline_rms=rms(baseline),
        peak_value=estimate.value,
        peak_error_pct=peak_error_pct,
        peak_index=estimate.index,
        peak_offset_samples=estimate.offset_samples,
        peak_position_samples=estimate.position_samples,
        peak_time_error_samples=timing_error_samples,
        peak_time_error_us=timing_error_us,
    )
