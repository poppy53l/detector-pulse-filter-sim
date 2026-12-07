# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased

### Changed

- Package metadata now declares the supported Python versions, the scientific
  topic, and the repository and issue-tracker links.

## [0.3.0] - 2026-12-06

### Added

- A matched-filter baseline, using the clean pulse as the template, compared
  against the 21-sample moving average at all three noise levels. It removes the
  peak bias and cuts timing jitter by roughly four times, at the cost of needing
  an accurate template.
- `results/matched_filter.csv`, `results/matched_filter.md`, and
  `results/matched_filter.png`, plus a paired per-run comparison so the
  difference is not inferred from separate aggregates.

### Changed

- The claim is scoped to the comparison set: a moving average is the best of the
  local smoothers tested, not the best available filter. Where the pulse shape
  is known, the matched filter is the better estimator.

## [0.2.2] - 2026-12-05

### Fixed

- Corrected the wording that conflated the mean peak shift with its standard
  deviation. The centered moving average moves the measured peak later on
  average; the spread is a separate quantity.

## [0.2.1] - 2026-12-05

### Fixed

- Clarified that a centered moving average has zero phase but is not
  shape-preserving: it can still shift the measured peak of an asymmetric pulse.

## [0.2.0] - 2026-12-05

### Added

- Monte Carlo statistics over independent noise realisations, with mean and
  sample standard deviation for every metric.
- A moving-average window sweep from 3 to 101 samples, and a Pareto view of
  noise against peak bias.
- A parabolic peak estimator for sub-sample timing.
- A stated selection rule for the best window: minimize baseline RMS subject to
  a peak-bias and timing limit.

### Changed

- All results and the method note were regenerated with error bars instead of
  single-run values.

## [0.1.0] - 2026-12-05

### Added

- Synthetic bi-exponential pulse and Gaussian noise models with a fixed seed.
- Centered moving-average and causal exponential-smoothing filters.
- Baseline RMS, peak-height bias, and timing-error metrics.
- A reproducible simulation runner with plots, CSV tables, and a CLI.
