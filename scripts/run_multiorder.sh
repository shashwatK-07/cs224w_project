#!/bin/sh
# Multi-order hypergraph: pair and trio hyperedges with their own synergy heads (reports/model_summary.md item 3).
# Waits for scripts/run_targets.sh to finish if it is still running (shared CPU).
set -e
cd "$(dirname "$0")/../src"
LOG=../data/results/run_targets.log
while [ -f "$LOG" ] && ! grep -q TARGETS_DONE "$LOG"; do sleep 60; done
S3=data/results/synthetic.parquet:y_syn_3
S1=data/results/synthetic.parquet:y_syn_1
run() { python -W ignore -m synergy.train --width 64 --dropout 0.2 --seed 0 --quiet "$@"; }
# real target
run --model deepsets --depth 0 --orders 2 3 5
run --model edhnn --depth 1 --orders 2 3 5
run --model edhnn --depth 1 --orders 2 --edge_id
run --model deepsets --depth 0 --orders 2 3 5 --context
python -W ignore -m synergy.evaluate --include _o2 deepsets_d0_w64_p0.2_s0 edhnn_d1_w64_p0.2_s0 --exclude tune _ctx _n3 --out model_results_multiorder.md > /dev/null
python -W ignore -m synergy.evaluate --include _o235_ctx --baseline ctxonly_w64_p0.2_s0 --out model_results_multiorder_vs_ctxonly.md > /dev/null
# planted targets: the planted effect is a sum of pair terms, so the pair order should recover it best
run --model deepsets --depth 0 --orders 2 3 5 --target $S3
run --model edhnn --depth 1 --orders 2 --target $S3
run --model deepsets --depth 0 --orders 2 3 5 --target $S1
python -W ignore -m synergy.evaluate --target $S3 --planted s_planted_3 --out model_results_synthetic_3.md > /dev/null
python -W ignore -m synergy.evaluate --target $S1 --planted s_planted_1 --out model_results_synthetic_1.md > /dev/null
echo MULTIORDER_DONE
