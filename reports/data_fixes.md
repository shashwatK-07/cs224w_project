# Data flaws found and fixed before modelling

Scope: the five regular seasons 2021-22 to 2025-26 (6,150 games) plus the three NBA Cup finals, all
with PlayByPlayV3 and GameRotation cached in `cs224w_data_raw/raw`. The pipeline in `src/synergy`
was written from scratch against those files; the milestone's own code was not in the workspace.
Numbers below come from `reports/validation_summary.md` and `data/processed/build_notes.txt`.

## Result after the fixes

| check | milestone (1,200 games, 2021-22) | now (6,153 games, five seasons) |
|---|---|---|
| games failing the five-player check | 6 | 0 |
| games failing the final-score check | 2 | 0 |
| games excluded for incomplete rotation data | 6 | 0 (24 games rebuilt from play-by-play) |
| team-games outside the possession tolerance | 8.5% | 1.5% (189 team-games, symmetric, no data error behind them) |
| possession count minus box-score estimate | +1.04 (s.d. 1.39) | +0.39 (s.d. 1.22); +0.8 of it is period-end possessions |
| stints per game / mean possessions per stint | 29.4 / 3.43 | 30.0 / 3.37 |
| stints with at most two possessions | 42.2% | 43% (44% in 2025-26) |

Independent check added: for every player-season, possessions on the floor summed from the stint table
are 0.976 of the league's own POSS figure (5th to 95th percentile 0.965 to 0.985 across 2,186
player-seasons), and on-floor seconds match MIN x GP to 0.3%. The 2.4% gap is definitional: the league
counts a possession for a team that receives the ball at a period end without an event (2.0 per
team-game); we do not, following the milestone's definition.

## Flaws and fixes

### 1. Possession check was miscentred because of dead-ball team rebounds (milestone "open" issue)

The league logs a team "rebound" after every missed non-final free throw (1 of 2, 1 of 3, technical,
flagrant) and after some other dead balls: 2.6 per team-game. These are not rebounds that continue a
possession. Subtracting all play-by-play team offensive rebounds from the box-score formula, as the
milestone did, therefore undercounts by about 2.6 and the suspected cause (end-of-period
possessions) explained only 0.8 of it.

Fix: `stints.py` separates live team offensive rebounds (after a missed field goal or final free throw,
3.4 per team-game; they continue the possession) from dead-ball team rebounds (`DEADBALL_REB`; no
effect). The estimate in `validate.py` subtracts only the live ones. With that the count exceeds the
estimate by 0.39 on average; the decomposition in the validation summary attributes +0.81 to possessions
closed by a period ending, which the box-score formula cannot see, and -0.42 to the 0.44 FTA
approximation (actual trips are 0.42 FTA). The check is re-centred on +0.4 in `config.yaml`
(`possessions.offset`) with the tolerance kept at 3. The 189 team-games still flagged are symmetric
(96 high, 93 low), are heavy on free throws and technicals, and all agree with the game log on FGA, FTA,
TOV and points, so they are noise in the formula, not bad data.

### 2. Incomplete or corrupt GameRotation data (milestone "open" issue)

Across five seasons 24 games (47 team-games) have rotation data that never has exactly five players on
the floor: missing players, duplicated rows, overlapping intervals, even negative counts. The six games
in 2021-22 are the ones the milestone excluded.

Fix: `lineups.py` infers period starters from play-by-play first (a player who acts before being
substituted in, or who is substituted out before being substituted in, started the period; technical
fouls, ejections and timeouts do not count as on-court evidence because they can come from the bench)
and uses GameRotation only to fill starters that have no play-by-play evidence, then the previous
period's closing lineup. All 24 games now pass the five-player check; nothing is excluded.

### 3. Substitutions whose incoming player could not be resolved by name

Play-by-play names the incoming player only in the description. Four separate problems broke a naive
lookup and together produced 1,383 lineup errors in 784 games on the first build:

- multi-letter first-name prefixes when a team has two players with the same surname: "Je. Green",
  "Ja. Green", "Jal. Williams", "Jay. Williams";
- accents in play-by-play names but not in the rotation file ("Jokić" vs "Jokic"), and transliterated
  umlauts ("Pöltl" vs "Poeltl");
- suffixes used inconsistently ("Williams" vs "Williams III", "Martin Jr." vs "KJ Martin"), which
  needs an exact match to win before a suffix-stripped match;
- renamed players ("Kanter" in descriptions, "Freedom" in the roster), first names used as the name
  ("Yongxi"), and players absent from a game's rotation file.

Fix: a normalised matcher with exact-then-loose keys, aliases taken from the outgoing name of every
substitution line, elimination among substitutions logged at the same instant, a season-wide team
roster built from all rotation files, the rotation entry time as a tie-breaker and the historical
PlayerIndex (restricted to players active that season) as the last resort. Remaining errors: 0.

### 4. Substitutions logged at 12:00 and period-start events out of order

The rotation file reports the post-substitution lineup for substitutions logged at 12:00, so trusting
rotation starters and then applying the 12:00 substitution produced "already on the floor" errors (686).
Delay-of-game violations at 12:00 can precede the period-start event. Fix: play-by-play starters take
precedence (item 2), and a period is started once, at its first action.

### 5. Duplicated substitution lines in the play-by-play itself

Two games contain cancelling or duplicate substitution lines (e.g. "Robinson FOR Vincent", "Dedmon FOR
Robinson", "Robinson FOR Dedmon" at the same instant; "Nunn FOR Schroder" when Nunn is already on the
floor and Schroder already off). These are skipped and noted instead of excluding the games.

### 6. Free-throw trips that never close

If a trip's final free throw is missing from the data, deferring substitutions until the trip closes
would hold every later substitution until the period ends. A trip now closes on any other on-court
event (shot, rebound, turnover) or when a new trip starts.

### 7. Running score in the play-by-play is unreliable mid-game

Ten games have period-end running scores that disagree with the counted points by one or two points,
while the counted final matches the official box score in all 6,153 games. The per-period comparison
is now a note; the final-score check uses the game log.

### 8. Team-level events carry teamId 0

Team rebounds, team turnovers (shot-clock, 8-second and 5-second violations, 0.7 per team-game) and
some violations have `teamId = 0` with `personId` equal to the team id. A reader that keys on `teamId`
silently drops them; the builder resolves the team from `personId` for these rows.

### 9. New "Heave" event in 2025-26

From 2025-26 end-of-period heaves are logged as `actionType = "Heave"` and no longer count as field
goal attempts (1,093 events). They are treated as a miss for possession purposes (the period end or
the rebound closes the possession) and are not counted in FGA, so season counts remain comparable.

### 10. Missing prior-season player tables for node features

Node features for season t come from season t-1, so 2020-21 to 2024-25 are needed. Only 2022-23 and
2023-24 were cached. `scripts/fetch_player_stats.py` fetched 2020-21, 2021-22, 2024-25 and 2025-26
(Base per-100, Base totals, Advanced per-game and Bio tables) into the raw folder with the existing
naming. `features.py` builds the 26 features for all 2,867 player-season nodes with no missing
cells; 30 to 36% of nodes per season carry the `no_prior_stats` flag.

### 11. Neutral-site games

The game log marks both teams as the visitor only from 2024-25. By date and teams the list is 19 games
(2 in 2022-23, 5 in 2023-24, 6 in 2024-25, 6 in 2025-26 including the three Cup finals), listed in
`config.yaml`. The milestone says 20; we could not find a twentieth and the list should be checked by
whoever compiled the original. The home team for these games comes from the GameRotation file, which
agrees with the game log for all 6,140 games that have a listed home team.

## Things that were checked and are fine

- All 6,150 regular-season games plus the three Cup finals have both raw files; no file is truncated.
- FGA, FGM, 3PA, FTA and points from play-by-play equal the game log in every team-game; turnovers
  differ in 3 team-games and player offensive rebounds in 7 (league box-score corrections).
- Zero-possession stints (2% of stints) are lineups that were on the floor across a dead ball only;
  they are kept in `stints.parquet` and dropped from `stints_model.parquet`, as in the milestone.

## RAPM baseline on the rebuilt tables (possession-weighted RMSE, points per 100)

| model | validation | test 1 (games) | test 2 (2025-26) | test 3 (unseen lineups) |
|---|---|---|---|---|
| intercept only | 101.76 | 99.40 | 105.79 | 105.70 |
| RAPM, lambda 2000 chosen on validation | 101.36 | 98.98 | 105.50 | 105.41 |

Home-court intercept +1.89 per 100 (+1.70 on 2021-22 alone), player value s.d. 2.31. On 2021-22 only,
RAPM beats the intercept by 0.40 on test games (the milestone measured 0.26 with a different game
split). Test 2 is noisier because 2025-26 stints are shorter (3.2 possessions on average).
