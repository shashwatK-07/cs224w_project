#!/bin/sh
# Three-seed follow-up (reports/model_summary.md, "Not done").
#  A. real margin: seed-aggregate the best configs of `run_models.py --seeds 0 1 2`  -> model_results_seeds.md
#  B. expected-points margin: the quick configs of run_targets.sh at seeds 0, 1, 2, plus context only,
#     to test the lineup-level result ("The one result that survives the situational critique")
#                                                                                   -> model_results_seeds_xpts.md
# Run after scripts/run_models.py. Set PYTHON to the venv interpreter if `python` is not it.
set -e
PY=${PYTHON:-python}
cd "$(dirname "$0")/../src"
# --- A
$PY -W ignore -m synergy.seeds --out model_results_seeds.md > /dev/null
# --- B
[ -f ../data/results/targets.parquet ] || $PY -W ignore -m synergy.process > /dev/null
T=data/results/targets.parquet:y_xpts
for seed in 0 1 2; do
  for enc in deepsets edhnn allset hgconv; do
    d=1; [ $enc = deepsets ] && d=0
    [ -f ../data/results/preds_${enc}_d${d}_w64_p0.2_s${seed}_y_xpts.parquet ] ||
      $PY -W ignore -m synergy.train --model $enc --depth $d --width 64 --dropout 0.2 --seed $seed --quiet --target $T
  done
  [ -f ../data/results/preds_ctxonly_w64_p0.2_s${seed}_y_xpts.parquet ] ||
    $PY -W ignore -m synergy.train --no_lineup --context --width 64 --dropout 0.2 --seed $seed --quiet --target $T
done
$PY -W ignore -m synergy.seeds --target $T \
  --runs deepsets_d0_w64_p0.2 edhnn_d1_w64_p0.2 allset_d1_w64_p0.2 hgconv_d1_w64_p0.2 ctxonly_w64_p0.2 \
  --out model_results_seeds_xpts.md > /dev/null
echo SEEDS_DONE
