# Model stage: what was built and what it shows

Companion to `model_results.md` (real target) and `model_results_synthetic_{1,3,10}.md` (planted
targets). All numbers are from the quick suite: one configuration per encoder (depth 1, width 64,
dropout 0.2 for the real target), seed 0, trained full-batch on 114,262 training stints from
2021-22 to 2024-25. Units are points per 100 possessions unless stated.

## Update (2026-12-10): three seeds and a stint-building fix

The sections after this one are the original single-seed write-up and are left as they were. Two things were
added: the full grid with three seeds (`model_results_seeds.md`, from `python scripts/run_models.py --seeds 0 1 2
--skip-synthetic` and `python -m synergy.seeds`), and a fix to how free-throw trips are closed, with its results
in `ftfix/`. The new comparisons average the three seeds' predictions ("seed ensemble") and keep the game
bootstrap; the lineup-level comparison now has its own paired bootstrap over lineups (`seeds.py`).

**Three seeds, grid-selected configurations, data as before.** The grid picked ED-HNN depth 2, AllSet depth 1
width 32 and HypergraphConv depth 3 (DeepSets unchanged); validation gains over the quick configurations are in
the third decimal.

| seed ensemble vs RAPM | test 2 (2025-26) | test 3 (unseen) | no garbage, n_s > 2 | lineups, 2025-26 (84) |
|---|---|---|---|---|
| DeepSets | -5.67 [-8.66, -2.22] * | -5.42 * | -2.48 [-5.64, +0.79] | -5.10 [-9.98, -0.02] * |
| ED-HNN d2 | -6.29 [-9.39, -2.63] * | -6.25 * | -2.85 [-5.71, +0.29] | -5.83 [-11.63, -0.21] * |
| AllSet d1 w32 | -8.39 [-11.15, -5.55] * | -8.00 * | -5.20 [-7.68, -2.69] * | -4.42 [-8.77, +0.10] |
| HypergraphConv d3 | -5.42 [-9.57, -0.98] * | -5.38 * | -0.48 [-4.58, +3.51] | -3.99 [-11.71, +3.26] |

* The headline holds across seeds: every encoder beats RAPM on the held-out season and on unseen lineups.
* The short-stint caveat (fact 1 below) is weaker than the single-seed run suggested. Tuned AllSet is
  significantly better than RAPM on non-garbage stints of more than two possessions in all three seeds
  (-5.9 / -3.6 / -4.5), and on 2 < n_s <= 5 (-6.9 [-10.6, -2.9]). The other three are not, and most of every
  model's gain is still in n_s <= 2. Whether AllSet's gain survives a context head is tested below
  ("Tuned AllSet against the context-only model").
* At the lineup level on the *realised* margin, ED-HNN and DeepSets now clear zero over the held-out season,
  where the single seed "pointed the same way but did not clear zero". The effect is about 2% of lineup RMSE
  (12.21 vs 12.45).
* HypergraphConv at depth 3 is unstable across seeds (no-garbage n_s > 2: +6.5 / -2.4 / +0.3). AllSet, the
  least reliable encoder on the planted targets, is the most consistent on the real one. Message passing still
  shows no systematic advantage over DeepSets; the spread between seeds is as large as that between encoders.

**The free-throw trip fix.** After a missed non-final free throw the league logs a dead-ball team "rebound".
The builder treated it as the end of the trip, so a substitution logged after it was applied before the last
free throw, which then went, with its possession, to the incoming lineup. That happens about 1.7 times per game
(about 10,000 trips), almost all in very short stints, the stints this project's caveats are about. Fixed in
`stints.py`, behind `stints.deadball_rebound_keeps_trip` in `config.yaml`. The switch is **off by default** so
that the committed tables and every report except `ftfix/` stay reproducible; switching it on is the correct
rule and is the recommended setting for any rerun. With it on: 184,381 stints instead of 184,784, 19% fewer
zero-possession stints, the same total possessions, and RAPM's validation wRMSE 101.309 (the targets changed,
so this is not comparable with 101.363).

Quick configurations, three seeds, corrected tables (`ftfix/model_results_seeds*.md`):

| | test 2 vs RAPM | no garbage, n_s > 2, vs RAPM | test 2 vs context-only, with context head | no garbage, n_s > 2, vs context-only |
|---|---|---|---|---|
| DeepSets | -6.19 * | -2.96 [-6.25, +0.53] | -1.76 [-10.00, +7.30] | +2.01 |
| ED-HNN d1 | -5.71 * | -3.01 [-5.89, -0.13] * | -5.26 [-13.17, +3.66] | -2.23 |
| AllSet d1 w64 | -7.00 * | -4.53 [-6.96, -1.93] * | -11.67 [-19.48, -3.03] * | -6.45 [-13.85, +0.42] |
| HypergraphConv d1 | -6.13 * | -3.10 [-7.04, +0.71] | -5.31 [-14.64, +5.44] | +1.26 |

* With the fix, all four encoders improve on RAPM on longer non-garbage stints in every seed, and ED-HNN and
  AllSet do so significantly. Part of the "gain only in short stints" pattern was therefore the misattributed
  free throws, which sit in exactly those stints.
* Against the context-only model (check A, now seeded), three encoders add nothing significant once situation
  is modelled, as before. AllSet + context is significantly better than context only on the held-out season
  and on unseen lineups and borderline on the longer stints, and by stint length its remaining gain is again
  mostly in n_s <= 2.
* The context-only model is significantly *worse* than RAPM at the lineup level (13.34 vs 12.52 RMSE over
  2025-26 lineups); it improves stint-level error by predicting situation, not lineups.

**Tuned AllSet against the context-only model** (d1 w32, three seeds, corrected tables;
`ftfix/model_results_seeds_allset_w32*.md`, `scripts/run_allset_ctx_ftfix.sh`):

| seed ensemble | test 1 (games) | test 2 (2025-26) | test 3 (unseen) | no garbage, n_s > 2 |
|---|---|---|---|---|
| AllSet vs RAPM | -4.32 [-9.21, +0.40] | -9.57 [-13.11, -6.05] * | -8.68 [-12.07, -5.08] * | -5.28 [-8.57, -1.81] * |
| AllSet + context vs context only | -9.40 [-19.54, +0.78] | -18.49 [-26.16, -9.82] * | -17.20 [-24.21, -9.26] * | -11.94 [-18.64, -5.06] * |

| AllSet + context vs context only, by stint length | n_s <= 2 | 2 < n_s <= 5 | n_s > 5 |
|---|---|---|---|
| seed ensemble | -36.56 [-54.38, -17.92] * | -13.95 [-24.26, -3.52] * | -9.58 [-19.31, -0.36] * |

* Unlike every other encoder, tuned AllSet keeps a significant gain over the context-only model once
  situation is modelled, on the held-out season, on unseen lineups and on the longer non-garbage stints, and
  the gain is present in every stint-length bin including n_s > 5. Per seed it is significant in 3/3 seeds on
  test 2 and test 3 and in 2/3 on the longer stints (-8.7 / -15.1 / -7.0).
* Test 1 (held-out games of the training seasons) does not clear zero, for this or any other comparison
  against the context model; test 1 is the smallest set (492 games).
* At the lineup level, AllSet + context beats context only (12.92 vs 13.34 RMSE over 2025-26 lineups) but
  neither beats plain RAPM (12.52): the context head trades lineup-level accuracy for stint-level accuracy.

**Revised reading.** The original conclusion stands for three of the four encoders: their edge over RAPM is
situational. Tuned AllSet is the exception. Its gain over RAPM reaches the longer stints in every seed, with or
without the fix, and with the fix it survives the context head across stint lengths. That is the project's
best evidence for a lineup effect beyond situation and additive player value. It is small (about 12 squared
points per 100 against context only, under 0.1 of RMSE), it rests on one encoder, and AllSet was singled out
after seeing the earlier test results, so this check is supporting evidence, not a pre-registered test. A
fresh season of data or a held-out encoder configuration would make it confirmatory.

**Still open.** (1) Rerunning the remaining reports with the fix on (`run_checks.sh`, `run_targets.sh`,
`run_seeds.sh`, `run_multiorder.sh`, synthetic). (2) The expected-points lineup result at three seeds
(`scripts/run_seeds.sh`, part B), which was not run.

## What was built

* **Hypergraph** (`hypergraph.py`): 2,867 player-season nodes with 26 z-scored features from the
  previous season plus a missing-prior flag; 86,461 five-player lineup hyperedges; each of the
  181,089 modelling stints points at a home edge, an away edge, ten RAPM player indices, the
  home-court flag, its possessions and its target.
* **Encoders** (`models.py`): ED-HNN, AllDeepSets (AllSet) and PyG `HypergraphConv`, each with
  LayerNorm residual layers; a lineup embedding is pooled from the five node states. Depth 0 is
  plain DeepSets over the lineup (no message passing between lineups).
* **Decoder**: y = h * home + sum beta_A - sum beta_B + g(z_A, z_B) - g(z_B, z_A). beta and h start
  at the RAPM ridge solution (lambda 2000) and the last layer of g starts at zero, so epoch 0 is
  exactly RAPM and early stopping on validation weighted RMSE can only keep what beats it.
* **Baselines without node features**: lineup-indicator ridge (one coefficient per lineup, on top of
  the RAPM design) and a factorization machine with pairwise teammate terms, both initialised at RAPM.
* **Evaluation** (`evaluate.py`): paired difference in possession-weighted squared error versus RAPM
  with a 95% interval from resampling whole games, on test 1 (held-out games), test 2 (2025-26),
  test 3 (unseen lineups) and a fourth set that drops garbage time and stints of at most two
  possessions; the same by stint length; RMSE of lineups aggregated over at least 200 test
  possessions; the share of prediction variance carried by the synergy term; and, for planted
  targets, the weighted correlation between the learned and planted synergy on test stints.
* **Semi-synthetic targets** (`synthetic.py`): y = RAPM fit + s(A) - s(B) + noise, where s is a fixed
  random bilinear interaction of the five players' features (not representable by any additive
  player model), scaled to a weighted s.d. of 1, 3 or 10 points per 100, with noise calibrated to the
  real data's weighted RMSE of about 100.

## Real target

Headline: all four feature-based encoders beat RAPM by a small, mostly significant margin; the two
feature-free baselines do not move.

| model | val wRMSE | test 2 (2025-26) difference vs RAPM | test 3 (unseen lineups) |
|---|---|---|---|
| RAPM (lambda 2000) | 101.363 | 0 | 0 |
| DeepSets (depth 0) | 101.341 | -5.12 [-8.50, -1.15] | -4.68 [-8.25, -0.93] |
| ED-HNN (depth 1) | 101.340 | -5.46 [-10.34, -0.34] | -5.03 [-9.76, -0.44] |
| AllSet (depth 1) | 101.347 | -3.64 [-6.81, -0.55] | -3.44 [-6.43, -0.32] |
| HypergraphConv (depth 1) | 101.344 | -5.56 [-9.15, -1.43] | -5.26 [-9.04, -1.51] |
| factorization machine (k 8) | 101.363 | +0.27 [+0.03, +0.54] | +0.20 [-0.02, +0.44] |
| lineup-indicator ridge | 101.364 | -0.07 [-0.25, +0.08] | -0.13 [-0.30, +0.04] |

A difference of -5 in weighted squared error is about 0.025 in RMSE at this scale, so the effect is
real but very small, consistent with the milestone's expectation that lineup synergy is a few points
per 100 at most.

Three facts qualify the headline.

1. **The gain sits in very short stints.** By stint length the encoders improve on RAPM by 17 to 25
   squared points for stints of at most two possessions, by 1 to 4 for three to five possessions,
   and by nothing for longer stints. On the set that drops garbage time and stints of at most two
   possessions no encoder is significantly better than RAPM (differences -2 to +0.6, all intervals
   cover zero). Short stints are mostly end-of-period and situational substitutions (offence-for-
   defence swaps, intentional-foul lineups), so what the encoders pick up there is plausibly
   lineup *usage* rather than on-court chemistry. This is the main caveat on any synergy claim.
2. **Message passing does not help on the real target.** DeepSets (no message passing) matches the
   three hypergraph encoders within noise everywhere. Depth-1 ED-HNN and HypergraphConv do slightly
   better than DeepSets on aggregated lineups (RMSE 12.20 and 12.22 vs 12.27; RAPM 12.45) but the
   ordering is within one seed of noise.
3. **Feature-free interaction models learn nothing.** The lineup-indicator ridge chooses a heavy
   penalty and its lineup coefficients have s.d. 0.3; the factorization machine's best epoch is its
   first. Any synergy in these data is not estimable from lineup co-occurrence alone, which is the
   motivation for node features in the milestone.

The synergy term accounts for 2 to 7% of prediction variance per season (s.d. 1.5 to 2.7 points per
100), with no trend across seasons.

## Planted synergy: can the architectures recover a known effect?

Weighted correlation between the learned and the planted synergy term on test stints:

| planted s.d. | DeepSets | ED-HNN | AllSet | HypergraphConv | FM | lineup ridge |
|---|---|---|---|---|---|---|
| 1 per 100 | 0.43 | 0.35 | 0.33 | 0.43 | 0.13 | 0.03 |
| 3 per 100 (dropout 0.2) | 0.55 | 0.15 (stopped at epoch 5) | 0.06 (stopped at epoch 4) | 0.42 | 0.08 | 0.06 |
| 3 per 100 (dropout 0, patience 60) | - | 0.35 | 0.30 (learned s.d. 0.00) | - | - | - |
| 10 per 100 (dropout 0, patience 60) | 0.59 | 0.52 | 0.27 | 0.58 | 0.17 | 0.13 |

At 10 per 100 every feature-based encoder beats RAPM significantly on all test sets (differences
-15 to -44 squared points), the gains are present at every stint length including long stints, and
aggregated-lineup RMSE falls from 14.24 (RAPM) to 12.5 to 13.3. The two feature-free baselines stay
at RAPM at every scale: a bilinear interaction of player attributes is invisible to models that only
see lineup identity.

The 3-per-100 row shows the optimisation hazard rather than an architectural limit: with dropout
0.2 and patience 30, ED-HNN and AllSet stopped before the synergy head had moved off zero (learned
s.d. 0.00) while DeepSets and HypergraphConv on the same target learned a correlated term. A planted
effect of 3 per 100 explains about 0.1% of stint-level variance, so the loss landscape around the
RAPM initialisation is nearly flat, and whether a run escapes it depends on seed, dropout and
patience. Re-running both at scale 3 with dropout 0 and patience 60 confirms this for ED-HNN (it
now learns a term with s.d. 1.7 and correlation 0.35, in line with the other encoders) but not for
AllSet, whose head stayed at zero again; AllSet is the least reliable of the three hypergraph
encoders at small signal in every planted run.

Even at 10 per 100 the learned term is shrunk (learned s.d. 5 to 8 against planted 10) and
correlation tops out near 0.6: the models recover the direction of a lineup-level interaction but
not its size, which is what one expects when the signal is under 1% of stint variance.

## Checks on the short-stint caveat (`scripts/run_checks.sh`)

**A. Model the situation explicitly.** A separate head c(ctx) on eleven stint-context features
known at the start of the stint (period one-hot, fraction of the period remaining, start-of-period
and last-two-minutes flags, score margin and its absolute value, fraction of the game elapsed) was
added to the decoder, with the same zero initialisation. Fitting RAPM plus this head alone, with no
lineup term, gives:

| model | val wRMSE | test 2 vs RAPM | test 3 vs RAPM |
|---|---|---|---|
| RAPM | 101.363 | 0 | 0 |
| best lineup encoder, no context | 101.340 | -5.5 | -5.3 |
| context only (no lineup term) | 101.061 | -20.6 [-34.6, -6.5] | -30.3 [-42.7, -17.9] |
| ED-HNN + context | 101.049 | -24.8 | -33.9 |
| DeepSets / HypergraphConv / AllSet + context | 101.064 / 101.068 / 101.102 | | |

Situation alone explains about fifteen times more held-out error than any lineup term did. Against
the context-only model, no encoder with a context head is significantly better on any test set
(`model_results_context_vs_ctxonly.md`: ED-HNN -4.2 [-12.3, +4.8] on test 2, -3.6 [-11.8, +4.5] on
unseen lineups, +0.3 on the no-garbage n_s > 2 set; the other three are at or above zero). Once the
model knows the clock and the score, the lineup term has nothing left to add.

**B. Never show the model short stints.** The four encoders were re-fit and early-stopped on
non-garbage stints with n_s >= 3 only (53,561 of 114,262 training stints). Against a RAPM fit on the
same filtered stints they look good (`model_results_n3ng.md`: AllSet -10.3, ED-HNN -4.3 on the
no-garbage n_s > 2 set, both significant), but that RAPM lost half its data and its betas are
noisier; the encoders' player features partly make up for that. Against the full-data RAPM
(`model_results_n3ng_vs_fullrapm.md`) nothing is significant: AllSet -5.2 [-11.3, +0.4] on the
no-garbage n_s > 2 set, the other three +0.8 to +2.2; all four are now significantly *worse* on
stints of at most two possessions, which they never saw. Against the context-only model
(`model_results_n3ng_vs_ctxonly.md`) all four are far worse. Aggregated-lineup RMSE does improve
(AllSet 11.93, DeepSets 11.97 vs RAPM 12.45 on 92 lineups), the one place where a filtered fit beats
the full-data additive model.

**Reading.** Both checks point the same way. The gain over RAPM on real data was situational
inference carried by lineup composition, not lineup chemistry: it disappears when situation is
given to the model directly, and it does not reappear when short stints are removed from training.
The clearest signal found in this project is that stint margins depend strongly on period, clock
and score, which RAPM ignores; a context-aware RAPM is the honest baseline for any future synergy
claim on this target.

## What this means for the write-up

* The real-data result is a small, statistically supported improvement over RAPM that is
  concentrated in one- and two-possession stints, disappears when those and garbage time are
  removed, and disappears again when stint context is modelled explicitly. Report it as
  situational, not as evidence of multi-point lineup chemistry.
* The planted experiments establish the detection threshold: a feature-driven synergy of about 1
  per 100 is at the edge of detectability (correlation 0.3 to 0.4), 10 per 100 is recovered by every
  feature-based encoder. Real synergy, if present, is therefore below a few points per 100 on
  average, which agrees with the variance share of the learned term.
* Hypergraph message passing (ED-HNN, AllSet, HypergraphConv) does not beat DeepSets pooling on
  either the real or the planted targets with these data sizes. The honest architectural finding is
  that the lineup *set* structure matters (feature-based set models beat RAPM and feature-free
  models), not the cross-lineup propagation.
* The headline weighted RMSE cannot move much on this target even for a perfect model: with a
  per-possession margin variance of about 3.5 points squared, an oracle that knew a 3-per-100
  synergy exactly would lower the validation wRMSE from 101.363 to 101.319. Paired squared-error
  differences and aggregated-lineup error are the metrics that can see the effect.

## Lower-noise targets (`scripts/run_targets.sh`)

Items 1 and 2 of the list below were run. Reports: `shot_buckets.md`, `model_results_xpts*.md`,
`model_results_process*.md`.

**Expected-points margin.** Every field-goal attempt is scored at its shot bucket's league make rate
(dunk 0.89, layup 0.57, three bands of two-point jumpers 0.47 / 0.45 / 0.40, threes 0.37, deep threes
0.34; fitted on training stints) times its value, every free throw at 0.78. The stint-level weighted
s.d. of the per-100 margin falls from 102 to 65 and the correlation with the realised margin is 0.51.
Results through the unchanged margin models (`--target data/results/targets.parquet:y_xpts`):

| model | test 2 vs RAPM (squared points) | note |
|---|---|---|
| lineup encoders, no context | -1.5 to -3.0, mostly significant | about 0.05% of RAPM's error; again concentrated in n_s <= 2 |
| factorization machine, lineup ridge | about 0 | |
| context only | -19.9 [-27.5, -12.8] | |
| ED-HNN + context vs context only | +3.7 [+0.3, +7.0] | the lineup term adds noise once situation is known |

Same picture as the realised margin, with narrower intervals.

**Process profile.** One row per stint and side with the offence's per-100 expected points, points,
three-point attempts, free-throw attempts, turnovers, offensive rebounds and assisted field goals,
standardised on training rows; `ProcessModel` = offence + defence player effects per metric (ridge
init, penalty per metric chosen on validation) + a K-output interaction head on the (offence, defence)
lineup embeddings, optional context head. Against the offence/defence ridge:

* The learned interaction term has s.d. 0.00 to 0.05 per 100 on every metric for every encoder, and
  no encoder changes test error by more than a few hundredths of a percent.
* The context head is the only thing that moves: free-throw rate -3.8 to -4.6% (end-of-period and
  trailing-team fouling), assisted field goals -1.2%, offensive rebounds -0.5 to -1.3%, expected points
  -0.1 to -0.5%. With context present, no lineup term beats context-only on any metric.
* Planted interactions worth 10% of the stint-level s.d. (about 3.7 expected points, 2.8 three-point
  attempts or 1.9 turnovers per 100) are recovered by HypergraphConv (correlation 0.43 to 0.68,
  learned s.d. about half the planted) and not by DeepSets or ED-HNN, with or without dropout; at 3%
  nothing is recovered. The process decoder is therefore a weaker detector than the margin decoder
  for two of the three encoders, which is an optimisation property of that model, not of the data.

Relative to its own scale a per-stint process metric is no less noisy than the margin, and the
additive offence/defence model already captures the large differences in how lineups play (who
shoots threes, who turns it over). What is left for an interaction term is small.

**The one result that survives the situational critique.** Aggregating predictions per lineup over
all its 2025-26 possessions (a season no model saw in training; paired bootstrap over lineups):

| expected-points margin, 84 lineups with >= 200 possessions | lineup RMSE | paired difference vs RAPM |
|---|---|---|
| RAPM | 5.29 | 0 |
| ED-HNN | 5.06 | -2.44 [-4.63, -0.27] * |
| AllSet | 5.12 | -1.84 [-3.48, -0.25] * |
| DeepSets | 5.17 | -1.31 [-2.49, +0.01] |
| HypergraphConv | 5.18 | -1.15 [-2.71, +0.46] |
| context only | 5.74 | +4.96 [+2.48, +7.65] * |

The context model is significantly *worse* than RAPM at the lineup level, so this is not situation
leaking through: it is a lineup-level effect of player features beyond additive ratings, about 4% of
lineup RMSE, visible only once a lineup's possessions are pooled. On the realised margin the same
comparison points the same way (ED-HNN 12.19 vs RAPM 12.45) but does not clear zero. This is the
project's positive note; it is one seed and 84 lineups, so it needs the three-seed run before it is
claimed with any confidence.

## Where a positive result is plausible

The limiting factor is the target, not the architecture. Status of the options, roughly in order of
payoff per unit of work:

1. **Process metrics instead of margin.** Run (above). No interaction signal beyond the additive
   offence/defence model; the context head is what matters for free-throw and assist rates.
2. **Expected points instead of realised points.** Run (above). Stint-level results unchanged; the
   lineup-level aggregate is where the encoders show a small, significant edge.
3. **Pair and trio hyperedges** alongside the five-man ones (`--orders 2 3 5`, `scripts/run_multiorder.sh`).
   See the section below.
4. **Spatial profile node features** (shot-distance mix, assisted share) in place of or alongside
   the box-score rates, so complementarity is representable. Not run.
5. **More seasons** (play-by-play exists back to 2015), which lowers the detection floor by about
   the square root of the data ratio. Not run.

## Multi-order hypergraph (`scripts/run_multiorder.sh`)

Every pair (26,533) and trio (98,825) of teammates that share a lineup in a season is a hyperedge next
to the 86,461 lineups; with `--orders 2 3 5` the encoder propagates over that incidence and the own-
lineup synergy is a sum of per-order heads over each side's sub-lineups (the five-man matchup head is
kept); `--edge_id` adds a ridge-penalised scalar per sub-lineup edge. Reports:
`model_results_multiorder*.md`, refreshed `model_results_synthetic_{3,1}.md`.

| real margin, vs RAPM | test 2 | no garbage, n_s > 2 | aggregated lineups |
|---|---|---|---|
| DeepSets | -5.12 [-8.50, -1.15] | -1.60 [-5.20, +2.12] | 12.27 |
| DeepSets + pair/trio heads | -6.53 [-10.09, -2.69] | -3.35 [-6.84, +0.09] | 12.21 |
| ED-HNN | -5.46 [-10.34, -0.34] | +0.57 [-3.87, +5.26] | 12.20 |
| ED-HNN + pair/trio heads | -5.65 [-9.95, -1.29] | -1.33 [-5.53, +2.97] | 12.19 |
| ED-HNN + pair heads + pair scalars | -2.71 [-6.27, +1.05] | -0.30 [-3.68, +3.31] | |
| DeepSets + pair/trio heads + context, vs context only | +4.09 [-5.68, +14.60] | +11.20 [+1.93, +20.71] | |

Sub-lineup orders change nothing on the real margin: the stint-level pattern (gain in n_s <= 2, none
elsewhere) is unchanged, identity-based pair scalars are slightly worse than features alone, and with
context present the multi-order lineup term is again worse than context only. On the planted targets,
where the planted effect is literally a sum of pair terms, the pair head does help ED-HNN leave the
RAPM initialisation (correlation 0.43 at 3 per 100 with significant error gains, where the five-man
head with the same dropout stayed at zero), but DeepSets with pair and trio heads recovers no more
than DeepSets with the five-man head (0.44 vs 0.55 at 3 per 100, 0.41 vs 0.43 at 1 per 100). The
orders with dense data give the optimiser an easier path; they do not raise the detection floor.

## Not done

* ~~Only one seed and one configuration per encoder were run.~~ Done on 2026-12-10: see "Update" at the top
  and `model_results_seeds.md` (`model_results.md` now lists every grid configuration and seed).
* Per-lineup synergy rankings for the 2025-26 season can be read off `preds_*.parquet` (`synergy`
  column) for a qualitative check against known good and bad lineups.
