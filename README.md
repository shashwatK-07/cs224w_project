# NBA lineup synergy (CS224W)

Predicting stint margins from two opposing five-player lineups: RAPM baseline, hypergraph encoders
(ED-HNN, AllSet, HypergraphConv) and DeepSets over player-season node features.
Results and their reading are in [reports/model_summary.md](reports/model_summary.md); data checks in
[reports/data_fixes.md](reports/data_fixes.md) and [reports/validation_summary.md](reports/validation_summary.md).
All processing rules live in [config.yaml](config.yaml).

## Setup

```bash
py -3.14 -m venv .venv            # any CPython >= 3.10 (not the MSYS2 build)
.venv/Scripts/python -m pip install -e ".[dev]"
```

The raw API cache (`data/raw/`, about 6,150 games of PlayByPlayV3, GameRotation, BoxScoreTraditionalV3,
LeagueGameLog, PlayerIndex) is shared as `cs224w_data_raw.zip`; unzip it so that `data/raw/PlayByPlayV3/`
exists, or point `raw_dir` in `config.yaml` at it. The prior-season player tables used for node features
are fetched once:

```bash
python scripts/fetch_player_stats.py --raw data/raw
```

## Pipeline

Run from `src/` (or after `pip install -e .`). Each step is a module CLI and can be re-run alone.

```bash
python -m synergy.build          # stints, games, team-games for every cached game (~2 min, 8 workers)
python -m synergy.splits         # n_s > 0, train / val / test_games / test_season, unseen-lineup flags
python -m synergy.features       # 2,867 player-season nodes, 26 prior-season features
python -m synergy.validate       # -> reports/validation_summary.md
python -m synergy.rapm           # RAPM baseline, lambda chosen on validation
python -m synergy.hypergraph     # -> data/processed/hypergraph.pt

python scripts/run_models.py --quick                         # one config per encoder, seed 0 (~20 min)
python scripts/run_models.py --seeds 0 1 2 --skip-synthetic  # full grid, three seeds (~2 h CPU)
sh scripts/run_seeds.sh                                      # seed-aggregated reports (real and xPts targets)
sh scripts/run_checks.sh                                     # context head and n_s >= 3 checks
sh scripts/run_targets.sh                                    # expected-points and process targets
sh scripts/run_multiorder.sh                                 # pair / trio hyperedges

python -m pytest                                             # stint and possession rules
```

| Output | Contents |
| --- | --- |
| `data/processed/stints.parquet` | One row per stint (zero-possession stints kept, flagged) |
| `data/processed/stints_model.parquet` | Modelling stints with `split`, `*_unseen`, `garbage_time` |
| `data/processed/nodes.parquet` | One row per player-season; raw `f_*` and z-scored `z_*` features |
| `data/processed/hypergraph.pt` | Node features, lineup hyperedges, per-stint edge and player indices |
| `data/processed/build_notes.txt` | Every lineup decision that departed from GameRotation |
| `data/results/preds_<run>.parquet` | Per-stint `y_hat` and `synergy` for every trained run |
| `reports/model_results*.md` | Evaluation against RAPM (`evaluate.py`, `seeds.py`) |

## Modules

- [build.py](src/synergy/build.py), [stints.py](src/synergy/stints.py), [lineups.py](src/synergy/lineups.py),
  [clock.py](src/synergy/clock.py), [io.py](src/synergy/io.py): play-by-play + GameRotation into stints and
  possessions; starters from play-by-play first, name resolution for substitutions.
- [validate.py](src/synergy/validate.py): five-player, final-score and possession checks.
- [splits.py](src/synergy/splits.py), [features.py](src/synergy/features.py): game-level splits (seed 224), node features.
- [rapm.py](src/synergy/rapm.py), [lineup_ridge.py](src/synergy/lineup_ridge.py): ridge baselines.
- [hypergraph.py](src/synergy/hypergraph.py), [models.py](src/synergy/models.py), [train.py](src/synergy/train.py):
  encoders and the RAPM-initialised margin decoder.
- [evaluate.py](src/synergy/evaluate.py), [seeds.py](src/synergy/seeds.py): paired game-bootstrap comparisons
  against RAPM; seed aggregation and lineup-level bootstrap.
- [synthetic.py](src/synergy/synthetic.py), [process.py](src/synergy/process.py) and the `*_process.py` modules:
  planted-synergy targets, expected-points and process targets.

- [fetch.py](src/synergy/fetch.py), [config.py](src/synergy/config.py): the original rate-limited scraper that
  filled `data/raw/` (reads the `paths` / `fetch` keys of `config.yaml`).

Legacy, broken by the rebuilt `stints.py` (it no longer has `parse_game`): `build_stints.py` and
`scripts/milestone_stats.py`, the milestone-era pipeline. Kept for reference; delete or port if needed.
