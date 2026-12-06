# Method note

This note records the definitions and approximations behind the simulation.
All signals are synthetic.

## Signal model

The clean pulse is a normalized bi-exponential:

```text
v(t) = A_norm * (exp(-(t - t0) / tau_decay) - exp(-(t - t0) / tau_rise)),  t >= t0
v(t) = 0,                                                                  t < t0
```

with `t0 = 2 ms`, `tau_rise = 80 us`, `tau_decay = 600 us`, and `A_norm`
chosen so the maximum equals the requested amplitude. The record is 10 ms at
100 kHz, i.e. 1000 samples with a 10 us sample interval.

## Noise and SNR

The noise is zero-mean Gaussian with standard deviation `sigma`. The
signal-to-noise ratio is defined as the peak amplitude divided by `sigma`:

```text
SNR = peak / sigma
```

This is a peak-amplitude definition, not a power definition. It is stated
explicitly so the numbers in the tables have a precise meaning.

## Moving average

For a window of `W` samples, the centered moving average is

```text
y[n] = (1 / W) * sum_{k=-m}^{m} x[n + k],    m = (W - 1) / 2
```

The signal is edge-padded before the valid convolution, so the output length
equals the input length and a constant signal is preserved at the boundaries.

For white noise with variance `sigma^2`, averaging `W` independent samples
gives variance `sigma^2 / W`, so the baseline RMS should fall as
`sigma / sqrt(W)`. The finite pulse bandwidth means the filter also attenuates
the pulse itself. The discrete transfer function is

```text
H(omega) = sin(omega * W / 2) / (W * sin(omega / 2)),    omega = 2 * pi * f * dt
```

which is close to 1 at low frequency and rolls off at high frequency. The
symmetric kernel has zero phase, but smoothing is not shape-preserving: a
wider window reduces noise, biases a sharp peak low, and can shift the maximum
of an asymmetric pulse later.

## Exponential smoothing

The causal single-pole smoother is

```text
y[n] = alpha * x[n] + (1 - alpha) * y[n - 1],    y[0] = x[0]
```

For white noise, the output variance is `alpha / (2 - alpha) * sigma^2`, so the
equivalent averaging window is `(2 - alpha) / alpha` samples. Its group delay
is approximately `(1 - alpha) / alpha` samples. This is why `alpha = 0.05`
suppresses noise well but shifts the peak late.

## Matched filter

The matched filter correlates the signal with a template `h` taken from the
clean pulse, from its onset to the end of the record, and normalizes by the
template energy:

```text
y[n] = sum_k x[n + k] * h[k] / sum_k h[k]^2
```

With `x = A * h` this returns `A` at the onset, so no separate amplitude
calibration is needed. The output is the least-squares coefficient of the
template at each possible start position, not a smoothed waveform.

Two properties change how it must be compared with the local smoothers:

- The maximum of `y` marks the pulse **onset**, not the pulse maximum, because
  `h` spans the whole pulse. Timing is therefore measured against the filter's
  own response to the clean pulse.
- There is no pre-pulse region where the output is pure noise: every output
  sample is a weighted sum over the template support, which includes the pulse.
  Baseline RMS is not defined for this estimator, so it is compared on amplitude
  bias and timing jitter instead.

The filter uses the exact pulse as its template, so its error bars are a lower
bound for a real detector that must estimate the template from calibration data.

## Peak estimators

Two estimators are compared:

- `argmax`: the largest sample. Simple and unbiased in position only in the
  absence of noise, but limited to the sample grid.
- `parabolic`: fit a parabola through the largest sample and its two
  neighbours. With `left`, `peak`, and `right` denoting those three values, the
  vertex offset is

```text
offset = 0.5 * (left - right) / (left - 2 * peak + right)
```

  and the vertex value is `peak + 0.25 * (right - left) * offset`. The offset
  is clipped to `[-0.5, 0.5]`. Flat tops and edge maxima keep the sample
  position.

The parabolic estimator only uses three samples. It is not a matched filter
and it does not use the known pulse shape; the matched filter is a separate
estimator, described above.

## Monte Carlo procedure

For each noise level, `repeats` independent noise realisations are drawn. The
random generator for a level is seeded from `[seed, level_index]`, so the run
is reproducible. Within one realisation, every filter and every estimator sees
the same noisy signal, which makes the comparisons paired.

For each filter/estimator combination the code reports the mean and the sample
standard deviation (`ddof=1`) of baseline RMS, peak value, peak bias, and timing
error. `results/metrics.csv` contains the per-run rows;
`results/metrics_summary.csv` and `results/metrics.md` contain the aggregates.

## Window selection rule

The sweep selects the lowest-noise window that satisfies both

```text
|mean peak bias| <= 1 %
|mean timing error| <= 5 samples
```

at each noise level. If no window satisfies both constraints, the limits are
relaxed to 2 % / 10 samples, then 5 % / 20 samples. This is an explicit
engineering criterion, not a universal optimum: a different application may
weight amplitude and timing differently.

## Assumptions and limits

- One pulse shape, one sampling rate, and additive white Gaussian noise.
- No baseline drift, 1/f noise, pile-up, saturation, or ADC quantization.
- The Monte Carlo error bars describe the spread across the simulated seeds,
  not a systematic uncertainty of a real detector.
- The matched filter uses the exact pulse as its template; template mismatch is
  not modelled, so its advantage is an upper bound.
- The sweep is limited to odd windows up to 101 samples (1.01 ms).
