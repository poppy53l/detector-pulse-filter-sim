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

from .filters import exponential_smoothing, moving_average  # noqa: E402
from .metrics import Metrics, measure  # noqa: E402
from .noise import add_gaussian_noise, sigma_for_peak_snr  # noqa: E402
from .signal import biexponential_pulse, peak_index, time_axis  # noqa: E402


@dataclass(frozen=True, slots=True)
class CaseResult:
    noise_level: str
    snr: float
    sigma: float
    filter_name: str
    parameter: str
    baseline_rms: float
    peak_value: float
    peak_error_pct: float
    peak_time_error_samples: int
    peak_time_error_us: float


def _row(
    *,
    noise_level: str,
    snr: float,
    sigma: float,
    filter_name: str,
    parameter: str,
    metrics: Metrics,
) -> CaseResult:
    return CaseResult(
        noise_level=noise_level,
        snr=snr,
        sigma=sigma,
        filter_name=filter_name,
        parameter=parameter,
        **asdict(metrics),
    )


def simulate(
    *,
    seed: int = 7,
    output_dir: Path,
) -> list[CaseResult]:
    """Run the full comparison and save figures/tables."""
    output_dir.mkdir(parents=True, exist_ok=True)

    t = time_axis(duration_ms=10.0, sample_rate_hz=100_000.0)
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

    noise_levels = [
        ("low noise", 10.0),
        ("medium noise", 5.0),
        ("high noise", 2.5),
    ]
    windows = [5, 21, 61]

    results: list[CaseResult] = []
    rng = np.random.default_rng(seed)

    # Figure 1: clean + noisy signals.
    fig, axes = plt.subplots(len(noise_levels), 1, figsize=(10, 8), sharex=True)
    for ax, (label, snr) in zip(axes, noise_levels, strict=True):
        sigma = sigma_for_peak_snr(true_peak, snr)
        noisy = add_gaussian_noise(clean, sigma=sigma, rng=rng)
        ax.plot(t * 1e3, noisy, color="#7aa6c2", linewidth=0.8, label="noisy")
        ax.plot(t * 1e3, clean, color="#111111", linewidth=1.5, label="clean")
        ax.set_ylabel("Amplitude")
        ax.set_title(f"{label} (SNR={snr:g}, sigma={sigma:.3f})")
        ax.grid(alpha=0.25)
    axes[-1].set_xlabel("Time (ms)")
    axes[0].legend(loc="upper right")
    fig.suptitle("Synthetic detector pulse at three noise levels")
    fig.tight_layout()
    fig.savefig(output_dir / "noisy_signals.png", dpi=160)
    plt.close(fig)

    # Figure 2: filter comparison on the medium-noise case.
    # Recreate the same draw sequence as Figure 1 (low, then medium).
    rng_plot = np.random.default_rng(seed)
    _low_noisy = add_gaussian_noise(
        clean, sigma=sigma_for_peak_snr(true_peak, 10.0), rng=rng_plot
    )
    medium_sigma = sigma_for_peak_snr(true_peak, 5.0)
    medium_noisy = add_gaussian_noise(clean, sigma=medium_sigma, rng=rng_plot)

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

    # Metrics table over all noise levels and filters.
    rng = np.random.default_rng(seed)
    for label, snr in noise_levels:
        sigma = sigma_for_peak_snr(true_peak, snr)
        noisy = add_gaussian_noise(clean, sigma=sigma, rng=rng)

        noisy_metrics = measure(
            noisy,
            t,
            true_peak_value=true_peak,
            true_peak_index=true_peak_idx,
            baseline_end_s=baseline_end_s,
        )
        results.append(
            _row(
                noise_level=label,
                snr=snr,
                sigma=sigma,
                filter_name="none",
                parameter="-",
                metrics=noisy_metrics,
            )
        )

        for window in windows:
            filtered = moving_average(noisy, window)
            metrics = measure(
                filtered,
                t,
                true_peak_value=true_peak,
                true_peak_index=true_peak_idx,
                baseline_end_s=baseline_end_s,
            )
            results.append(
                _row(
                    noise_level=label,
                    snr=snr,
                    sigma=sigma,
                    filter_name="moving_average",
                    parameter=f"window={window}",
                    metrics=metrics,
                )
            )

        # A small "better than baseline" extra: causal exponential smoother.
        for alpha in (0.2, 0.05):
            filtered = exponential_smoothing(noisy, alpha)
            metrics = measure(
                filtered,
                t,
                true_peak_value=true_peak,
                true_peak_index=true_peak_idx,
                baseline_end_s=baseline_end_s,
            )
            results.append(
                _row(
                    noise_level=label,
                    snr=snr,
                    sigma=sigma,
                    filter_name="exponential_smoothing",
                    parameter=f"alpha={alpha}",
                    metrics=metrics,
                )
            )

    _write_csv(results, output_dir / "metrics.csv")
    _write_markdown(results, output_dir / "metrics.md")
    return results


def _write_csv(results: list[CaseResult], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(asdict(results[0]).keys()))
        writer.writeheader()
        for row in results:
            writer.writerow(asdict(row))


def _write_markdown(results: list[CaseResult], path: Path) -> None:
    headers = [
        "noise level",
        "SNR",
        "filter",
        "parameter",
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
    for row in results:
        lines.append(
            "| "
            + " | ".join(
                [
                    row.noise_level,
                    f"{row.snr:g}",
                    row.filter_name,
                    row.parameter,
                    f"{row.baseline_rms:.4f}",
                    f"{row.peak_value:.4f}",
                    f"{row.peak_error_pct:+.2f}",
                    str(row.peak_time_error_samples),
                    f"{row.peak_time_error_us:+.1f}",
                ]
            )
            + " |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def print_summary(results: list[CaseResult]) -> None:
    """Print a compact human-readable summary."""
    for row in results:
        print(
            f"{row.noise_level:12} {row.filter_name:22} {row.parameter:10} "
            f"rms={row.baseline_rms:.4f} peak_err={row.peak_error_pct:+.2f}% "
            f"dt={row.peak_time_error_samples:+d} samp"
        )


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
    args = parser.parse_args(argv)

    results = simulate(seed=args.seed, output_dir=args.output_dir)
    print_summary(results)
    print(f"\nWrote results to {args.output_dir}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
