#!/usr/bin/env bash
set -euo pipefail

ROOT=$HOME/prime-repro
CONFIG=$ROOT/ramulator2.1/results/fig8_model_configs.csv
OUT=$ROOT/gpu_baseline/accelsim_fig8_sm86_once.csv
SEED=${SEED:-0}

if [[ ! -f "$CONFIG" ]]; then
  echo "[ERROR] Missing config: $CONFIG" >&2
  exit 1
fi

if [[ ! -f "$OUT" ]]; then
  echo "model,seq_len,seed,vocab_size,hidden_dim,gpu_cycles,gpu_insn" > "$OUT"
fi

tail -n +2 "$CONFIG" | while IFS=, read -r model repo vocab hidden status; do
  if [[ -z "$model" || -z "$vocab" || -z "$hidden" ]]; then
    echo "[SKIP] malformed row: $model,$repo,$vocab,$hidden,$status" >&2
    continue
  fi

  for L in 128 512 1024 2048; do
    if awk -F, -v m="$model" -v l="$L" -v s="$SEED" \
      'NR>1 && $1==m && $2==l && $3==s {found=1} END{exit !found}' "$OUT"; then
      echo "[SKIP] already done: model=$model seq_len=$L seed=$SEED" >&2
      continue
    fi

    echo "===== Accel-Sim SM86 model=$model seq_len=$L seed=$SEED =====" >&2

    row=$("$ROOT/gpu_baseline/run_accelsim_one.sh" \
      "$model" "$vocab" "$hidden" "$L" "$SEED")

    echo "$row" | tee -a "$OUT"
  done
done

echo "[DONE] wrote $OUT" >&2
cat "$OUT"
