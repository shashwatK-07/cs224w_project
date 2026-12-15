# Seed-aggregated results

Seeds requested: [0, 1, 2]. Baseline: **ctxonly_w64_p0.2 (3-seed ensemble)**. Differences are in possession-weighted squared error, squared points per 100 possessions; negative = better than ctxonly_w64_p0.2 (3-seed ensemble); `*` marks a 95% interval that excludes zero.

## Validation wRMSE per seed

| run                                |   seed 0 |   seed 1 |   seed 2 |
|:-----------------------------------|---------:|---------:|---------:|
| allset_d1_w32_p0.2                 |  101.291 |  101.282 |  101.29  |
| ctxonly_w64_p0.2 (3-seed ensemble) |  101.007 |  101.007 |  101.007 |

## Per seed: paired difference vs ctxonly_w64_p0.2 (3-seed ensemble) (point estimates), mean +- s.d. over seeds, seeds significant

Each cell: the seeds' point estimates; their mean +- s.d.; how many seeds are significantly better than the baseline.

| run                |   seeds | test 1 (games)                                          | test 2 (season)                                        | test 3 (unseen)                                         | test 1+2, no garbage, n_s > 2                           |
|:-------------------|--------:|:--------------------------------------------------------|:-------------------------------------------------------|:--------------------------------------------------------|:--------------------------------------------------------|
| allset_d1_w32_p0.2 |       3 | +45.93 / +47.53 / +45.24; mean +46.23 +- 1.17; 0/3 sig. | +14.34 / +8.32 / +10.93; mean +11.20 +- 3.02; 0/3 sig. | +24.70 / +20.16 / +21.44; mean +22.10 +- 2.34; 0/3 sig. | +19.37 / +16.33 / +17.08; mean +17.59 +- 1.59; 0/3 sig. |

## Seed ensemble (predictions averaged over seeds): paired difference vs ctxonly_w64_p0.2 (3-seed ensemble), 95% game-bootstrap interval

| run                | test 1 (games)            | test 2 (season)        | test 3 (unseen)          | test 1+2, no garbage, n_s > 2   |
|:-------------------|:--------------------------|:-----------------------|:-------------------------|:--------------------------------|
| allset_d1_w32_p0.2 | +45.80 [+24.12, +65.58] * | +10.82 [-5.14, +26.15] | +21.68 [+7.53, +35.89] * | +17.22 [+5.80, +30.39] *        |

## Seed ensemble by stint length, test 1 + test 2 (same units)

| run                | n_s <= 2               | 2 < n_s <= 5           | n_s > 5                   |
|:-------------------|:-----------------------|:-----------------------|:--------------------------|
| allset_d1_w32_p0.2 | +1.51 [-35.25, +36.81] | +6.47 [-14.28, +27.80] | +42.80 [+25.84, +58.96] * |

## Lineups aggregated over their test 1+2 possessions (at least 200): 92 lineups

RMSE of the possession-weighted lineup margin; paired difference in weighted squared lineup error vs ctxonly_w64_p0.2 (3-seed ensemble) for the seed ensemble, 95% interval from resampling lineups.

| run                                | RMSE per seed            |   ensemble RMSE | ensemble vs baseline      |
|:-----------------------------------|:-------------------------|----------------:|:--------------------------|
| ctxonly_w64_p0.2 (3-seed ensemble) |                          |          13.356 |                           |
| allset_d1_w32_p0.2                 | 12.368 / 12.167 / 12.327 |          12.285 | -27.44 [-46.12, -11.78] * |

## Lineups aggregated over their test 2 (held-out season) possessions (at least 200): 84 lineups

RMSE of the possession-weighted lineup margin; paired difference in weighted squared lineup error vs ctxonly_w64_p0.2 (3-seed ensemble) for the seed ensemble, 95% interval from resampling lineups.

| run                                | RMSE per seed            |   ensemble RMSE | ensemble vs baseline      |
|:-----------------------------------|:-------------------------|----------------:|:--------------------------|
| ctxonly_w64_p0.2 (3-seed ensemble) |                          |          13.341 |                           |
| allset_d1_w32_p0.2                 | 12.359 / 12.158 / 12.313 |          12.274 | -27.33 [-46.89, -10.85] * |
