"""Sub-sample peak estimators."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]
PeakEstimator = Literal["argmax", "parabolic"]


@dataclass(frozen=True, slots=True)
class PeakEstimate:
    """Estimated peak location and height.

    ``offset_samples`` is the sub-sample correction relative to the largest
    sample at ``index``. ``position_samples`` is ``index + offset_samples``.
    """

    index: int
    offset_samples: float
    position_samples: float
    value: float


def estimate_peak(
    signal: FloatArray,
    *,
    method: PeakEstimator = "argmax",
) -> PeakEstimate:
    """Estimate the peak of a sampled signal.

    ``argmax`` returns the largest sample and is the simplest possible
    estimator. ``parabolic`` fits a parabola to the three samples around the
    maximum and returns its vertex, which gives a sub-sample position and a
    less biased height for smooth peaks.

    A parabola through ``(-1, left)``, ``(0, peak)`` and ``(1, right)`` has its
    vertex at

        offset = 0.5 * (left - right) / (left - 2 * peak + right)

    and the vertex value is ``peak + 0.25 * (right - left) * offset``. The
    offset is clipped to [-0.5, 0.5] so a noisy, non-quadratic maximum cannot
    place the peak outside the interval between its neighbours.
    """
    if signal.size == 0:
        raise ValueError("signal must not be empty")
    if method not in ("argmax", "parabolic"):
        raise ValueError("method must be 'argmax' or 'parabolic'")

    index = int(np.argmax(signal))
    peak_value = float(signal[index])

    if method == "argmax" or index == 0 or index == signal.size - 1:
        return PeakEstimate(index, 0.0, float(index), peak_value)

    left = float(signal[index - 1])
    right = float(signal[index + 1])
    if left == peak_value or right == peak_value:
        # A flat top has no unique parabola vertex; keep the sample position.
        return PeakEstimate(index, 0.0, float(index), peak_value)

    denominator = left - 2.0 * peak_value + right
    if denominator == 0.0:
        return PeakEstimate(index, 0.0, float(index), peak_value)

    offset = 0.5 * (left - right) / denominator
    offset = float(np.clip(offset, -0.5, 0.5))
    value = peak_value + 0.25 * (right - left) * offset
    return PeakEstimate(index, offset, index + offset, value)
