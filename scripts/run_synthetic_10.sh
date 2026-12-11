#!/bin/sh
# Larger planted effect (10 points per 100) to locate the detection threshold of each architecture.
set -e
cd "$(dirname "$0")/../src"
T=data/results/synthetic.parquet:y_syn_10
python -W ignore -m synergy.synthetic --scales 3 1 10
python -W ignore -m synergy.lineup_ridge --target $T
python -W ignore -m synergy.train --model fm --k 8 --quiet --target $T --name fm_k8
for enc in deepsets edhnn allset hgconv; do
  d=1; [ "$enc" = deepsets ] && d=0
  python -W ignore -m synergy.train --model $enc --depth $d --width 64 --dropout 0 --patience 60 --seed 0 --quiet --target $T
done
python -W ignore -m synergy.evaluate --target $T --planted s_planted_10 --out model_results_synthetic_10.md
python -W ignore -m synergy.evaluate --out model_results.md
echo SUITE_DONE
