# Seed-aggregated results

Seeds requested: [0, 1, 2]. Baseline: **ctxonly_w64_p0.2 (3-seed ensemble)**. Differences are in possession-weighted squared error, squared points per 100 possessions; negative = better than ctxonly_w64_p0.2 (3-seed ensemble); `*` marks a 95% interval that excludes zero.

## Validation wRMSE per seed

| run                                |   seed 0 |   seed 1 |   seed 2 |
|:-----------------------------------|---------:|---------:|---------:|
| deepsets_d0_w64_p0.2               |  101.287 |  101.289 |  101.289 |
| edhnn_d1_w64_p0.2                  |  101.29  |  101.294 |  101.287 |
| allset_d1_w64_p0.2                 |  101.299 |  101.303 |  101.278 |
| hgconv_d1_w64_p0.2                 |  101.29  |  101.294 |  101.28  |
| ctxonly_w64_p0.2 (3-seed ensemble) |  101.006 |  101.006 |  101.006 |

## Per seed: paired difference vs ctxonly_w64_p0.2 (3-seed ensemble) (point estimates), mean +- s.d. over seeds, seeds significant

Each cell: the seeds' point estimates; their mean +- s.d.; how many seeds are significantly better than the baseline.

| run                  |   seeds | test 1 (games)                                          | test 2 (season)                                         | test 3 (unseen)                                         | test 1+2, no garbage, n_s > 2                           |
|:---------------------|--------:|:--------------------------------------------------------|:--------------------------------------------------------|:--------------------------------------------------------|:--------------------------------------------------------|
| deepsets_d0_w64_p0.2 |       3 | +45.20 / +44.83 / +44.83; mean +44.95 +- 0.22; 0/3 sig. | +14.12 / +13.73 / +15.79; mean +14.54 +- 1.10; 0/3 sig. | +24.39 / +23.98 / +25.65; mean +24.67 +- 0.87; 0/3 sig. | +19.75 / +19.35 / +20.23; mean +19.78 +- 0.44; 0/3 sig. |
| edhnn_d1_w64_p0.2    |       3 | +46.05 / +45.57 / +44.31; mean +45.31 +- 0.90; 0/3 sig. | +14.48 / +14.80 / +16.39; mean +15.22 +- 1.03; 0/3 sig. | +24.68 / +24.97 / +26.31; mean +25.32 +- 0.87; 0/3 sig. | +19.31 / +19.01 / +21.45; mean +19.93 +- 1.33; 0/3 sig. |
| allset_d1_w64_p0.2   |       3 | +45.49 / +47.25 / +47.10; mean +46.62 +- 0.98; 0/3 sig. | +14.18 / +17.72 / +11.80; mean +14.57 +- 2.98; 0/3 sig. | +24.29 / +27.84 / +22.73; mean +24.95 +- 2.62; 0/3 sig. | +17.90 / +20.32 / +18.85; mean +19.02 +- 1.22; 0/3 sig. |
| hgconv_d1_w64_p0.2   |       3 | +44.80 / +43.87 / +45.91; mean +44.86 +- 1.02; 0/3 sig. | +15.46 / +15.38 / +15.59; mean +15.48 +- 0.11; 0/3 sig. | +25.38 / +25.47 / +25.50; mean +25.45 +- 0.06; 0/3 sig. | +20.68 / +19.86 / +20.98; mean +20.51 +- 0.58; 0/3 sig. |

## Seed ensemble (predictions averaged over seeds): paired difference vs ctxonly_w64_p0.2 (3-seed ensemble), 95% game-bootstrap interval

| run                  | test 1 (games)            | test 2 (season)        | test 3 (unseen)           | test 1+2, no garbage, n_s > 2   |
|:---------------------|:--------------------------|:-----------------------|:--------------------------|:--------------------------------|
| deepsets_d0_w64_p0.2 | +44.84 [+23.46, +64.66] * | +14.42 [-1.75, +29.91] | +24.54 [+10.03, +38.16] * | +19.66 [+8.07, +32.55] *        |
| edhnn_d1_w64_p0.2    | +45.02 [+24.34, +64.70] * | +14.90 [-0.86, +30.03] | +24.99 [+10.46, +39.02] * | +19.61 [+7.79, +32.46] *        |
| allset_d1_w64_p0.2   | +45.69 [+24.95, +65.13] * | +13.60 [-1.44, +28.72] | +23.95 [+10.14, +38.28] * | +18.09 [+6.20, +30.81] *        |
| hgconv_d1_w64_p0.2   | +43.77 [+22.46, +63.61] * | +14.47 [-1.48, +30.08] | +24.38 [+9.86, +38.66] *  | +19.52 [+7.76, +32.38] *        |

## Seed ensemble by stint length, test 1 + test 2 (same units)

| run                  | n_s <= 2               | 2 < n_s <= 5            | n_s > 5                   |
|:---------------------|:-----------------------|:------------------------|:--------------------------|
| deepsets_d0_w64_p0.2 | +3.37 [-33.01, +39.13] | +9.49 [-11.76, +30.58]  | +44.57 [+27.55, +60.58] * |
| edhnn_d1_w64_p0.2    | +5.74 [-30.84, +40.78] | +10.25 [-10.73, +30.88] | +43.80 [+27.00, +59.77] * |
| allset_d1_w64_p0.2   | +8.04 [-27.83, +42.23] | +6.62 [-14.26, +27.45]  | +44.74 [+28.63, +60.80] * |
| hgconv_d1_w64_p0.2   | +3.08 [-33.42, +39.00] | +8.36 [-12.63, +30.17]  | +45.18 [+27.76, +61.71] * |

## Lineups aggregated over their test 1+2 possessions (at least 200): 92 lineups

RMSE of the possession-weighted lineup margin; paired difference in weighted squared lineup error vs ctxonly_w64_p0.2 (3-seed ensemble) for the seed ensemble, 95% interval from resampling lineups.

| run                                | RMSE per seed            |   ensemble RMSE | ensemble vs baseline      |
|:-----------------------------------|:-------------------------|----------------:|:--------------------------|
| ctxonly_w64_p0.2 (3-seed ensemble) |                          |          13.357 |                           |
| deepsets_d0_w64_p0.2               | 12.287 / 12.291 / 12.336 |          12.303 | -27.04 [-45.09, -11.97] * |
| edhnn_d1_w64_p0.2                  | 12.323 / 12.311 / 12.268 |          12.297 | -27.20 [-44.94, -11.89] * |
| allset_d1_w64_p0.2                 | 12.357 / 12.425 / 12.283 |          12.343 | -26.05 [-43.13, -11.24] * |
| hgconv_d1_w64_p0.2                 | 12.294 / 12.282 / 12.204 |          12.253 | -28.28 [-46.54, -12.26] * |

## Lineups aggregated over their test 2 (held-out season) possessions (at least 200): 84 lineups

RMSE of the possession-weighted lineup margin; paired difference in weighted squared lineup error vs ctxonly_w64_p0.2 (3-seed ensemble) for the seed ensemble, 95% interval from resampling lineups.

| run                                | RMSE per seed            |   ensemble RMSE | ensemble vs baseline      |
|:-----------------------------------|:-------------------------|----------------:|:--------------------------|
| ctxonly_w64_p0.2 (3-seed ensemble) |                          |          13.342 |                           |
| deepsets_d0_w64_p0.2               | 12.268 / 12.274 / 12.319 |          12.285 | -27.08 [-46.31, -11.04] * |
| edhnn_d1_w64_p0.2                  | 12.313 / 12.305 / 12.258 |          12.288 | -27.02 [-45.51, -10.76] * |
| allset_d1_w64_p0.2                 | 12.347 / 12.427 / 12.268 |          12.335 | -25.86 [-44.26, -9.93] *  |
| hgconv_d1_w64_p0.2                 | 12.278 / 12.266 / 12.189 |          12.237 | -28.27 [-47.55, -11.55] * |
