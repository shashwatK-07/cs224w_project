# Seed-aggregated results

Seeds requested: [0, 1, 2]. Baseline: RAPM (lambda 2000) fitted on the training stints. Differences are in possession-weighted squared error, squared points per 100 possessions; negative = better than RAPM; `*` marks a 95% interval that excludes zero.

## Validation wRMSE per seed

| run                  |   seed 0 |   seed 1 |   seed 2 |
|:---------------------|---------:|---------:|---------:|
| deepsets_d0_w64_p0.2 |  101.287 |  101.289 |  101.289 |
| edhnn_d1_w64_p0.2    |  101.29  |  101.294 |  101.287 |
| allset_d1_w64_p0.2   |  101.299 |  101.303 |  101.278 |
| hgconv_d1_w64_p0.2   |  101.29  |  101.294 |  101.28  |
| RAPM                 |  101.309 |  101.309 |  101.309 |

## Per seed: paired difference vs RAPM (point estimates), mean +- s.d. over seeds, seeds significant

Each cell: the seeds' point estimates; their mean +- s.d.; how many seeds are significantly better than RAPM.

| run                  |   seeds | test 1 (games)                                      | test 2 (season)                                     | test 3 (unseen)                                     | test 1+2, no garbage, n_s > 2                       |
|:---------------------|--------:|:----------------------------------------------------|:----------------------------------------------------|:----------------------------------------------------|:----------------------------------------------------|
| deepsets_d0_w64_p0.2 |       3 | -4.91 / -5.29 / -5.29; mean -5.16 +- 0.22; 2/3 sig. | -6.49 / -6.88 / -4.81; mean -6.06 +- 1.10; 3/3 sig. | -6.16 / -6.57 / -4.90; mean -5.88 +- 0.87; 3/3 sig. | -2.87 / -3.27 / -2.39; mean -2.84 +- 0.44; 0/3 sig. |
| edhnn_d1_w64_p0.2    |       3 | -4.06 / -4.54 / -5.81; mean -4.80 +- 0.90; 2/3 sig. | -6.12 / -5.81 / -4.21; mean -5.38 +- 1.03; 2/3 sig. | -5.87 / -5.57 / -4.24; mean -5.23 +- 0.87; 2/3 sig. | -3.31 / -3.60 / -1.17; mean -2.69 +- 1.33; 2/3 sig. |
| allset_d1_w64_p0.2   |       3 | -4.62 / -2.86 / -3.01; mean -3.50 +- 0.98; 2/3 sig. | -6.43 / -2.88 / -8.80; mean -6.04 +- 2.98; 3/3 sig. | -6.26 / -2.71 / -7.82; mean -5.59 +- 2.62; 3/3 sig. | -4.72 / -2.30 / -3.77; mean -3.60 +- 1.22; 2/3 sig. |
| hgconv_d1_w64_p0.2   |       3 | -5.31 / -6.25 / -4.21; mean -5.26 +- 1.02; 2/3 sig. | -5.14 / -5.23 / -5.01; mean -5.13 +- 0.11; 2/3 sig. | -5.17 / -5.08 / -5.05; mean -5.10 +- 0.06; 2/3 sig. | -1.94 / -2.76 / -1.64; mean -2.11 +- 0.58; 0/3 sig. |

## Seed ensemble (predictions averaged over seeds): paired difference vs RAPM, 95% game-bootstrap interval

| run                  | test 1 (games)          | test 2 (season)        | test 3 (unseen)        | test 1+2, no garbage, n_s > 2   |
|:---------------------|:------------------------|:-----------------------|:-----------------------|:--------------------------------|
| deepsets_d0_w64_p0.2 | -5.27 [-9.74, -0.45] *  | -6.19 [-9.42, -2.54] * | -6.01 [-9.52, -2.52] * | -2.96 [-6.25, +0.53]            |
| edhnn_d1_w64_p0.2    | -5.09 [-8.99, -0.78] *  | -5.71 [-8.63, -2.38] * | -5.56 [-8.70, -2.46] * | -3.01 [-5.89, -0.13] *          |
| allset_d1_w64_p0.2   | -4.42 [-7.76, -1.09] *  | -7.00 [-9.75, -4.39] * | -6.60 [-9.04, -4.01] * | -4.53 [-6.96, -1.93] *          |
| hgconv_d1_w64_p0.2   | -6.35 [-11.38, -0.96] * | -6.13 [-9.93, -1.77] * | -6.17 [-9.98, -2.05] * | -3.10 [-7.04, +0.71]            |

## Seed ensemble by stint length, test 1 + test 2 (same units)

| run                  | n_s <= 2                  | 2 < n_s <= 5            | n_s > 5              |
|:---------------------|:--------------------------|:------------------------|:---------------------|
| deepsets_d0_w64_p0.2 | -21.37 [-30.12, -13.13] * | -4.81 [-9.47, +0.41]    | -0.83 [-5.24, +3.61] |
| edhnn_d1_w64_p0.2    | -18.99 [-26.89, -11.53] * | -4.05 [-8.62, +0.55]    | -1.60 [-5.55, +2.38] |
| allset_d1_w64_p0.2   | -16.69 [-23.51, -10.18] * | -7.68 [-11.31, -3.99] * | -0.66 [-4.09, +2.75] |
| hgconv_d1_w64_p0.2   | -21.65 [-31.84, -12.41] * | -5.95 [-11.26, -0.04] * | -0.22 [-5.32, +4.92] |

## Lineups aggregated over their test 1+2 possessions (at least 200): 92 lineups

RMSE of the possession-weighted lineup margin; paired difference in weighted squared lineup error vs RAPM for the seed ensemble, 95% interval from resampling lineups.

| run                  | RMSE per seed            |   ensemble RMSE | ensemble vs RAPM        |
|:---------------------|:-------------------------|----------------:|:------------------------|
| RAPM                 |                          |          12.518 |                         |
| deepsets_d0_w64_p0.2 | 12.287 / 12.291 / 12.336 |          12.303 | -5.34 [-10.87, -0.04] * |
| edhnn_d1_w64_p0.2    | 12.323 / 12.311 / 12.268 |          12.297 | -5.49 [-10.93, -0.04] * |
| allset_d1_w64_p0.2   | 12.357 / 12.425 / 12.283 |          12.343 | -4.35 [-9.39, +1.04]    |
| hgconv_d1_w64_p0.2   | 12.294 / 12.282 / 12.204 |          12.253 | -6.57 [-12.89, -0.54] * |

## Lineups aggregated over their test 2 (held-out season) possessions (at least 200): 84 lineups

RMSE of the possession-weighted lineup margin; paired difference in weighted squared lineup error vs RAPM for the seed ensemble, 95% interval from resampling lineups.

| run                  | RMSE per seed            |   ensemble RMSE | ensemble vs RAPM        |
|:---------------------|:-------------------------|----------------:|:------------------------|
| RAPM                 |                          |          12.516 |                         |
| deepsets_d0_w64_p0.2 | 12.268 / 12.274 / 12.319 |          12.285 | -5.71 [-11.05, -0.35] * |
| edhnn_d1_w64_p0.2    | 12.313 / 12.305 / 12.258 |          12.288 | -5.65 [-10.95, +0.20]   |
| allset_d1_w64_p0.2   | 12.347 / 12.427 / 12.268 |          12.335 | -4.49 [-9.63, +1.20]    |
| hgconv_d1_w64_p0.2   | 12.278 / 12.266 / 12.189 |          12.237 | -6.90 [-13.06, -0.67] * |
