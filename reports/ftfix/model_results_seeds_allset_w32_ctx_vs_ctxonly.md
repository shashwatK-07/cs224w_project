# Seed-aggregated results

Seeds requested: [0, 1, 2]. Baseline: **ctxonly_w64_p0.2 (3-seed ensemble)**. Differences are in possession-weighted squared error, squared points per 100 possessions; negative = better than ctxonly_w64_p0.2 (3-seed ensemble); `*` marks a 95% interval that excludes zero.

## Validation wRMSE per seed

| run                                |   seed 0 |   seed 1 |   seed 2 |
|:-----------------------------------|---------:|---------:|---------:|
| allset_d1_w32_p0.2_ctx             |  100.997 |  100.98  |  100.991 |
| ctxonly_w64_p0.2 (3-seed ensemble) |  101.007 |  101.007 |  101.007 |

## Per seed: paired difference vs ctxonly_w64_p0.2 (3-seed ensemble) (point estimates), mean +- s.d. over seeds, seeds significant

Each cell: the seeds' point estimates; their mean +- s.d.; how many seeds are significantly better than the baseline.

| run                    |   seeds | test 1 (games)                                      | test 2 (season)                                         | test 3 (unseen)                                         | test 1+2, no garbage, n_s > 2                         |
|:-----------------------|--------:|:----------------------------------------------------|:--------------------------------------------------------|:--------------------------------------------------------|:------------------------------------------------------|
| allset_d1_w32_p0.2_ctx |       3 | -6.18 / -9.55 / -7.62; mean -7.78 +- 1.69; 0/3 sig. | -16.04 / -20.56 / -13.67; mean -16.75 +- 3.50; 3/3 sig. | -14.91 / -19.01 / -12.30; mean -15.41 +- 3.38; 3/3 sig. | -8.73 / -15.06 / -6.98; mean -10.26 +- 4.25; 2/3 sig. |

## Seed ensemble (predictions averaged over seeds): paired difference vs ctxonly_w64_p0.2 (3-seed ensemble), 95% game-bootstrap interval

| run                    | test 1 (games)        | test 2 (season)          | test 3 (unseen)          | test 1+2, no garbage, n_s > 2   |
|:-----------------------|:----------------------|:-------------------------|:-------------------------|:--------------------------------|
| allset_d1_w32_p0.2_ctx | -9.40 [-19.54, +0.78] | -18.49 [-26.16, -9.82] * | -17.20 [-24.21, -9.26] * | -11.94 [-18.64, -5.06] *        |

## Seed ensemble by stint length, test 1 + test 2 (same units)

| run                    | n_s <= 2                  | 2 < n_s <= 5             | n_s > 5                 |
|:-----------------------|:--------------------------|:-------------------------|:------------------------|
| allset_d1_w32_p0.2_ctx | -36.56 [-54.38, -17.92] * | -13.95 [-24.26, -3.52] * | -9.58 [-19.31, -0.36] * |

## Lineups aggregated over their test 1+2 possessions (at least 200): 92 lineups

RMSE of the possession-weighted lineup margin; paired difference in weighted squared lineup error vs ctxonly_w64_p0.2 (3-seed ensemble) for the seed ensemble, 95% interval from resampling lineups.

| run                                | RMSE per seed            |   ensemble RMSE | ensemble vs baseline     |
|:-----------------------------------|:-------------------------|----------------:|:-------------------------|
| ctxonly_w64_p0.2 (3-seed ensemble) |                          |          13.356 |                          |
| allset_d1_w32_p0.2_ctx             | 12.977 / 12.939 / 12.980 |          12.95  | -10.66 [-22.59, -0.46] * |

## Lineups aggregated over their test 2 (held-out season) possessions (at least 200): 84 lineups

RMSE of the possession-weighted lineup margin; paired difference in weighted squared lineup error vs ctxonly_w64_p0.2 (3-seed ensemble) for the seed ensemble, 95% interval from resampling lineups.

| run                                | RMSE per seed            |   ensemble RMSE | ensemble vs baseline     |
|:-----------------------------------|:-------------------------|----------------:|:-------------------------|
| ctxonly_w64_p0.2 (3-seed ensemble) |                          |          13.341 |                          |
| allset_d1_w32_p0.2_ctx             | 12.939 / 12.912 / 12.945 |          12.917 | -11.14 [-23.91, -0.39] * |
