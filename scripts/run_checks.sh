#!/bin/sh
# Two checks on the short-stint caveat (reports/model_summary.md):
#  A. explicit stint context (period, clock, score margin) as an additive head; does the lineup term
#     still add anything once situation is modelled?  -> model_results_context*.md
#  B. fit and select only on non-garbage stints with n_s >= 3; does any gain over RAPM survive on
#     those stints when short ones are never seen in training?  -> model_results_n3ng.md
set -e
cd "$(dirname "$0")/../src"
run_enc() { # enc depth extra-args...
  enc=$1; d=$2; shift 2
  python -W ignore -m synergy.train --model $enc --depth $d --width 64 --dropout 0.2 --seed 0 --quiet "$@"
}
# A
python -W ignore -m synergy.train --no_lineup --context --width 64 --dropout 0.2 --seed 0 --quiet
for enc in deepsets edhnn allset hgconv; do d=1; [ $enc = deepsets ] && d=0; run_enc $enc $d --context; done
python -W ignore -m synergy.evaluate --include ctxonly _ctx deepsets_d0_w64_p0.2_s0 edhnn_d1_w64_p0.2_s0 allset_d1_w64_p0.2_s0 hgconv_d1_w64_p0.2_s0 --out model_results_context.md
python -W ignore -m synergy.evaluate --include _ctx --baseline ctxonly_w64_p0.2_s0 --out model_results_context_vs_ctxonly.md
# B
for enc in deepsets edhnn allset hgconv; do d=1; [ $enc = deepsets ] && d=0; run_enc $enc $d --min_poss 3 --no_garbage; done
python -W ignore -m synergy.evaluate --include _n3_ng --train_min_poss 3 --train_no_garbage --out model_results_n3ng.md
echo CHECKS_DONE
