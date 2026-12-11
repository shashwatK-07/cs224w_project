# Seed-aggregated results

Seeds requested: [0, 1, 2]. Baseline: **RAPM (lambda 2000) fitted on the training stints**. Differences are in possession-weighted squared error, squared points per 100 possessions; negative = better than RAPM; `*` marks a 95% interval that excludes zero.

## Validation wRMSE per seed

| run              |   seed 0 |   seed 1 |   seed 2 |
|:-----------------|---------:|---------:|---------:|
| ctxonly_w64_p0.2 |  101.007 |  101.006 |  101.006 |
| RAPM             |  101.309 |  101.309 |  101.309 |

## Per seed: paired difference vs RAPM (point estimates), mean +- s.d. over seeds, seeds significant

Each cell: the seeds' point estimates; their mean +- s.d.; how many seeds are significantly better than the baseline.

| run              |   seeds | test 1 (games)                                          | test 2 (season)                                         | test 3 (unseen)                                         | test 1+2, no garbage, n_s > 2                           |
|:-----------------|--------:|:--------------------------------------------------------|:--------------------------------------------------------|:--------------------------------------------------------|:--------------------------------------------------------|
| ctxonly_w64_p0.2 |       3 | -50.01 / -49.94 / -50.28; mean -50.08 +- 0.18; 3/3 sig. | -20.72 / -20.84 / -20.13; mean -20.57 +- 0.38; 3/3 sig. | -30.52 / -30.82 / -30.19; mean -30.51 +- 0.32; 3/3 sig. | -22.67 / -22.79 / -22.29; mean -22.58 +- 0.26; 3/3 sig. |

## Seed ensemble (predictions averaged over seeds): paired difference vs RAPM, 95% game-bootstrap interval

| run              | test 1 (games)            | test 2 (season)          | test 3 (unseen)           | test 1+2, no garbage, n_s > 2   |
|:-----------------|:--------------------------|:-------------------------|:--------------------------|:--------------------------------|
| ctxonly_w64_p0.2 | -50.12 [-68.90, -31.03] * | -20.60 [-34.68, -6.33] * | -30.55 [-43.74, -17.52] * | -22.62 [-34.24, -10.82] *       |

## Seed ensemble by stint length, test 1 + test 2 (same units)

| run              | n_s <= 2               | 2 < n_s <= 5           | n_s > 5                   |
|:-----------------|:-----------------------|:-----------------------|:--------------------------|
| ctxonly_w64_p0.2 | -24.73 [-58.60, +8.18] | -14.30 [-33.70, +5.02] | -45.40 [-60.71, -29.91] * |

## Lineups aggregated over their test 1+2 possessions (at least 200): 92 lineups

RMSE of the possession-weighted lineup margin; paired difference in weighted squared lineup error vs RAPM for the seed ensemble, 95% interval from resampling lineups.

| run              | RMSE per seed            |   ensemble RMSE | ensemble vs baseline      |
|:-----------------|:-------------------------|----------------:|:--------------------------|
| RAPM             |                          |          12.518 |                           |
| ctxonly_w64_p0.2 | 13.343 / 13.360 / 13.367 |          13.357 | +21.70 [+10.64, +34.91] * |

## Lineups aggregated over their test 2 (held-out season) possessions (at least 200): 84 lineups

RMSE of the possession-weighted lineup margin; paired difference in weighted squared lineup error vs RAPM for the seed ensemble, 95% interval from resampling lineups.

| run              | RMSE per seed            |   ensemble RMSE | ensemble vs baseline     |
|:-----------------|:-------------------------|----------------:|:-------------------------|
| RAPM             |                          |          12.516 |                          |
| ctxonly_w64_p0.2 | 13.330 / 13.346 / 13.351 |          13.342 | +21.38 [+8.99, +35.66] * |
