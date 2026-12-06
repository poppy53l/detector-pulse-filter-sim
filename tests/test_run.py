"""Tests for the simulation orchestration."""

from __future__ import annotations

from pathlib import Path

import pytest

from pulse_filter_sim.run import ESTIMATORS, NOISE_LEVELS, simulate


def test_simulate_writes_outputs(tmp_path: Path) -> None:
    runs, summaries, sweep, matched = simulate(
        seed=1,
        repeats=2,
        sweep_max=5,
        output_dir=tmp_path,
    )
    filters_per_estimator = 6  # none + 3 moving averages + 2 exponential
    assert len(runs) == len(NOISE_LEVELS) * 2 * filters_per_estimator * len(ESTIMATORS)
    assert len(summaries) == len(NOISE_LEVELS) * filters_per_estimator * len(ESTIMATORS)
    assert len(sweep) == len(NOISE_LEVELS) * 2  # windows 3 and 5
    assert len(matched) == len(NOISE_LEVELS) * 2  # moving average + matched filter
    for name in (
        "noisy_signals.png",
        "filter_comparison.png",
        "window_sweep.png",
        "pareto.png",
        "matched_filter.png",
        "metrics.csv",
        "metrics_summary.csv",
        "window_sweep.csv",
        "matched_filter.csv",
        "metrics.md",
        "matched_filter.md",
    ):
        assert (tmp_path / name).exists()


@pytest.mark.parametrize("repeats,sweep_max", [(0, 5), (2, 4), (2, 1)])
def test_simulate_rejects_invalid_settings(
    tmp_path: Path,
    repeats: int,
    sweep_max: int,
) -> None:
    with pytest.raises(ValueError):
        simulate(
            seed=1,
            repeats=repeats,
            sweep_max=sweep_max,
            output_dir=tmp_path,
        )


def test_matched_filter_reduces_timing_jitter(tmp_path: Path) -> None:
    _, _, _, matched = simulate(
        seed=7,
        repeats=10,
        sweep_max=5,
        output_dir=tmp_path,
    )
    medium = {
        row.filter_name: row for row in matched if row.noise_level == "medium noise"
    }
    baseline = medium["moving average 21"]
    optimal = medium["matched filter"]
    assert optimal.timing_offset_samples_std < 0.5 * baseline.timing_offset_samples_std
