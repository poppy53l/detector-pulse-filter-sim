"""Run the simulation and write plots/tables to disk."""

from __future__ import annotations

import argparse
import csv
from dataclasses import asdict, dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from numpy.typing import NDArray  # noqa: E402

from .filters import exponential_smoothing, matched_filter, moving_average  # noqa: E402
from .metrics import Metrics, measure  # noqa: E402
from .noise import add_gaussian_noise, sigma_for_peak_snr  # noqa: E402
from .peaks import PeakEstimator, estimate_peak  # noqa: E402
from .signal import biexponential_pulse, peak_index, time_axis  # noqa: E402

FloatArray = NDArray[np.float64]

NOISE_LEVELS = (
    ("low noise", 10.0),
    ("medium noise", 5.0),
    ("high noise", 2.5),
)
WINDOWS = (5, 21, 61)
ALPHAS = (0.2, 0.05)
MATCHED_WINDOW = 21  # the fixed moving average kept as the matched-filter baseline
ESTIMATORS: tuple[PeakEstimator, ...] = ("argmax", "parabolic")
LEVEL_COLORS = {
    "low noise": "#2a9d8f",
    "medium noise": "#e76f51",
    "high noise": "#6a4c93",
}


@dataclass(frozen=True, slots=True)
class RunResult:
    """One filtered run, for one noise realisation and one estimator."""

    noise_level: str
    snr: float
    sigma: float
    repeat: int
    filter_name: str
    parameter: str
    peak_estimator: str
    baseline_rms: float
    peak_value: float
    peak_error_pct: float
    peak_index: int
    peak_offset_samples: float
    peak_position_samples: float
    peak_time_error_samples: float
    peak_time_error_us: float


@dataclass(frozen=True, slots=True)
class Summary:
    """Mean and standard deviation over repeated noise realisations."""

    noise_level: str
    snr: float
    sigma: float
    filter_name: str
    parameter: str
    peak_estimator: str
    runs: int
    baseline_rms_mean: float
    baseline_rms_std: float
    peak_value_mean: float
    peak_value_std: float
    peak_error_pct_mean: float
    peak_error_pct_std: float
    timing_error_samples_mean: float
    timing_error_samples_std: float
    timing_error_us_mean: float
    timing_error_us_std: float


@dataclass(frozen=True, slots=True)
class SweepPoint:
    """Aggregated metrics for one moving-average window."""

    noise_level: str
    snr: float
    window: int
    baseline_rms_mean: float
    baseline_rms_std: float
    peak_error_pct_mean: float
    peak_error_pct_std: float
    timing_error_samples_mean: float
    timing_error_samples_std: float


@dataclass(frozen=True, slots=True)
class MatchedRun:
    """One paired moving-average / matched-filter run."""

    noise_level: str
    repeat: int
    filter_name: str
    amplitude_error_pct: float
    timing_offset_samples: float


@dataclass(frozen=True, slots=True)
class MatchedSummary:
    """Paired comparison against the optimal linear filter for a known shape."""

    noise_level: str
    snr: float
    filter_name: str
    runs: int
    amplitude_error_pct_mean: float
    amplitude_error_pct_std: float
    timing_offset_samples_mean: float
    timing_offset_samples_std: float


def _mean_std(values: list[float]) -> tuple[float, float]:
    """Return sample mean and sample standard deviation."""
    array = np.asarray(values, dtype=np.float64)
    mean = float(np.mean(array))
    std = float(np.std(array, ddof=1)) if array.size > 1 else 0.0
    return mean, std


def _run_row(
    *,
    noise_level: str,
    snr: float,
    sigma: float,
    repeat: int,
    filter_name: str,
    parameter: str,
    peak_estimator: str,
    metrics: Metrics,
) -> RunResult:
    return RunResult(
        noise_level=noise_level,
        snr=snr,
        sigma=sigma,
        repeat=repeat,
        filter_name=filter_name,
        parameter=parameter,
        peak_estimator=peak_estimator,
        **asdict(metrics),
    )


def _filter_variants(signal: FloatArray) -> list[tuple[str, str, FloatArray]]:
    """Return the filters compared for each noise realisation."""
    variants: list[tuple[str, str, FloatArray]] = [("none", "-", signal)]
    for window in WINDOWS:
        variants.append(
            ("moving_average", f"window={window}", moving_average(signal, window))
        )
    for alpha in ALPHAS:
        variants.append(
            (
                "exponential_smoothing",
                f"alpha={alpha}",
                exponential_smoothing(signal, alpha),
            )
        )
    return variants


def _collect_runs(
    *,
    t: FloatArray,
    true_peak_value: float,
    true_peak_index: int,
    baseline_end_s: float,
    noisy_by_level: dict[str, list[FloatArray]],
    sigmas: dict[str, float],
) -> list[RunResult]:
    runs: list[RunResult] = []
    for label, snr in NOISE_LEVELS:
        sigma = sigmas[label]
        for repeat, noisy in enumerate(noisy_by_level[label]):
            variants = _filter_variants(noisy)
            for estimator in ESTIMATORS:
                for filter_name, parameter, filtered in variants:
                    metrics = measure(
                        filtered,
                        t,
                        true_peak_value=true_peak_value,
                        true_peak_index=true_peak_index,
                        baseline_end_s=baseline_end_s,
                        peak_estimator=estimator,
                    )
                    runs.append(
                        _run_row(
                            noise_level=label,
                            snr=snr,
                            sigma=sigma,
                            repeat=repeat,
                            filter_name=filter_name,
                            parameter=parameter,
                            peak_estimator=estimator,
                            metrics=metrics,
                        )
                    )
    return runs


def _aggregate(runs: list[RunResult]) -> list[Summary]:
    """Group runs and report mean and sample standard deviation."""
    groups: dict[tuple[object, ...], list[RunResult]] = {}
    for run in runs:
        key = (
            run.noise_level,
            run.snr,
            run.sigma,
            run.filter_name,
            run.parameter,
            run.peak_estimator,
        )
        groups.setdefault(key, []).append(run)

    summaries: list[Summary] = []
    for group in groups.values():
        first = group[0]
        baseline_mean, baseline_std = _mean_std([r.baseline_rms for r in group])
        peak_mean, peak_std = _mean_std([r.peak_value for r in group])
        error_mean, error_std = _mean_std([r.peak_error_pct for r in group])
        timing_mean, timing_std = _mean_std([r.peak_time_error_samples for r in group])
        timing_us_mean, timing_us_std = _mean_std([r.peak_time_error_us for r in group])
        summaries.append(
            Summary(
                noise_level=first.noise_level,
                snr=first.snr,
                sigma=first.sigma,
                filter_name=first.filter_name,
                parameter=first.parameter,
                peak_estimator=first.peak_estimator,
                runs=len(group),
                baseline_rms_mean=baseline_mean,
                baseline_rms_std=baseline_std,
                peak_value_mean=peak_mean,
                peak_value_std=peak_std,
                peak_error_pct_mean=error_mean,
                peak_error_pct_std=error_std,
                timing_error_samples_mean=timing_mean,
                timing_error_samples_std=timing_std,
                timing_error_us_mean=timing_us_mean,
                timing_error_us_std=timing_us_std,
            )
        )
    return summaries


def _collect_sweep(
    *,
    t: FloatArray,
    true_peak_value: float,
    true_peak_index: int,
    baseline_end_s: float,
    noisy_by_level: dict[str, list[FloatArray]],
    sweep_max: int,
) -> list[SweepPoint]:
    sweep: list[SweepPoint] = []
    for label, snr in NOISE_LEVELS:
        for window in range(3, sweep_max + 1, 2):
            metrics = [
                measure(
                    moving_average(noisy, window),
                    t,
                    true_peak_value=true_peak_value,
                    true_peak_index=true_peak_index,
                    baseline_end_s=baseline_end_s,
                    peak_estimator="parabolic",
                )
                for noisy in noisy_by_level[label]
            ]
            rms_mean, rms_std = _mean_std([m.baseline_rms for m in metrics])
            error_mean, error_std = _mean_std([m.peak_error_pct for m in metrics])
            timing_mean, timing_std = _mean_std(
                [m.peak_time_error_samples for m in metrics]
            )
            sweep.append(
                SweepPoint(
                    noise_level=label,
                    snr=snr,
                    window=window,
                    baseline_rms_mean=rms_mean,
                    baseline_rms_std=rms_std,
                    peak_error_pct_mean=error_mean,
                    peak_error_pct_std=error_std,
                    timing_error_samples_mean=timing_mean,
                    timing_error_samples_std=timing_std,
                )
            )
    return sweep


def _matched_template(clean: FloatArray) -> FloatArray:
    """Return the clean pulse from its onset, for use as a template."""
    onset = int(np.flatnonzero(clean > 0.0)[0])
    return clean[onset:]


def _collect_matched(
    *,
    clean: FloatArray,
    true_peak_value: float,
    noisy_by_level: dict[str, list[FloatArray]],
) -> list[MatchedRun]:
    """Compare the fixed moving average with the matched filter, paired by run."""
    template = _matched_template(clean)
    ma_reference = estimate_peak(
        moving_average(clean, MATCHED_WINDOW), method="parabolic"
    ).position_samples
    mf_reference = estimate_peak(
        matched_filter(clean, template), method="parabolic"
    ).position_samples

    runs: list[MatchedRun] = []
    for label, _ in NOISE_LEVELS:
        for repeat, noisy in enumerate(noisy_by_level[label]):
            paired = (
                (
                    f"moving average {MATCHED_WINDOW}",
                    moving_average(noisy, MATCHED_WINDOW),
                    ma_reference,
                ),
                ("matched filter", matched_filter(noisy, template), mf_reference),
            )
            for name, filtered, reference in paired:
                estimate = estimate_peak(filtered, method="parabolic")
                runs.append(
                    MatchedRun(
                        noise_level=label,
                        repeat=repeat,
                        filter_name=name,
                        amplitude_error_pct=(
                            (estimate.value - true_peak_value) / true_peak_value * 100.0
                        ),
                        timing_offset_samples=estimate.position_samples - reference,
                    )
                )
    return runs


def _aggregate_matched(runs: list[MatchedRun]) -> list[MatchedSummary]:
    groups: dict[tuple[str, str], list[MatchedRun]] = {}
    for run in runs:
        groups.setdefault((run.noise_level, run.filter_name), []).append(run)

    summaries: list[MatchedSummary] = []
    for (label, filter_name), group in groups.items():
        amplitude_mean, amplitude_std = _mean_std(
            [r.amplitude_error_pct for r in group]
        )
        timing_mean, timing_std = _mean_std([r.timing_offset_samples for r in group])
        snr = next(snr for level, snr in NOISE_LEVELS if level == label)
        summaries.append(
            MatchedSummary(
                noise_level=label,
                snr=snr,
                filter_name=filter_name,
                runs=len(group),
                amplitude_error_pct_mean=amplitude_mean,
                amplitude_error_pct_std=amplitude_std,
                timing_offset_samples_mean=timing_mean,
                timing_offset_samples_std=timing_std,
            )
        )
    return summaries


def _plot_matched(runs: list[MatchedRun], output_dir: Path) -> None:
    names = (f"moving average {MATCHED_WINDOW}", "matched filter")
    colors = {names[0]: "#e76f51", names[1]: "#264653"}
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))

    medium = [run for run in runs if run.noise_level == "medium noise"]
    for name in names:
        values = [run.amplitude_error_pct for run in medium if run.filter_name == name]
        axes[0].hist(values, bins=15, alpha=0.55, color=colors[name], label=name)
    axes[0].set_xlabel("Amplitude error (%)")
    axes[0].set_ylabel("Runs")
    axes[0].set_title("Amplitude error, medium noise")
    axes[0].axvline(0.0, color="0.3", linewidth=0.8)
    axes[0].legend(fontsize=8)
    axes[0].grid(alpha=0.2)

    levels = [label for label, _ in NOISE_LEVELS]
    for name in names:
        stds: list[float] = []
        for label in levels:
            subset = [
                run
                for run in runs
                if run.noise_level == label and run.filter_name == name
            ]
            stds.append(_mean_std([run.timing_offset_samples for run in subset])[1])
        axes[1].plot(levels, stds, marker="o", color=colors[name], label=name)
    axes[1].set_ylabel("Timing jitter (samples, std)")
    axes[1].set_title("Timing jitter by noise level")
    axes[1].legend(fontsize=8)
    axes[1].grid(alpha=0.2)

    fig.suptitle("Matched filter against the fixed moving average")
    fig.tight_layout()
    fig.savefig(output_dir / "matched_filter.png", dpi=160)
    plt.close(fig)


def _write_matched_csv(runs: list[MatchedRun], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(asdict(runs[0]).keys()))
        writer.writeheader()
        for row in runs:
            writer.writerow(asdict(row))


def _write_matched_markdown(summaries: list[MatchedSummary], path: Path) -> None:
    headers = [
        "noise level",
        "filter",
        "runs",
        "amplitude bias (%)",
        "timing jitter (samples)",
    ]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in summaries:
        lines.append(
            "| "
            + " | ".join(
                [
                    row.noise_level,
                    row.filter_name,
                    str(row.runs),
                    f"{row.amplitude_error_pct_mean:+.2f} ± "
                    f"{row.amplitude_error_pct_std:.2f}",
                    f"{row.timing_offset_samples_mean:+.2f} ± "
                    f"{row.timing_offset_samples_std:.2f}",
                ]
            )
            + " |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _best_window(
    sweep: list[SweepPoint],
    level: str,
    *,
    max_peak_error: float = 1.0,
    max_timing_samples: float = 5.0,
) -> SweepPoint | None:
    """Pick the lowest-noise window that meets the accuracy constraints."""
    candidates = [point for point in sweep if point.noise_level == level]
    limits = (
        (max_peak_error, max_timing_samples),
        (2.0, 10.0),
        (5.0, 20.0),
        (float("inf"), float("inf")),
    )
    for peak_limit, timing_limit in limits:
        feasible = [
            point
            for point in candidates
            if abs(point.peak_error_pct_mean) <= peak_limit
            and abs(point.timing_error_samples_mean) <= timing_limit
        ]
        if feasible:
            return min(feasible, key=lambda point: point.baseline_rms_mean)
    return None


def _pareto_front(points: list[SweepPoint]) -> list[SweepPoint]:
    """Return non-dominated points for (baseline RMS, |peak bias|)."""
    ordered = sorted(points, key=lambda point: point.baseline_rms_mean)
    front: list[SweepPoint] = []
    best_bias = float("inf")
    for point in ordered:
        bias = abs(point.peak_error_pct_mean)
        if bias < best_bias:
            front.append(point)
            best_bias = bias
    return front


def _plot_noisy(
    t: FloatArray,
    clean: FloatArray,
    noisy_by_level: dict[str, list[FloatArray]],
    sigmas: dict[str, float],
    output_dir: Path,
) -> None:
    fig, axes = plt.subplots(len(NOISE_LEVELS), 1, figsize=(10, 8), sharex=True)
    for ax, (label, snr) in zip(axes, NOISE_LEVELS, strict=True):
        noisy = noisy_by_level[label][0]
        ax.plot(t * 1e3, noisy, color="#7aa6c2", linewidth=0.8, label="noisy")
        ax.plot(t * 1e3, clean, color="#111111", linewidth=1.5, label="clean")
        ax.set_ylabel("Amplitude")
        ax.set_title(f"{label} (SNR={snr:g}, sigma={sigmas[label]:.3f})")
        ax.grid(alpha=0.25)
    axes[-1].set_xlabel("Time (ms)")
    axes[0].legend(loc="upper right")
    fig.suptitle("Synthetic detector pulse at three noise levels")
    fig.tight_layout()
    fig.savefig(output_dir / "noisy_signals.png", dpi=160)
    plt.close(fig)


def _plot_filter_comparison(
    t: FloatArray,
    clean: FloatArray,
    medium_noisy: FloatArray,
    output_dir: Path,
) -> None:
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.plot(t * 1e3, medium_noisy, color="#c7d7e2", linewidth=0.8, label="noisy input")
    ax.plot(t * 1e3, clean, color="#111111", linewidth=1.6, label="clean")
    for window, color in [(5, "#2a9d8f"), (21, "#e76f51"), (61, "#6a4c93")]:
        filtered = moving_average(medium_noisy, window)
        ax.plot(
            t * 1e3,
            filtered,
            linewidth=1.2,
            color=color,
            label=f"moving average (window={window})",
        )
    ax.set_xlabel("Time (ms)")
    ax.set_ylabel("Amplitude")
    ax.set_title("Moving-average filter comparison (medium noise)")
    ax.grid(alpha=0.25)
    ax.legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    fig.savefig(output_dir / "filter_comparison.png", dpi=160)
    plt.close(fig)


def _plot_window_sweep(sweep: list[SweepPoint], output_dir: Path) -> None:
    fig, axes = plt.subplots(3, 1, figsize=(10, 10), sharex=True)
    for label, _ in NOISE_LEVELS:
        points = sorted(
            [point for point in sweep if point.noise_level == label],
            key=lambda point: point.window,
        )
        windows = np.array([point.window for point in points])
        color = LEVEL_COLORS[label]

        rms_mean = np.array([point.baseline_rms_mean for point in points])
        rms_std = np.array([point.baseline_rms_std for point in points])
        axes[0].plot(windows, rms_mean, color=color, label=label)
        axes[0].fill_between(
            windows, rms_mean - rms_std, rms_mean + rms_std, color=color, alpha=0.18
        )

        error_mean = np.array([point.peak_error_pct_mean for point in points])
        error_std = np.array([point.peak_error_pct_std for point in points])
        axes[1].plot(windows, error_mean, color=color, label=label)
        axes[1].fill_between(
            windows,
            error_mean - error_std,
            error_mean + error_std,
            color=color,
            alpha=0.18,
        )

        timing_mean = np.array([point.timing_error_samples_mean for point in points])
        timing_std = np.array([point.timing_error_samples_std for point in points])
        axes[2].plot(windows, timing_mean, color=color, label=label)
        axes[2].fill_between(
            windows,
            timing_mean - timing_std,
            timing_mean + timing_std,
            color=color,
            alpha=0.18,
        )

    axes[0].set_ylabel("Baseline RMS")
    axes[1].set_ylabel("Peak bias (%)")
    axes[2].set_ylabel("Timing error (samples)")
    axes[1].axhline(0.0, color="0.4", linewidth=0.8)
    axes[2].axhline(0.0, color="0.4", linewidth=0.8)
    axes[2].set_xlabel("Moving-average window (samples)")
    for ax in axes:
        ax.grid(alpha=0.25)
    axes[0].legend(loc="best")
    fig.suptitle("Window sweep with mean ± standard deviation (parabolic estimator)")
    fig.tight_layout()
    fig.savefig(output_dir / "window_sweep.png", dpi=160)
    plt.close(fig)


def _plot_pareto(sweep: list[SweepPoint], output_dir: Path) -> None:
    fig, ax = plt.subplots(figsize=(8, 5))
    for index, (label, _) in enumerate(NOISE_LEVELS):
        points = sorted(
            [point for point in sweep if point.noise_level == label],
            key=lambda point: point.window,
        )
        color = LEVEL_COLORS[label]
        rms_values = np.array([point.baseline_rms_mean for point in points])
        bias_values = np.array([abs(point.peak_error_pct_mean) for point in points])
        ax.plot(
            rms_values,
            bias_values,
            color=color,
            marker="o",
            markersize=3,
            linewidth=1,
            label=label,
        )
        for point in points:
            if point.window in WINDOWS:
                ax.annotate(
                    str(point.window),
                    (point.baseline_rms_mean, abs(point.peak_error_pct_mean)),
                    textcoords="offset points",
                    xytext=(4, 4),
                    fontsize=7,
                    color=color,
                )
        front = _pareto_front(points)
        ax.plot(
            [point.baseline_rms_mean for point in front],
            [abs(point.peak_error_pct_mean) for point in front],
            color="black",
            linestyle="--",
            linewidth=1,
            label="Pareto front" if index == 0 else None,
        )
    ax.set_xscale("log")
    ax.set_xlabel("Baseline RMS (noise remaining)")
    ax.set_ylabel("|Peak bias| (%)")
    ax.set_title("Noise versus peak-bias trade-off (parabolic estimator)")
    ax.grid(alpha=0.25, which="both")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(output_dir / "pareto.png", dpi=160)
    plt.close(fig)


def _write_runs_csv(runs: list[RunResult], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(asdict(runs[0]).keys()))
        writer.writeheader()
        for row in runs:
            writer.writerow(asdict(row))


def _write_summary_csv(summaries: list[Summary], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(asdict(summaries[0]).keys()))
        writer.writeheader()
        for row in summaries:
            writer.writerow(asdict(row))


def _write_sweep_csv(sweep: list[SweepPoint], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(asdict(sweep[0]).keys()))
        writer.writeheader()
        for row in sweep:
            writer.writerow(asdict(row))


def _write_markdown(summaries: list[Summary], path: Path) -> None:
    headers = [
        "noise level",
        "SNR",
        "filter",
        "parameter",
        "estimator",
        "runs",
        "baseline RMS",
        "peak",
        "peak error (%)",
        "timing error (samples)",
        "timing error (us)",
    ]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in summaries:
        lines.append(
            "| "
            + " | ".join(
                [
                    row.noise_level,
                    f"{row.snr:g}",
                    row.filter_name,
                    row.parameter,
                    row.peak_estimator,
                    str(row.runs),
                    f"{row.baseline_rms_mean:.4f} ± {row.baseline_rms_std:.4f}",
                    f"{row.peak_value_mean:.4f} ± {row.peak_value_std:.4f}",
                    f"{row.peak_error_pct_mean:+.2f} ± {row.peak_error_pct_std:.2f}",
                    f"{row.timing_error_samples_mean:+.2f} ± "
                    f"{row.timing_error_samples_std:.2f}",
                    f"{row.timing_error_us_mean:+.1f} ± {row.timing_error_us_std:.1f}",
                ]
            )
            + " |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def print_summary(
    summaries: list[Summary],
    sweep: list[SweepPoint],
    matched: list[MatchedSummary],
) -> None:
    """Print a compact human-readable summary."""
    for row in summaries:
        print(
            f"{row.noise_level:12} {row.filter_name:22} {row.parameter:10} "
            f"{row.peak_estimator:9} "
            f"rms={row.baseline_rms_mean:.4f}±{row.baseline_rms_std:.4f} "
            f"peak_err={row.peak_error_pct_mean:+.2f}±"
            f"{row.peak_error_pct_std:.2f}% "
            f"dt={row.timing_error_samples_mean:+.2f}±"
            f"{row.timing_error_samples_std:.2f} samp"
        )
    print("\nBest moving-average window (parabolic peak estimate):")
    print(
        "  minimize baseline RMS subject to |peak bias| <= 1% and |timing| <= 5 samples"
    )
    for label, _ in NOISE_LEVELS:
        best = _best_window(sweep, label)
        if best is not None:
            print(
                f"  {label:12} window={best.window:3d}  "
                f"rms={best.baseline_rms_mean:.4f}  "
                f"peak_err={best.peak_error_pct_mean:+.2f}%  "
                f"dt={best.timing_error_samples_mean:+.2f} samp"
            )
    print("\nMatched filter against the fixed moving average (parabolic estimate):")
    print("  amplitude error is relative to the true peak; timing jitter is the")
    print("  standard deviation about each filter's own response to the clean pulse")
    for row in matched:
        print(
            f"  {row.noise_level:12} {row.filter_name:20} "
            f"amp={row.amplitude_error_pct_mean:+.2f}±"
            f"{row.amplitude_error_pct_std:.2f}%  "
            f"jitter={row.timing_offset_samples_std:.2f} samp"
        )


def simulate(
    *,
    seed: int = 7,
    repeats: int = 50,
    sweep_max: int = 101,
    output_dir: Path,
) -> tuple[list[RunResult], list[Summary], list[SweepPoint], list[MatchedSummary]]:
    """Run the full comparison and save figures/tables."""
    if seed < 0:
        raise ValueError("seed must be non-negative")
    if repeats < 1:
        raise ValueError("repeats must be at least 1")
    if sweep_max < 3:
        raise ValueError("sweep_max must be at least 3")
    if sweep_max % 2 == 0:
        raise ValueError("sweep_max must be an odd number")

    t = time_axis(duration_ms=10.0, sample_rate_hz=100_000.0)
    if sweep_max > t.size:
        raise ValueError("sweep_max must not exceed the number of samples")

    output_dir.mkdir(parents=True, exist_ok=True)

    clean = biexponential_pulse(
        t,
        amplitude=1.0,
        t0_s=0.002,
        tau_rise_s=0.00008,
        tau_decay_s=0.0006,
    )
    true_peak_idx = peak_index(clean)
    true_peak = float(clean[true_peak_idx])
    baseline_end_s = 0.0015  # pre-pulse region

    noisy_by_level: dict[str, list[FloatArray]] = {}
    sigmas: dict[str, float] = {}
    for level_index, (label, snr) in enumerate(NOISE_LEVELS):
        sigma = sigma_for_peak_snr(true_peak, snr)
        sigmas[label] = sigma
        rng = np.random.default_rng([seed, level_index])
        noisy_by_level[label] = [
            add_gaussian_noise(clean, sigma=sigma, rng=rng) for _ in range(repeats)
        ]

    _plot_noisy(t, clean, noisy_by_level, sigmas, output_dir)
    _plot_filter_comparison(t, clean, noisy_by_level["medium noise"][0], output_dir)

    runs = _collect_runs(
        t=t,
        true_peak_value=true_peak,
        true_peak_index=true_peak_idx,
        baseline_end_s=baseline_end_s,
        noisy_by_level=noisy_by_level,
        sigmas=sigmas,
    )
    summaries = _aggregate(runs)
    sweep = _collect_sweep(
        t=t,
        true_peak_value=true_peak,
        true_peak_index=true_peak_idx,
        baseline_end_s=baseline_end_s,
        noisy_by_level=noisy_by_level,
        sweep_max=sweep_max,
    )
    matched_runs = _collect_matched(
        clean=clean,
        true_peak_value=true_peak,
        noisy_by_level=noisy_by_level,
    )
    matched_summaries = _aggregate_matched(matched_runs)

    _plot_window_sweep(sweep, output_dir)
    _plot_pareto(sweep, output_dir)
    _plot_matched(matched_runs, output_dir)
    _write_runs_csv(runs, output_dir / "metrics.csv")
    _write_summary_csv(summaries, output_dir / "metrics_summary.csv")
    _write_sweep_csv(sweep, output_dir / "window_sweep.csv")
    _write_matched_csv(matched_runs, output_dir / "matched_filter.csv")
    _write_markdown(summaries, output_dir / "metrics.md")
    _write_matched_markdown(matched_summaries, output_dir / "matched_filter.md")
    return runs, summaries, sweep, matched_summaries


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="pulse-filter-sim",
        description="Simulate detector pulse recovery from noise and compare filters.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("results"),
        help="directory for plots and metric tables (default: results)",
    )
    parser.add_argument("--seed", type=int, default=7, help="random seed")
    parser.add_argument(
        "--repeats",
        type=int,
        default=50,
        help="number of independent noise realisations per level (default: 50)",
    )
    parser.add_argument(
        "--sweep-max",
        type=int,
        default=101,
        help="largest odd moving-average window in the sweep (default: 101)",
    )
    args = parser.parse_args(argv)

    try:
        _, summaries, sweep, matched = simulate(
            seed=args.seed,
            repeats=args.repeats,
            sweep_max=args.sweep_max,
            output_dir=args.output_dir,
        )
    except ValueError as exc:
        parser.error(str(exc))

    print_summary(summaries, sweep, matched)
    print(f"\nWrote results to {args.output_dir}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
