# Seed-aggregated results

Seeds requested: [0, 1, 2]. Baseline: **RAPM (lambda 2000) fitted on the training stints**. Differences are in possession-weighted squared error, squared points per 100 possessions; negative = better than RAPM; `*` marks a 95% interval that excludes zero.

## Validation wRMSE per seed

| run                  |   seed 0 |   seed 1 |   seed 2 |
|:---------------------|---------:|---------:|---------:|
| deepsets_d0_w64_p0.2 |  101.341 |  101.344 |  101.345 |
| edhnn_d2_w64_p0.2    |  101.338 |  101.357 |  101.339 |
| allset_d1_w32_p0.2   |  101.342 |  101.347 |  101.351 |
| hgconv_d3_w64_p0.2   |  101.343 |  101.349 |  101.342 |
| RAPM                 |  101.363 |  101.363 |  101.363 |

## Per seed: paired difference vs RAPM (point estimates), mean +- s.d. over seeds, seeds significant

Each cell: the seeds' point estimates; their mean +- s.d.; how many seeds are significantly better than the baseline.

| run                  |   seeds | test 1 (games)                                      | test 2 (season)                                      | test 3 (unseen)                                      | test 1+2, no garbage, n_s > 2                       |
|:---------------------|--------:|:----------------------------------------------------|:-----------------------------------------------------|:-----------------------------------------------------|:----------------------------------------------------|
| deepsets_d0_w64_p0.2 |       3 | -3.88 / -5.24 / -4.07; mean -4.40 +- 0.74; 1/3 sig. | -5.01 / -6.31 / -5.16; mean -5.49 +- 0.71; 3/3 sig.  | -4.58 / -6.03 / -5.11; mean -5.24 +- 0.74; 3/3 sig.  | -1.44 / -3.17 / -2.34; mean -2.32 +- 0.87; 1/3 sig. |
| edhnn_d2_w64_p0.2    |       3 | -0.92 / -2.60 / -4.81; mean -2.78 +- 1.95; 1/3 sig. | -4.21 / -2.87 / -6.09; mean -4.39 +- 1.62; 2/3 sig.  | -3.84 / -2.66 / -6.19; mean -4.23 +- 1.80; 2/3 sig.  | +1.62 / -1.79 / -2.89; mean -1.02 +- 2.35; 1/3 sig. |
| allset_d1_w32_p0.2   |       3 | -4.60 / -3.92 / -5.05; mean -4.52 +- 0.57; 2/3 sig. | -11.23 / -6.36 / -5.91; mean -7.84 +- 2.95; 3/3 sig. | -10.16 / -6.23 / -5.86; mean -7.42 +- 2.38; 3/3 sig. | -5.88 / -3.59 / -4.54; mean -4.67 +- 1.15; 3/3 sig. |
| hgconv_d3_w64_p0.2   |       3 | +3.62 / -4.71 / -5.58; mean -2.22 +- 5.08; 1/3 sig. | -1.70 / -5.47 / -2.69; mean -3.28 +- 1.95; 1/3 sig.  | -1.07 / -5.36 / -3.05; mean -3.16 +- 2.15; 1/3 sig.  | +6.48 / -2.41 / +0.33; mean +1.47 +- 4.55; 0/3 sig. |

## Seed ensemble (predictions averaged over seeds): paired difference vs RAPM, 95% game-bootstrap interval

| run                  | test 1 (games)         | test 2 (season)         | test 3 (unseen)         | test 1+2, no garbage, n_s > 2   |
|:---------------------|:-----------------------|:------------------------|:------------------------|:--------------------------------|
| deepsets_d0_w64_p0.2 | -4.55 [-8.88, -0.08] * | -5.67 [-8.66, -2.22] *  | -5.42 [-8.63, -2.08] *  | -2.48 [-5.64, +0.79]            |
| edhnn_d2_w64_p0.2    | -4.71 [-9.14, -0.23] * | -6.29 [-9.39, -2.63] *  | -6.25 [-9.51, -3.02] *  | -2.85 [-5.71, +0.29]            |
| allset_d1_w32_p0.2   | -5.05 [-8.38, -1.52] * | -8.39 [-11.15, -5.55] * | -8.00 [-10.63, -5.29] * | -5.20 [-7.68, -2.69] *          |
| hgconv_d3_w64_p0.2   | -4.05 [-9.48, +1.82]   | -5.42 [-9.57, -0.98] *  | -5.38 [-9.32, -1.19] *  | -0.48 [-4.58, +3.51]            |

## Seed ensemble by stint length, test 1 + test 2 (same units)

| run                  | n_s <= 2                  | 2 < n_s <= 5            | n_s > 5              |
|:---------------------|:--------------------------|:------------------------|:---------------------|
| deepsets_d0_w64_p0.2 | -20.19 [-28.43, -12.33] * | -3.90 [-8.32, +1.07]    | -0.85 [-5.30, +3.54] |
| edhnn_d2_w64_p0.2    | -21.07 [-29.08, -13.12] * | -4.50 [-8.64, +0.38]    | -1.07 [-5.41, +3.16] |
| allset_d1_w32_p0.2   | -19.55 [-26.08, -13.37] * | -6.92 [-10.62, -2.88] * | -3.11 [-6.80, +0.36] |
| hgconv_d3_w64_p0.2   | -26.93 [-37.69, -16.64] * | -2.30 [-7.96, +3.98]    | +1.03 [-4.58, +6.63] |

## Lineups aggregated over their test 1+2 possessions (at least 200): 92 lineups

RMSE of the possession-weighted lineup margin; paired difference in weighted squared lineup error vs RAPM for the seed ensemble, 95% interval from resampling lineups.

| run                  | RMSE per seed            |   ensemble RMSE | ensemble vs baseline    |
|:---------------------|:-------------------------|----------------:|:------------------------|
| RAPM                 |                          |          12.449 |                         |
| deepsets_d0_w64_p0.2 | 12.265 / 12.243 / 12.261 |          12.255 | -4.81 [-9.93, +0.16]    |
| edhnn_d2_w64_p0.2    | 12.219 / 12.303 / 12.181 |          12.217 | -5.74 [-11.49, -0.02] * |
| allset_d1_w32_p0.2   | 12.175 / 12.336 / 12.334 |          12.277 | -4.26 [-8.61, +0.07]    |
| hgconv_d3_w64_p0.2   | 12.470 / 12.205 / 12.321 |          12.305 | -3.57 [-10.92, +3.48]   |

## Lineups aggregated over their test 2 (held-out season) possessions (at least 200): 84 lineups

RMSE of the possession-weighted lineup margin; paired difference in weighted squared lineup error vs RAPM for the seed ensemble, 95% interval from resampling lineups.

| run                  | RMSE per seed            |   ensemble RMSE | ensemble vs baseline    |
|:---------------------|:-------------------------|----------------:|:------------------------|
| RAPM                 |                          |          12.445 |                         |
| deepsets_d0_w64_p0.2 | 12.248 / 12.226 / 12.245 |          12.238 | -5.10 [-9.98, -0.02] *  |
| edhnn_d2_w64_p0.2    | 12.219 / 12.302 / 12.157 |          12.208 | -5.83 [-11.63, -0.21] * |
| allset_d1_w32_p0.2   | 12.163 / 12.326 / 12.323 |          12.266 | -4.42 [-8.77, +0.10]    |
| hgconv_d3_w64_p0.2   | 12.465 / 12.185 / 12.283 |          12.283 | -3.99 [-11.71, +3.26]   |
