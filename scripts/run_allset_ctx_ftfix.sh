#!/bin/sh
# Tuned AllSet (d1 w32 p0.2) with and without a context head, and context only, at three seeds, corrected tables.
# Requires stints.deadball_rebound_keeps_trip: true in config.yaml (it rebuilds the tables first, so run it in
# a separate checkout to keep the default tables). Reports -> reports/model_results_seeds_allset_w32*.md;
# the committed copies are in reports/ftfix/.
set -e
grep -q "deadball_rebound_keeps_trip: true" "$(dirname "$0")/../config.yaml" ||
  { echo "set stints.deadball_rebound_keeps_trip: true first"; exit 1; }
PY=${PYTHON:-python}
cd "$(dirname "$0")/../src"
for m in "build --workers 8" splits features validate rapm hypergraph; do $PY -W ignore -m synergy.$m > /dev/null; done
echo PIPELINE_DONE
lane() {  # seed
  s=$1
  $PY -W ignore -m synergy.train --no_lineup --context --width 64 --dropout 0.2 --seed $s --quiet
  $PY -W ignore -m synergy.train --model allset --depth 1 --width 32 --dropout 0.2 --seed $s --quiet
  $PY -W ignore -m synergy.train --model allset --depth 1 --width 32 --dropout 0.2 --seed $s --quiet --context
}
lane 0 & lane 1 & wait
lane 2
echo FITS_DONE
$PY -W ignore -m synergy.seeds --runs allset_d1_w32_p0.2 ctxonly_w64_p0.2 --out model_results_seeds_allset_w32.md > /dev/null
$PY -W ignore -m synergy.seeds --runs allset_d1_w32_p0.2 --tag _ctx --baseline ctxonly_w64_p0.2 --out model_results_seeds_allset_w32_ctx_vs_ctxonly.md > /dev/null
$PY -W ignore -m synergy.seeds --runs allset_d1_w32_p0.2 --baseline ctxonly_w64_p0.2 --out model_results_seeds_allset_w32_noctx_vs_ctxonly.md > /dev/null
echo ALLSET_DONE
