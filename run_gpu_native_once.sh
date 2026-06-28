#!/usr/bin/env bash
set -euo pipefail

cd ~/prime-repro

OUT=gpu_baseline/gpu_native_once.csv
echo "model,seq_len,vocab_size,hidden_dim,avg_kernel_ms" > "$OUT"

tail -n +2 ramulator2.1/results/fig8_model_configs.csv | while IFS=, read -r model repo vocab hidden status; do
  if [[ -z "$vocab" || -z "$hidden" ]]; then
    echo "[SKIP] $model missing vocab/hidden"
    continue
  fi

  for L in 128 512 1024 2048; do
    echo "===== native GPU model=$model seq_len=$L ====="

    log=gpu_baseline/tmp_${model}_${L}.log
    safe_log=$(echo "$log" | tr '/ ' '__')

    gpu_baseline/embedding_lookup_fp16 \
      --vocab-size "$vocab" \
      --hidden-dim "$hidden" \
      --seq-len "$L" \
      --seed 0 \
      --iters 20 | tee "$safe_log"

    ms=$(grep "avg kernel ms" "$safe_log" | awk '{print $4}')

    echo "$model,$L,$vocab,$hidden,$ms" >> "$OUT"
  done
done

cat "$OUT"
