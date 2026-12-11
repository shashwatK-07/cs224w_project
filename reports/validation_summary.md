# Validation summary

Games built: 6153; stints: 184784 (30.0 per game)

## Pipeline output by season

| season   |   games |   stints |   per_game |   zero_poss |   kept |   mean_poss |   median_poss | le2_poss   |   garbage |   players |   lineups |   home_margin |   rotation_bad |   five_fail |   lineup_errors |
|:---------|--------:|---------:|-----------:|------------:|-------:|------------:|--------------:|:-----------|----------:|----------:|----------:|--------------:|---------------:|------------:|----------------:|
| 2021-22  |    1230 |    36398 |       29.6 |         668 |  35730 |        3.38 |           2.5 | 43.0%      |       506 |       605 |     17155 |          1.74 |              6 |           0 |               0 |
| 2022-23  |    1230 |    36494 |       29.7 |         700 |  35794 |        3.41 |           2.5 | 43.0%      |       388 |       539 |     16563 |          2.5  |              3 |           0 |               0 |
| 2023-24  |    1231 |    35858 |       29.1 |         686 |  35172 |        3.45 |           2.5 | 42.1%      |       477 |       572 |     15711 |          2.18 |              6 |           0 |               0 |
| 2024-25  |    1231 |    36822 |       29.9 |         697 |  36125 |        3.37 |           2.5 | 42.9%      |       495 |       569 |     17784 |          1.64 |              1 |           0 |               0 |
| 2025-26  |    1231 |    39212 |       31.9 |         944 |  38268 |        3.2  |           2.5 | 44.4%      |       575 |       582 |     19248 |          1.77 |              8 |           0 |               0 |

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
| 2021-22  |       437 |         0.9756 | 0.9645 | 0.9839 | 2.47%          |                 0.9967 |
| 2022-23  |       423 |         0.9765 | 0.9652 | 0.9838 | 2.42%          |                 0.997  |
| 2023-24  |       426 |         0.9767 | 0.9659 | 0.9865 | 2.36%          |                 0.9972 |
| 2024-25  |       448 |         0.9761 | 0.9649 | 0.9852 | 2.42%          |                 0.9971 |
| 2025-26  |       452 |         0.9738 | 0.961  | 0.9829 | 2.70%          |                 0.9963 |

`median_ratio` is our possessions on the floor (average of both teams) divided by the league's POSS for players with at least 500 POSS; `minutes_median_ratio` compares our on-floor seconds with MIN x GP.
