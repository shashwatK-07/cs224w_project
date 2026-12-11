# Model results (target data/results/targets.parquet:y_xpts)

Paired differences are against **ctxonly_w64_p0.2_s0_y_xpts**.

## Possession-weighted RMSE (points per 100 possessions)

| model                              |    val |   test_games |   test_season |   test 3 (unseen) |
|:-----------------------------------|-------:|-------------:|--------------:|------------------:|
| intercept only                     | 64.747 |       63.84  |        68.554 |            68.538 |
| RAPM (lam 2000)                    | 64.526 |       63.574 |        68.373 |            68.348 |
| deepsets_d0_w64_p0.2_s0_ctx_y_xpts | 64.268 |       63.272 |        68.278 |            68.201 |
| edhnn_d1_w64_p0.2_s0_ctx_y_xpts    | 64.25  |       63.252 |        68.254 |            68.176 |
| ctxonly_w64_p0.2_s0_y_xpts         | 64.199 |       63.241 |        68.227 |            68.155 |

## Paired difference in weighted squared error vs ctxonly_w64_p0.2_s0_y_xpts (negative = better), 95% game-bootstrap interval

| model                              | test 1 (games)            | test 2 (season)           | test 3 (unseen)           | test 1+2, no garbage time, n_s > 2   |
|:-----------------------------------|:--------------------------|:--------------------------|:--------------------------|:-------------------------------------|
| intercept only                     | +76.11 [+61.56, +88.99] * | +44.77 [+35.96, +53.88] * | +52.33 [+43.16, +60.61] * | +38.78 [+31.52, +45.85] *            |
| RAPM (lam 2000)                    | +42.20 [+31.94, +51.94] * | +19.87 [+12.82, +27.46] * | +26.32 [+19.34, +33.41] * | +13.20 [+7.80, +18.65] *             |
| deepsets_d0_w64_p0.2_s0_ctx_y_xpts | +3.93 [-2.32, +10.38]     | +6.96 [+3.07, +10.84] *   | +6.28 [+2.54, +10.27] *   | +4.05 [+0.74, +7.46] *               |
| edhnn_d1_w64_p0.2_s0_ctx_y_xpts    | +1.46 [-3.85, +6.58]      | +3.71 [+0.29, +7.00] *    | +2.89 [-0.28, +6.04]      | +1.47 [-1.27, +4.23]                 |

`*` marks an interval that excludes zero. Units: squared points per 100 possessions.

## By stint length, test 1 + test 2 (difference vs ctxonly_w64_p0.2_s0_y_xpts, same units)

| model                              | n_s <= 2                  | 2 < n_s <= 5            | n_s > 5                 |
|:-----------------------------------|:--------------------------|:------------------------|:------------------------|
| intercept only                     | +109.15 [+85.68, +131.06] | +48.65 [+37.00, +59.75] | +36.43 [+26.40, +45.61] |
| RAPM (lam 2000)                    | +66.49 [+47.06, +85.40]   | +19.86 [+10.72, +29.26] | +16.42 [+9.27, +23.86]  |
| deepsets_d0_w64_p0.2_s0_ctx_y_xpts | +16.88 [+5.05, +29.97]    | +3.25 [-2.43, +8.61]    | +4.64 [+0.53, +8.62]    |
| edhnn_d1_w64_p0.2_s0_ctx_y_xpts    | +11.68 [+1.66, +22.88]    | +1.24 [-2.85, +5.54]    | +1.45 [-1.99, +4.70]    |

## Lineups aggregated over all their test possessions (at least 200)

| model                              |   aggregated RMSE |   lineups |
|:-----------------------------------|------------------:|----------:|
| intercept only                     |             6.058 |        92 |
| RAPM (lam 2000)                    |             5.382 |        92 |
| deepsets_d0_w64_p0.2_s0_ctx_y_xpts |             5.758 |        92 |
| edhnn_d1_w64_p0.2_s0_ctx_y_xpts    |             5.589 |        92 |
| ctxonly_w64_p0.2_s0_y_xpts         |             5.822 |        92 |

## Share of prediction variance due to the synergy term, by season (all stints)

| model                              | 2021-22         | 2022-23        | 2023-24         | 2024-25         | 2025-26         |
|:-----------------------------------|:----------------|:---------------|:----------------|:----------------|:----------------|
| deepsets_d0_w64_p0.2_s0_ctx_y_xpts | 13.9% (sd 3.02) | 8.3% (sd 2.41) | 10.5% (sd 2.63) | 10.6% (sd 2.75) | 10.7% (sd 2.62) |
| edhnn_d1_w64_p0.2_s0_ctx_y_xpts    | 12.3% (sd 2.73) | 6.8% (sd 2.07) | 8.2% (sd 2.20)  | 10.6% (sd 2.69) | 9.1% (sd 2.27)  |
| ctxonly_w64_p0.2_s0_y_xpts         | 0.0% (sd 0.00)  | 0.0% (sd 0.00) | 0.0% (sd 0.00)  | 0.0% (sd 0.00)  | 0.0% (sd 0.00)  |
