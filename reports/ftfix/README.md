# Results on the corrected stint tables (`deadball_rebound_keeps_trip: true`)

Everything else in `reports/` is built with the rule the project used until 2026-12-10, under which the
dead-ball team "rebound" logged after a missed non-final free throw closed the free-throw trip. A substitution
logged after that rebound was then applied before the last free throw, so the last free throw and the
possession were credited to the incoming lineup. About 1.7 trips per game follow that pattern (measured on 600
games), roughly 10,000 over the five seasons. The rule is now a switch in `config.yaml`
(`stints.deadball_rebound_keeps_trip`); the tests in `tests/test_build_game.py` cover both settings.

These reports were produced with the switch on. All runs use the quick configurations (depth 1, width 64,
dropout 0.2; DeepSets depth 0), not the grid-selected ones.

| file | contents |
|---|---|
| `validation_summary.md` | pipeline checks; 184,381 stints (vs 184,784), 19% fewer zero-possession stints |
| `model_results_quick_s0.md` | `run_models.py --quick`, seed 0: every model vs RAPM |
| `model_results_seeds.md` | the four encoders at seeds 0, 1, 2 vs RAPM (`synergy.seeds`) |
| `model_results_seeds_ctxonly.md` | context-only model (RAPM + situation head) at three seeds vs RAPM |
| `model_results_seeds_ctx_vs_ctxonly.md` | encoders with a context head vs the context-only ensemble (check A, seeded) |
| `model_results_seeds_noctx_vs_ctxonly.md` | encoders without context vs the context-only ensemble |

To regenerate: set the switch to `true`, rebuild (`synergy.build`, `splits`, `features`, `validate`, `rapm`,
`hypergraph`), then `python scripts/run_models.py --quick --seeds 0 1 2 --skip-synthetic` and the `synergy.seeds`
calls listed in `src/synergy/seeds.py`. The reading is in `../model_summary.md`, "Update: three seeds and a
stint-building fix".
