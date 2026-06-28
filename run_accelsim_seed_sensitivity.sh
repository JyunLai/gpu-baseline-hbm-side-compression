#!/usr/bin/env bash
set -euo pipefail

cd ~/prime-repro

OUT=gpu_baseline/accelsim_seed_sensitivity_subset.csv
mkdir -p gpu_baseline

echo "model,seq_len,seed,vocab_size,hidden_dim,gpu_cycles,gpu_insn" > "$OUT"

run_one() {
  local model="$1"
  local vocab="$2"
  local hidden="$3"
  local seq="$4"
  local seed="$5"

  echo "===== model=$model seq_len=$seq seed=$seed =====" >&2

  ./gpu_baseline/run_accelsim_one.sh \
    "$model" "$vocab" "$hidden" "$seq" "$seed" \
    >> "$OUT"
}

for seed in 0 1 2 3 4; do
  for seq in 128 2048; do
    run_one "SmolLM2-135M" 49152 576 "$seq" "$seed"
    run_one "Qwen2.5-0.5B" 151936 896 "$seq" "$seed"
    run_one "Phi-4-mini" 200064 3072 "$seq" "$seed"
  done
done

echo "Wrote $OUT"
wc -l "$OUT"
