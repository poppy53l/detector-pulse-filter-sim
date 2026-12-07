# Can a simple filter recover a detector pulse from noise?

A reproducible simulation that studies how well simple digital filters recover a
detector-like pulse from additive noise, including the cost in peak height and
timing accuracy.

**All data in this repository is synthetic.** The pulse is a mathematical model
inspired by detector front-end signals; it is not measured data and it does not
represent any specific experiment.

![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![Version](https://img.shields.io/badge/version-0.3.0-blue)
![CI](https://github.com/poppy53l/detector-pulse-filter-sim/actions/workflows/ci.yml/badge.svg)
![License](https://img.shields.io/badge/license-MIT-green)

## The question

> If a detector produces a short pulse buried in noise, how much can a simple
> filter improve the measurement — and what does that improvement cost in peak
> height and timing accuracy?

## Short answer

With **50 independent noise realisations per level**, a centered moving average
is the best of the *local* smoothers tested. Under a strict **1% peak-bias and
5-sample timing** constraint, the best window shifts with noise: **13 samples at
low noise, 19 at medium, and 21 at high**.

But a local smoother is not the optimal filter. Adding the **matched filter** —
the best linear estimator when the pulse shape is known — removes the peak bias
(−3.32% → −0.01% at low noise) and cuts the timing jitter by about **4×**
(2.69 → 0.68 samples at medium noise), at the cost of needing a reliable
template. That comparison is in
[Against the matched filter](#against-the-matched-filter).

At medium noise, the 21-sample window reduces the pre-pulse RMS from
**0.199 ± 0.012** to **0.043 ± 0.009** (about **4.7×**) while holding the peak
bias to **−1.7 ± 3.9%**. The estimated peak occurred **2.9 samples later on
average**, with a **standard deviation of 2.7 samples**.

Wider windows buy more noise reduction but **bias the peak low**: window 61
cuts the RMS further but under-reads the peak by about **20%** at every noise
level. A causal exponential smoother shows the same trade-off with a visible
lag. A parabolic peak estimator gives only a marginal improvement at 100 kHz,
because the pulse is already well oversampled.

## What is simulated

### Pulse model

A bi-exponential shape: it rises quickly and decays more slowly.

```text
v(t) = A_norm · (exp(-(t−t₀)/τ_decay) − exp(-(t−t₀)/τ_rise)),  t ≥ t₀
v(t) = 0,                                                       t < t₀
```

| Parameter | Value |
|---|---|
| Sampling rate | 100 kHz (10 µs per sample) |
| Record length | 10 ms (1000 samples) |
| Pulse onset `t₀` | 2 ms |
| Rise constant `τ_rise` | 80 µs |
| Decay constant `τ_decay` | 600 µs |
| Amplitude | 1.0 |

`A_norm` is chosen so the clean peak is exactly the requested amplitude.

### Noise model

Zero-mean Gaussian noise with standard deviation `σ`. The signal-to-noise ratio
is defined explicitly as **peak amplitude over noise sigma**:

```text
SNR = peak / σ
```

Three levels are used:

| Level | SNR | σ |
|---|---|---|
| Low noise | 10 | 0.100 |
| Medium noise | 5 | 0.200 |
| High noise | 2.5 | 0.400 |

The seed is fixed (`--seed 7`), and each noise level uses a deterministic child
seed. Every figure and table is reproducible. `--repeats` controls the number
of independent realisations per level; the default is 50.

### Filters compared

| Filter | Settings | Property |
|---|---|---|
| None | — | raw noisy baseline |
| Moving average | 5, 21, 61; sweep 3–101 | centered, symmetric kernel |
| Exponential smoothing | α = 0.2, 0.05 | causal, introduces delay |
| Matched filter | the clean pulse as template | optimal linear filter for a known shape |

The moving-average window is centered on each sample and edge-padded so the
output length and baseline level are preserved. Smoothing can still shift the
measured peak of an asymmetric pulse, especially with wider windows. The
exponential smoother is causal, which makes its latency explicit.

### Peak estimators

| Estimator | Description |
|---|---|
| `argmax` | largest sample |
| `parabolic` | vertex of a parabola through the maximum and its two neighbours |

The parabolic estimator adds sub-sample timing information and can reduce the
height bias of a smooth peak. It is not a matched filter.

### Metrics and error bars

Measured on the filtered signal and compared with the clean pulse:

- **Baseline RMS** — RMS of the pre-pulse region (`t < 1.5 ms`), i.e. how much
  noise remains where the signal should be zero.
- **Peak bias (%)** — `(measured peak − true peak) / true peak × 100`.
- **Timing error** — difference between the filtered and clean peak positions,
  reported in samples and microseconds (1 sample = 10 µs).

Every value is reported as **mean ± sample standard deviation** over the
independent noise realisations. The full per-run data is in
[`results/metrics.csv`](results/metrics.csv); the aggregated table is
[`results/metrics.md`](results/metrics.md).

## Results

![Filter comparison](results/filter_comparison.png)

*Medium-noise case (SNR = 5). The raw signal is in pale blue, the clean pulse
in black, and three moving-average windows in colour.*

![Noisy signals](results/noisy_signals.png)

*The clean pulse and one representative noise realisation at each level.*

![Window sweep](results/window_sweep.png)

*Baseline RMS, peak bias, and timing error versus moving-average window. Lines
show the mean over 50 noise realisations; bands show ±1 standard deviation. The
parabolic estimator is used here.*

![Pareto plot](results/pareto.png)

*Noise versus absolute peak bias for every window. The dashed line marks the
non-dominated (Pareto) points for each noise level. Window labels are shown for
5, 21, and 61 samples.*

### Medium noise (SNR = 5, parabolic estimator)

| Filter | Baseline RMS | Peak bias | Timing error |
|---|---:|---:|---:|
| None | 0.1992 ± 0.0118 | +37.98 ± 11.13% | +2.99 ± 7.38 samples |
| Moving average, window 5 | 0.0868 ± 0.0087 | +11.24 ± 5.59% | +2.08 ± 5.35 samples |
| **Moving average, window 21** | **0.0426 ± 0.0089** | **−1.67 ± 3.85%** | **+2.88 ± 2.69 samples** |
| Moving average, window 61 | 0.0322 ± 0.0129 | −19.68 ± 2.69% | +15.23 ± 1.32 samples |
| Exponential smoothing, α = 0.2 | 0.0674 ± 0.0087 | +4.55 ± 4.73% | +7.25 ± 4.85 samples |
| Exponential smoothing, α = 0.05 | 0.0518 ± 0.0235 | −21.45 ± 2.52% | +24.35 ± 4.62 samples |

### Best window under the stated constraint

The selection rule minimizes baseline RMS subject to `|peak bias| ≤ 1%` and
`|timing error| ≤ 5 samples`; if no window satisfies both, the limits are
relaxed. This is an explicit engineering choice, not a universal optimum.

| Noise level | Best window | Baseline RMS | Peak bias | Timing error |
|---|---:|---:|---:|---:|
| Low | 13 | 0.0287 | −0.65% | +1.55 samples |
| Medium | 19 | 0.0445 | −0.95% | +2.31 samples |
| High | 21 | 0.0900 | −0.46% | +3.84 samples |

The fixed 21-sample window is close to this optimum. At low noise it gives
−3.3% peak bias and 0.023 RMS; at high noise it gives −0.5% bias and 0.090 RMS.
The full table for all levels, filters, and estimators is in
[`results/metrics.md`](results/metrics.md).

## Against the matched filter

The sweep above only compares smoothing windows. A matched filter knows the pulse
shape and integrates the whole waveform, so in white noise it is the best linear
estimator available. It is the baseline a reviewer asks for, and it was missing
from the first version of this study.

![Matched filter](results/matched_filter.png)

*Left: amplitude error over the 50 noise realisations at medium noise. Right:
timing jitter (standard deviation) at each level. The matched filter is the dark
series.*

| Noise level | Filter | Amplitude bias | Timing jitter (std) |
|---|---|---:|---:|
| Low | Moving average, window 21 | −3.32 ± 2.45% | 1.58 samples |
| Low | **Matched filter** | **−0.01 ± 1.64%** | **0.35 samples** |
| Medium | Moving average, window 21 | −1.67 ± 3.85% | 2.69 samples |
| Medium | **Matched filter** | **+0.03 ± 2.71%** | **0.68 samples** |
| High | Moving average, window 21 | −0.46 ± 6.88% | 6.07 samples |
| High | **Matched filter** | **−0.83 ± 5.58%** | **1.27 samples** |

The matched filter removes the peak bias and reduces the timing jitter by
roughly a factor of four at every noise level. The amplitude *spread* improves
much less (−1.67 ± 3.85% → +0.03 ± 2.71%), because both estimators are limited by
the same prefactor noise; what the matched filter buys is an unbiased amplitude
and a sharper timing estimate.

Two caveats keep this honest:

- **The output peaks at the pulse onset, not at the maximum.** The template spans
  the whole pulse, so its alignment is the onset. Timing is therefore measured
  against each filter's own response to the clean pulse, not against the raw
  maximum.
- **The pre-pulse baseline RMS is not comparable.** A matched filter has no clean
  pre-pulse region in its output; every output sample sees part of the pulse.
  The comparison is on amplitude bias and timing jitter, the metrics both
  estimators actually produce.

This is an upper bound for a matched filter, not a practical recommendation: the
template is the *exact* pulse used to generate the data. A real detector would
have to estimate it from calibration data, and template mismatch is not studied
here.

## What I found

1. **Single-run numbers were fragile.** The no-filter peak bias at medium noise
   is **+38.0 ± 11.2%**. One noise realisation can easily read +30% or +45%, so
   the mean and spread matter more than any single number.

2. **Noise falls roughly as `σ/√W`, until the pulse is over-smoothed.** For the
   medium case, theory predicts `0.200/√21 ≈ 0.0436` for a 21-sample average;
   the measured baseline RMS was `0.0426 ± 0.0089`. Window 61 measures
   `0.0322 ± 0.0129` rather than the simple `0.0256` prediction, partly because
   edge padding raises the variance near the start of the record.

3. **The optimal window shifts with SNR.** More noise calls for more averaging:
   the constrained optimum moves from 13 samples at low noise to 19 at medium
   and 21 at high. The peak-bias limit, not the noise limit, is what stops the
   window from growing further.

4. **Peak bias is the hidden cost.** Window 61 is 610 µs wide, comparable to
   `τ_decay = 600 µs`, so it averages over the decay and flattens the maximum.
   The result is a consistent **−20% peak bias** at all three noise levels.

5. **The centered moving average shifts the measured peak of an asymmetric
   pulse.** The window is centered, so its kernel has zero phase in the
   frequency domain, but it is not shape-preserving: averaging a fast-rise,
   slow-decay pulse pulls the maximum later. At medium noise the mean shift is
   **+2.9 samples for window 21** and **+15.2 samples for window 61**. What the
   centered window avoids is the large, predictable lag of a causal filter: the
   exponential smoother at α = 0.05 delays the peak by **+24.4 samples**. The
   moving average also reduces the timing standard deviation from **7.4 to
   2.7 samples** at medium noise.

6. **A better peak estimator is not automatically better.** Parabolic
   interpolation barely changes the medium-noise results: the pulse is
   oversampled (10 µs sampling against an 80 µs rise), so the three-point
   parabola has little room to improve. It does reduce the timing standard
   deviation slightly in the lowest-jitter cases (for example, window 61 at low
   noise: 1.10 → 0.99 samples). At coarser sampling or with a sharper pulse,
   the gain would be larger.

7. **The strongest filter was the one I did not test.** Comparing only smoothers
   made "moving average is the right family" look like a result. It is a
   statement about the comparison set. Against the matched filter, the 21-sample
   average has a −1.67% amplitude bias and 2.69 samples of timing jitter where
   the optimal filter has +0.03% and 0.68. The moving average is the right choice
   only when the pulse shape is *unknown*; that is a different and more useful
   claim.

## Reproduce

```bash
git clone https://github.com/poppy53l/detector-pulse-filter-sim.git
cd detector-pulse-filter-sim

python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install -e ".[dev]"
pytest
python -m pulse_filter_sim --output-dir results
```

The full run uses 50 noise realisations per level and a window sweep up to 101
samples; it takes a few seconds on a laptop. Use `--repeats N`, `--sweep-max N`,
or `--seed N` to explore other settings.

## Project layout

```text
detector-pulse-filter-sim/
├── CHANGELOG.md
├── docs/
│   └── method.md          # derivations, Monte Carlo procedure, assumptions
├── results/
│   ├── filter_comparison.png
│   ├── matched_filter.csv     # per-run paired comparison
│   ├── matched_filter.md      # aggregate table
│   ├── matched_filter.png     # amplitude and jitter comparison
│   ├── metrics.csv            # per-run rows
│   ├── metrics_summary.csv    # mean ± standard deviation
│   ├── metrics.md
│   ├── noisy_signals.png
│   ├── pareto.png
│   ├── window_sweep.csv
│   └── window_sweep.png
├── src/pulse_filter_sim/
│   ├── filters.py      # moving average, exponential smoothing, matched filter
│   ├── metrics.py      # baseline RMS, peak and timing error
│   ├── noise.py        # Gaussian noise, SNR → sigma
│   ├── peaks.py        # argmax and parabolic peak estimators
│   ├── run.py          # simulation, plots, tables, CLI
│   └── signal.py       # bi-exponential pulse, time axis
├── tests/              # 33 unit tests
└── pyproject.toml
```

## Limitations and next steps

- **One pulse shape.** Real detector pulses may have different rise/decay
  constants, baseline drift, 1/f noise, pile-up, or saturation.
- **White noise only.** Correlated noise would change the optimal filter and
  the noise-scaling law.
- **50 realisations.** The means are stable, but the tails of the distributions
  are not characterized.
- **The “best” window is criterion-dependent.** A different weighting of
  amplitude and timing would select a different window.
- **The matched filter assumes the template is exact.** Template mismatch, shape
  jitter, and amplitude-dependent rise times are not studied. In a real detector
  the template must be estimated from calibration data, and that error would
  degrade the matched filter more than the moving average.
- **No trigger study.** The next question is how filter choice affects a
  threshold-based trigger, time walk, and false-alarm rate.

The signal model, filter response, estimator formulas, Monte Carlo procedure,
and selection rule are written up in [`docs/method.md`](docs/method.md).

## Synthetic data statement

This project is an independent simulation inspired by detector signals. All
waveforms, noise, plots, and tables are generated by the code in this repository
from fixed random seeds. No experimental or personal data is included.

## License

MIT — see [LICENSE](LICENSE).
