# Can a simple filter recover a detector pulse from noise?

A small, reproducible simulation that studies how well simple digital filters
recover a detector-like pulse from additive noise.

**All data in this repository is synthetic.** The pulse is a mathematical
model inspired by detector front-end signals; it is not measured data and it
does not represent any specific experiment.

![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![CI](https://github.com/poppy53l/detector-pulse-filter-sim/actions/workflows/ci.yml/badge.svg)
![License](https://img.shields.io/badge/license-MIT-green)

## The question

> If a detector produces a short pulse buried in noise, how much can a simple
> filter improve the measurement — and what does that improvement cost in
> peak height and timing accuracy?

## Short answer

A centered moving average with a **21-sample window (210 µs at 100 kHz)** was
the best compromise in this simulation. At medium noise it reduced the
pre-pulse RMS noise by **4.5×** while keeping the peak error at **−0.7%** and
the timing error at **+5 samples (50 µs)**.

Larger windows suppress more noise but **bias the peak low**: the 61-sample
window cut noise by 10.5× but under-read the peak by **19%**. At low noise, a
smaller window (5 samples) preserves the peak better. The result is a clear
trade-off, not a single universal answer.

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

Zero-mean Gaussian noise with standard deviation `σ`. The signal-to-noise
ratio is defined explicitly as **peak amplitude over noise sigma**:

```text
SNR = peak / σ
```

Three levels are used:

| Level | SNR | σ |
|---|---|---|
| Low noise | 10 | 0.100 |
| Medium noise | 5 | 0.200 |
| High noise | 2.5 | 0.400 |

The random seed is fixed (`--seed 7`), so every figure and number is
reproducible.

### Filters compared

| Filter | Settings | Property |
|---|---|---|
| None | — | raw noisy signal baseline |
| Moving average | window = 5, 21, 61 | centered, zero phase |
| Exponential smoothing | α = 0.2, 0.05 | causal, introduces delay |

The moving average is centered and edge-padded so it does not introduce a
systematic time shift. The exponential smoother is causal, which makes its
latency visible in the results.

### Metrics

Measured on the filtered signal and compared with the clean pulse:

- **Baseline RMS** — RMS of the pre-pulse region (`t < 1.5 ms`), i.e. how much
  noise remains where the signal should be zero.
- **Peak error (%)** — `(measured peak − true peak) / true peak × 100`.
- **Timing error** — difference between the filtered and clean peak positions,
  reported in samples and microseconds (1 sample = 10 µs).

## Results

![Filter comparison](results/filter_comparison.png)

*Medium-noise case (SNR = 5). The raw signal is in pale blue, the clean pulse
in black, and three moving-average windows in colour.*

![Noisy signals](results/noisy_signals.png)

*The clean pulse and the three noise realisations used in the study.*

### Medium noise (SNR = 5)

| Filter | Baseline RMS | Peak error | Timing error |
|---|---:|---:|---:|
| None | 0.2096 | +33.44% | −4 samples (−40 µs) |
| Moving average, window 5 | 0.1062 | +11.73% | +13 samples (+130 µs) |
| **Moving average, window 21** | **0.0467** | **−0.72%** | **+5 samples (+50 µs)** |
| Moving average, window 61 | 0.0199 | −19.29% | +17 samples (+170 µs) |
| Exponential smoothing, α = 0.2 | 0.0794 | +6.27% | +15 samples (+150 µs) |
| Exponential smoothing, α = 0.05 | 0.0357 | −19.38% | +28 samples (+280 µs) |

The full table for all three noise levels is in
[`results/metrics.md`](results/metrics.md) (and `results/metrics.csv`).

## What I found

1. **Noise falls roughly as `σ/√W`.** For the medium case, theory predicts
   `0.2/√21 ≈ 0.044` for a 21-sample average; the measured baseline RMS was
   `0.047`. That agreement is a useful sanity check that the filter is
   implemented correctly.

2. **Smoothing costs peak height.** The pulse has finite bandwidth, so a
   moving average also smooths the pulse itself. At low noise the peak error
   went from −2.6% (window 5) to −22.8% (window 61). By window 61 the filter
   width is comparable to the decay time, and the peak is clearly flattened.

3. **Timing error is not a systematic delay for the centered filter.** The
   moving average has zero phase, so its timing error comes from residual
   noise moving the maximum. That is why the sign of the timing error changes
   between noise levels.

4. **The causal exponential smoother shows the latency trade-off directly.**
   At α = 0.05 it matched the noise performance of a much wider moving
   average, but delayed the peak by 26–35 samples and biased it low by
   18–25%.

5. **There is no single best window.** At low noise, window 5 preserves the
   peak better; at medium and high noise, window 21 is the better compromise;
   window 61 is too aggressive for this pulse shape. The right choice depends
   on the expected SNR and on whether amplitude or timing accuracy matters
   more.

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

The last command regenerates both plots, `results/metrics.csv`, and
`results/metrics.md`. Use `--seed N` to explore a different noise realisation.

## Project layout

```text
detector-pulse-filter-sim/
├── results/
│   ├── filter_comparison.png
│   ├── metrics.csv
│   ├── metrics.md
│   └── noisy_signals.png
├── src/pulse_filter_sim/
│   ├── filters.py      # moving average, exponential smoothing
│   ├── metrics.py      # baseline RMS, peak and timing error
│   ├── noise.py        # Gaussian noise, SNR → sigma
│   ├── run.py          # simulation, plots, tables, CLI
│   └── signal.py       # bi-exponential pulse, time axis
├── tests/              # 17 unit tests
└── pyproject.toml
```

## Limitations and next steps

- **One realisation per noise level.** A proper study would repeat many seeds
  and report means and error bars instead of single values.
- **One pulse shape.** Real detector pulses may have different rise/decay
  constants, baseline drift, or pile-up.
- **Peak measured by `argmax`.** A parabolic fit around the maximum, or a
  matched filter using the known pulse shape, would reduce both amplitude
  bias and timing jitter.
- **Fixed window list.** A sweep of window sizes would locate the optimum more
  precisely.
- **No triggering study.** The next question is how filter choice affects a
  threshold-based trigger and false-alarm rate.

## Synthetic data statement

This project is an independent simulation inspired by detector signals. All
waveforms, noise, plots, and tables are generated by the code in this
repository from a fixed random seed. No experimental or personal data is
included.

## License

MIT — see [LICENSE](LICENSE).
