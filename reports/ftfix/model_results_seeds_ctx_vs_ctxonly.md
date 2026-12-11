# Seed-aggregated results

Seeds requested: [0, 1, 2]. Baseline: **ctxonly_w64_p0.2 (3-seed ensemble)**. Differences are in possession-weighted squared error, squared points per 100 possessions; negative = better than ctxonly_w64_p0.2 (3-seed ensemble); `*` marks a 95% interval that excludes zero.

## Validation wRMSE per seed

| run                                |   seed 0 |   seed 1 |   seed 2 |
|:-----------------------------------|---------:|---------:|---------:|
| deepsets_d0_w64_p0.2_ctx           |  101.007 |  101.022 |  101.015 |
| edhnn_d1_w64_p0.2_ctx              |  100.997 |  100.986 |  101.001 |
| allset_d1_w64_p0.2_ctx             |  100.991 |  100.984 |  100.987 |
| hgconv_d1_w64_p0.2_ctx             |  101.015 |  101.019 |  101.007 |
| ctxonly_w64_p0.2 (3-seed ensemble) |  101.006 |  101.006 |  101.006 |

## Per seed: paired difference vs ctxonly_w64_p0.2 (3-seed ensemble) (point estimates), mean +- s.d. over seeds, seeds significant

Each cell: the seeds' point estimates; their mean +- s.d.; how many seeds are significantly better than the baseline.

| run                      |   seeds | test 1 (games)                                      | test 2 (season)                                        | test 3 (unseen)                                       | test 1+2, no garbage, n_s > 2                       |
|:-------------------------|--------:|:----------------------------------------------------|:-------------------------------------------------------|:------------------------------------------------------|:----------------------------------------------------|
| deepsets_d0_w64_p0.2_ctx |       3 | -5.43 / -1.58 / +2.60; mean -1.47 +- 4.01; 0/3 sig. | +0.46 / -5.11 / +5.18; mean +0.18 +- 5.15; 0/3 sig.    | +1.68 / -2.79 / +5.49; mean +1.46 +- 4.15; 0/3 sig.   | +3.99 / -1.24 / +8.56; mean +3.77 +- 4.91; 0/3 sig. |
| edhnn_d1_w64_p0.2_ctx    |       3 | -7.34 / -5.01 / -3.96; mean -5.44 +- 1.73; 0/3 sig. | +0.63 / -5.35 / -1.75; mean -2.15 +- 3.01; 0/3 sig.    | -0.08 / -4.35 / -0.50; mean -1.64 +- 2.35; 0/3 sig.   | +1.09 / -0.75 / +1.63; mean +0.66 +- 1.25; 0/3 sig. |
| allset_d1_w64_p0.2_ctx   |       3 | -5.47 / -7.69 / -7.86; mean -7.00 +- 1.33; 0/3 sig. | -12.31 / -13.35 / -6.03; mean -10.57 +- 3.96; 2/3 sig. | -11.07 / -11.62 / -6.05; mean -9.58 +- 3.07; 2/3 sig. | -6.17 / -6.37 / -3.57; mean -5.37 +- 1.56; 0/3 sig. |
| hgconv_d1_w64_p0.2_ctx   |       3 | -0.21 / +6.36 / -1.86; mean +1.43 +- 4.35; 0/3 sig. | -3.66 / +1.86 / -4.44; mean -2.08 +- 3.43; 0/3 sig.    | -3.05 / +3.56 / -3.31; mean -0.93 +- 3.90; 0/3 sig.   | +2.42 / +8.72 / +1.24; mean +4.12 +- 4.02; 0/3 sig. |

## Seed ensemble (predictions averaged over seeds): paired difference vs ctxonly_w64_p0.2 (3-seed ensemble), 95% game-bootstrap interval

| run                      | test 1 (games)         | test 2 (season)          | test 3 (unseen)          | test 1+2, no garbage, n_s > 2   |
|:-------------------------|:-----------------------|:-------------------------|:-------------------------|:--------------------------------|
| deepsets_d0_w64_p0.2_ctx | -3.12 [-14.39, +8.12]  | -1.76 [-10.00, +7.30]    | -0.51 [-8.59, +8.22]     | +2.01 [-5.50, +10.03]           |
| edhnn_d1_w64_p0.2_ctx    | -8.03 [-19.57, +3.54]  | -5.26 [-13.17, +3.66]    | -4.82 [-12.72, +4.02]    | -2.23 [-9.52, +6.14]            |
| allset_d1_w64_p0.2_ctx   | -8.12 [-18.67, +1.54]  | -11.67 [-19.48, -3.03] * | -10.74 [-18.04, -2.80] * | -6.45 [-13.85, +0.42]           |
| hgconv_d1_w64_p0.2_ctx   | -0.75 [-13.54, +11.34] | -5.31 [-14.64, +5.44]    | -4.14 [-13.34, +6.48]    | +1.26 [-6.97, +10.93]           |

## Seed ensemble by stint length, test 1 + test 2 (same units)

| run                      | n_s <= 2                  | 2 < n_s <= 5           | n_s > 5                |
|:-------------------------|:--------------------------|:-----------------------|:-----------------------|
| deepsets_d0_w64_p0.2_ctx | -22.33 [-41.41, -2.51] *  | +1.37 [-10.13, +13.27] | +2.44 [-8.02, +12.56]  |
| edhnn_d1_w64_p0.2_ctx    | -26.64 [-44.05, -7.75] *  | -5.79 [-16.34, +5.77]  | +1.98 [-8.72, +12.45]  |
| allset_d1_w64_p0.2_ctx   | -31.02 [-48.65, -13.03] * | -8.84 [-19.21, +1.55]  | -4.32 [-14.44, +5.89]  |
| hgconv_d1_w64_p0.2_ctx   | -30.82 [-52.61, -9.09] *  | +1.81 [-10.42, +15.20] | +0.92 [-10.60, +13.07] |

## Lineups aggregated over their test 1+2 possessions (at least 200): 92 lineups

RMSE of the possession-weighted lineup margin; paired difference in weighted squared lineup error vs ctxonly_w64_p0.2 (3-seed ensemble) for the seed ensemble, 95% interval from resampling lineups.

| run                                | RMSE per seed            |   ensemble RMSE | ensemble vs baseline     |
|:-----------------------------------|:-------------------------|----------------:|:-------------------------|
| ctxonly_w64_p0.2 (3-seed ensemble) |                          |          13.357 |                          |
| deepsets_d0_w64_p0.2_ctx           | 13.019 / 12.956 / 13.019 |          12.987 | -9.75 [-17.96, -2.58] *  |
| edhnn_d1_w64_p0.2_ctx              | 13.443 / 13.340 / 13.337 |          13.345 | -0.31 [-10.36, +9.73]    |
| allset_d1_w64_p0.2_ctx             | 13.012 / 12.868 / 13.218 |          13.02  | -8.89 [-18.44, +1.23]    |
| hgconv_d1_w64_p0.2_ctx             | 12.839 / 13.056 / 13.018 |          12.925 | -11.36 [-22.93, -1.01] * |

## Lineups aggregated over their test 2 (held-out season) possessions (at least 200): 84 lineups

RMSE of the possession-weighted lineup margin; paired difference in weighted squared lineup error vs ctxonly_w64_p0.2 (3-seed ensemble) for the seed ensemble, 95% interval from resampling lineups.

| run                                | RMSE per seed            |   ensemble RMSE | ensemble vs baseline     |
|:-----------------------------------|:-------------------------|----------------:|:-------------------------|
| ctxonly_w64_p0.2 (3-seed ensemble) |                          |          13.342 |                          |
| deepsets_d0_w64_p0.2_ctx           | 12.997 / 12.933 / 13.002 |          12.967 | -9.87 [-18.17, -1.42] *  |
| edhnn_d1_w64_p0.2_ctx              | 13.434 / 13.368 / 13.360 |          13.359 | +0.44 [-10.53, +10.12]   |
| allset_d1_w64_p0.2_ctx             | 12.942 / 12.813 / 13.175 |          12.963 | -9.96 [-19.63, +0.22]    |
| hgconv_d1_w64_p0.2_ctx             | 12.823 / 13.034 / 12.995 |          12.903 | -11.54 [-23.64, -0.09] * |
