#!/bin/sh
# Lower-noise targets (reports/model_summary.md, "Where a positive result is plausible", items 1 and 2).
#  A. expected-points margin y_xpts through the existing margin models  -> model_results_xpts*.md
#  B. per-100 process profile through the offence/defence process model -> model_results_process*.md
set -e
cd "$(dirname "$0")/../src"
python -W ignore -m synergy.process > /dev/null
T=data/results/targets.parquet:y_xpts
enc_depth() { if [ "$1" = deepsets ]; then echo 0; else echo 1; fi; }
# --- A
python -W ignore -m synergy.lineup_ridge --target $T
python -W ignore -m synergy.train --model fm --k 8 --quiet --target $T --name fm_k8
for enc in deepsets edhnn allset hgconv; do
  python -W ignore -m synergy.train --model $enc --depth $(enc_depth $enc) --width 64 --dropout 0.2 --seed 0 --quiet --target $T
done
python -W ignore -m synergy.train --no_lineup --context --width 64 --dropout 0.2 --seed 0 --quiet --target $T
for enc in deepsets edhnn; do
  python -W ignore -m synergy.train --model $enc --depth $(enc_depth $enc) --width 64 --dropout 0.2 --seed 0 --quiet --context --target $T
done
python -W ignore -m synergy.evaluate --target $T --out model_results_xpts.md > /dev/null
python -W ignore -m synergy.evaluate --target $T --include _ctx --baseline ctxonly_w64_p0.2_s0_y_xpts --out model_results_xpts_vs_ctxonly.md > /dev/null
# --- B
for enc in deepsets edhnn allset hgconv; do
  python -W ignore -m synergy.train_process --model $enc --depth $(enc_depth $enc) --width 64 --dropout 0.2 --seed 0 --quiet
done
python -W ignore -m synergy.train_process --no_lineup --context --width 64 --dropout 0.2 --seed 0 --quiet
for enc in deepsets edhnn; do
  python -W ignore -m synergy.train_process --model $enc --depth $(enc_depth $enc) --width 64 --dropout 0.2 --seed 0 --quiet --context
done
python -W ignore -m synergy.evaluate_process --out model_results_process.md > /dev/null
python -W ignore -m synergy.evaluate_process --include _ctx --baseline ctxonly_w64_p0.2_s0 --out model_results_process_vs_ctxonly.md > /dev/null
python -W ignore -m synergy.synthetic_process --fracs 0.03 0.1
for frac in 0.1 0.03; do
  for enc in deepsets edhnn hgconv; do
    python -W ignore -m synergy.train_process --model $enc --depth $(enc_depth $enc) --width 64 --dropout 0.2 --seed 0 --quiet --target data/results/synthetic_process.pt:$frac
  done
  python -W ignore -m synergy.evaluate_process --target data/results/synthetic_process.pt:$frac --out model_results_process_syn$frac.md > /dev/null
done
echo TARGETS_DONE
