# Seed-aggregated results

Seeds requested: [0, 1, 2]. Baseline: **RAPM (lambda 2000) fitted on the training stints**. Differences are in possession-weighted squared error, squared points per 100 possessions; negative = better than RAPM; `*` marks a 95% interval that excludes zero.

## Validation wRMSE per seed

| run                |   seed 0 |   seed 1 |   seed 2 |
|:-------------------|---------:|---------:|---------:|
| allset_d1_w32_p0.2 |  101.291 |  101.282 |  101.29  |
| ctxonly_w64_p0.2   |  101.007 |  101.006 |  101.007 |
| RAPM               |  101.309 |  101.309 |  101.309 |

## Per seed: paired difference vs RAPM (point estimates), mean +- s.d. over seeds, seeds significant

Each cell: the seeds' point estimates; their mean +- s.d.; how many seeds are significantly better than the baseline.

| run                |   seeds | test 1 (games)                                          | test 2 (season)                                         | test 3 (unseen)                                         | test 1+2, no garbage, n_s > 2                           |
|:-------------------|--------:|:--------------------------------------------------------|:--------------------------------------------------------|:--------------------------------------------------------|:--------------------------------------------------------|
| allset_d1_w32_p0.2 |       3 | -4.20 / -2.59 / -4.88; mean -3.89 +- 1.17; 1/3 sig.     | -6.05 / -12.06 / -9.46; mean -9.19 +- 3.02; 3/3 sig.    | -5.66 / -10.20 / -8.92; mean -8.26 +- 2.34; 3/3 sig.    | -3.13 / -6.17 / -5.42; mean -4.91 +- 1.59; 3/3 sig.     |
| ctxonly_w64_p0.2   |       3 | -50.25 / -49.80 / -50.18; mean -50.08 +- 0.24; 3/3 sig. | -20.28 / -20.74 / -20.00; mean -20.34 +- 0.37; 3/3 sig. | -30.12 / -30.70 / -30.11; mean -30.31 +- 0.33; 3/3 sig. | -22.50 / -22.69 / -22.17; mean -22.46 +- 0.26; 3/3 sig. |

## Seed ensemble (predictions averaged over seeds): paired difference vs RAPM, 95% game-bootstrap interval

| run                | test 1 (games)            | test 2 (season)          | test 3 (unseen)           | test 1+2, no garbage, n_s > 2   |
|:-------------------|:--------------------------|:-------------------------|:--------------------------|:--------------------------------|
| allset_d1_w32_p0.2 | -4.32 [-9.21, +0.40]      | -9.57 [-13.11, -6.05] *  | -8.68 [-12.07, -5.08] *   | -5.28 [-8.57, -1.81] *          |
| ctxonly_w64_p0.2   | -50.13 [-69.01, -30.91] * | -20.39 [-34.45, -6.09] * | -30.36 [-43.58, -17.21] * | -22.50 [-34.15, -10.65] *       |

## Seed ensemble by stint length, test 1 + test 2 (same units)

| run                | n_s <= 2                  | 2 < n_s <= 5            | n_s > 5                   |
|:-------------------|:--------------------------|:------------------------|:--------------------------|
| allset_d1_w32_p0.2 | -22.96 [-31.60, -14.99] * | -7.65 [-12.17, -2.50] * | -2.53 [-6.82, +1.76]      |
| ctxonly_w64_p0.2   | -24.47 [-58.18, +8.48]    | -14.12 [-33.63, +5.29]  | -45.32 [-60.59, -29.84] * |

## Lineups aggregated over their test 1+2 possessions (at least 200): 92 lineups

RMSE of the possession-weighted lineup margin; paired difference in weighted squared lineup error vs RAPM for the seed ensemble, 95% interval from resampling lineups.

| run                | RMSE per seed            |   ensemble RMSE | ensemble vs baseline      |
|:-------------------|:-------------------------|----------------:|:--------------------------|
| RAPM               |                          |          12.518 |                           |
| allset_d1_w32_p0.2 | 12.368 / 12.167 / 12.327 |          12.285 | -5.77 [-11.83, +0.05]     |
| ctxonly_w64_p0.2   | 13.341 / 13.361 / 13.365 |          13.356 | +21.67 [+10.58, +34.84] * |

## Lineups aggregated over their test 2 (held-out season) possessions (at least 200): 84 lineups

RMSE of the possession-weighted lineup margin; paired difference in weighted squared lineup error vs RAPM for the seed ensemble, 95% interval from resampling lineups.

| run                | RMSE per seed            |   ensemble RMSE | ensemble vs baseline     |
|:-------------------|:-------------------------|----------------:|:-------------------------|
| RAPM               |                          |          12.516 |                          |
| allset_d1_w32_p0.2 | 12.359 / 12.158 / 12.313 |          12.274 | -5.98 [-12.64, -0.04] *  |
| ctxonly_w64_p0.2   | 13.327 / 13.347 / 13.350 |          13.341 | +21.35 [+9.00, +35.71] * |
