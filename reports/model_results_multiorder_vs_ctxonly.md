# Model results

Paired differences are against **ctxonly_w64_p0.2_s0**.

## Possession-weighted RMSE (points per 100 possessions)

| model                            |     val |   test_games |   test_season |   test 3 (unseen) |
|:---------------------------------|--------:|-------------:|--------------:|------------------:|
| intercept only                   | 101.757 |       99.395 |       105.792 |           105.698 |
| RAPM (lam 2000)                  | 101.363 |       98.982 |       105.495 |           105.406 |
| deepsets_d0_w64_p0.2_s0_ctx_o235 | 101.084 |       98.721 |       105.417 |           105.283 |
| ctxonly_w64_p0.2_s0              | 101.061 |       98.728 |       105.397 |           105.262 |

## Paired difference in weighted squared error vs ctxonly_w64_p0.2_s0 (negative = better), 95% game-bootstrap interval

| model                            | test 1 (games)               | test 2 (season)            | test 3 (unseen)            | test 1+2, no garbage time, n_s > 2   |
|:---------------------------------|:-----------------------------|:---------------------------|:---------------------------|:-------------------------------------|
| intercept only                   | +131.97 [+102.14, +159.87] * | +83.38 [+61.91, +106.15] * | +92.03 [+71.48, +112.88] * | +83.58 [+65.36, +103.25] *           |
| RAPM (lam 2000)                  | +50.13 [+31.10, +68.90] *    | +20.55 [+6.50, +34.59] *   | +30.33 [+17.86, +42.70] *  | +23.80 [+12.61, +35.34] *            |
| deepsets_d0_w64_p0.2_s0_ctx_o235 | -1.54 [-15.69, +12.55]       | +4.09 [-5.68, +14.60]      | +4.62 [-5.27, +14.48]      | +11.20 [+1.93, +20.71] *             |

`*` marks an interval that excludes zero. Units: squared points per 100 possessions.

## By stint length, test 1 + test 2 (difference vs ctxonly_w64_p0.2_s0, same units)

| model                            | n_s <= 2                   | 2 < n_s <= 5             | n_s > 5                  |
|:---------------------------------|:---------------------------|:-------------------------|:-------------------------|
| intercept only                   | +149.79 [+102.75, +198.55] | +84.42 [+55.77, +114.01] | +88.85 [+60.76, +115.78] |
| RAPM (lam 2000)                  | +18.38 [-14.12, +51.73]    | +16.22 [-3.08, +35.98]   | +45.97 [+30.33, +61.81]  |
| deepsets_d0_w64_p0.2_s0_ctx_o235 | -39.41 [-61.51, -16.01]    | +14.10 [+0.93, +28.04]   | +7.65 [-5.14, +20.19]    |

## Lineups aggregated over all their test possessions (at least 200)

| model                            |   aggregated RMSE |   lineups |
|:---------------------------------|------------------:|----------:|
| intercept only                   |            13.216 |        92 |
| RAPM (lam 2000)                  |            12.449 |        92 |
| deepsets_d0_w64_p0.2_s0_ctx_o235 |            13.013 |        92 |
| ctxonly_w64_p0.2_s0              |            13.283 |        92 |

## Share of prediction variance due to the synergy term, by season (all stints)

| model                            | 2021-22         | 2022-23         | 2023-24         | 2024-25         | 2025-26         |
|:---------------------------------|:----------------|:----------------|:----------------|:----------------|:----------------|
| deepsets_d0_w64_p0.2_s0_ctx_o235 | 17.3% (sd 5.32) | 12.1% (sd 4.39) | 12.2% (sd 4.62) | 11.9% (sd 4.72) | 13.7% (sd 4.95) |
| ctxonly_w64_p0.2_s0              | 0.0% (sd 0.00)  | 0.0% (sd 0.00)  | 0.0% (sd 0.00)  | 0.0% (sd 0.00)  | 0.0% (sd 0.00)  |
