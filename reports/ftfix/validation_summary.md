# Validation summary

Games built: 6153; stints: 184381 (30.0 per game)

## Pipeline output by season

| season   |   games |   stints |   per_game |   zero_poss |   kept |   mean_poss |   median_poss | le2_poss   |   garbage |   players |   lineups |   home_margin |   rotation_bad |   five_fail |   lineup_errors |
|:---------|--------:|---------:|-----------:|------------:|-------:|------------:|--------------:|:-----------|----------:|----------:|----------:|--------------:|---------------:|------------:|----------------:|
| 2021-22  |    1230 |    36312 |       29.5 |         557 |  35755 |        3.38 |           2.5 | 42.9%      |       501 |       605 |     17157 |          1.73 |              6 |           0 |               0 |
| 2022-23  |    1230 |    36414 |       29.6 |         571 |  35843 |        3.41 |           2.5 | 43.1%      |       387 |       539 |     16560 |          2.5  |              3 |           0 |               0 |
| 2023-24  |    1231 |    35787 |       29.1 |         544 |  35243 |        3.44 |           2.5 | 42.3%      |       476 |       572 |     15701 |          2.17 |              6 |           0 |               0 |
| 2024-25  |    1231 |    36739 |       29.8 |         565 |  36174 |        3.37 |           2.5 | 42.8%      |       491 |       569 |     17775 |          1.63 |              1 |           0 |               0 |
| 2025-26  |    1231 |    39129 |       31.8 |         760 |  38369 |        3.19 |           2.5 | 44.7%      |       576 |       582 |     19245 |          1.75 |              8 |           0 |               0 |

## Final-score check

Games whose stint points do not sum to the box-score final: 0

## Five-player check

Games with a stint that does not have exactly five players per side: 0

Games with inconsistent GameRotation data (rebuilt from play-by-play): 24

Lineup errors logged (substitution of a player not on the floor etc.): 0 in 0 games

## Possession check (play-by-play count vs box-score estimate)

Team-games: 12306. Estimate = FGA - (OREB + live team OREB) + TOV + 0.44 FTA. Configured offset 0.4, tolerance 3.0.

|                                                  |   count |   mean |   std |   min |   25% |   50% |   75% |   max |
|:-------------------------------------------------|--------:|-------:|------:|------:|------:|------:|------:|------:|
| pbp - estimate                                   |   12306 |  0.39  | 1.216 | -4.2  | -0.44 |  0.36 |   1.2 |  4.88 |
| pbp - estimate, excluding period-end possessions |   12306 | -0.417 | 0.919 | -4.56 | -1    | -0.36 |   0.2 |  2.56 |

Decomposition of the offset (mean per team-game):

|   period-end possessions |   residual (diff - period_end) |    FTA |   FT trips (2-3 shots) |   and-ones |   live team OREB |   dead-ball team rebounds |   empty period-end possessions (not counted) |
|-------------------------:|-------------------------------:|-------:|-----------------------:|-----------:|-----------------:|--------------------------:|---------------------------------------------:|
|                    0.807 |                         -0.417 | 22.454 |                  9.464 |      2.431 |            3.393 |                     2.581 |                                        2.028 |

| season   |   mean_diff |    sd |   mean_wo_pe |   sd_wo_pe |
|:---------|------------:|------:|-------------:|-----------:|
| 2021-22  |       0.431 | 1.252 |       -0.419 |      0.928 |
| 2022-23  |       0.304 | 1.248 |       -0.519 |      0.948 |
| 2023-24  |       0.389 | 1.201 |       -0.456 |      0.913 |
| 2024-25  |       0.563 | 1.182 |       -0.332 |      0.877 |
| 2025-26  |       0.263 | 1.171 |       -0.36  |      0.914 |

- Outside tolerance 3.0 (raw, centre 0.00): 1.94% of team-games

- Outside tolerance 3.0 (configured offset, centre 0.40): 1.54% of team-games

- Outside tolerance 3.0 (re-centred on the measured mean, centre 0.39): 1.54% of team-games


Team-games flagged with the configured offset: 189 (187 games); written to data/processed/possession_flags.csv.


Raw-count agreement with the game log (team-games with any difference):

|   FGA |   FGM |   FG3A |   FTA |   TOV |   PTS |
|------:|------:|-------:|------:|------:|------:|
|     0 |     0 |      0 |     0 |     3 |     0 |

OREB: box-score OREB counts player rebounds only; play-by-play player OREB differs from the box in 7 team-games.

## Player-season possessions vs stats.nba.com (independent check of lineups x possessions)

| season   |   players |   median_ratio |    p05 |    p95 | mean_abs_pct   |   minutes_median_ratio |
|:---------|----------:|---------------:|-------:|-------:|:---------------|-----------------------:|
| 2021-22  |       437 |         0.9757 | 0.9642 | 0.9843 | 2.48%          |                 0.9967 |
| 2022-23  |       423 |         0.9765 | 0.9648 | 0.9839 | 2.44%          |                 0.9972 |
| 2023-24  |       426 |         0.9766 | 0.9644 | 0.986  | 2.38%          |                 0.9974 |
| 2024-25  |       448 |         0.9759 | 0.964  | 0.9854 | 2.43%          |                 0.9973 |
| 2025-26  |       452 |         0.9739 | 0.9603 | 0.9828 | 2.71%          |                 0.9967 |

`median_ratio` is our possessions on the floor (average of both teams) divided by the league's POSS for players with at least 500 POSS; `minutes_median_ratio` compares our on-floor seconds with MIN x GP.
