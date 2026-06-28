#!/usr/bin/env bash
set -euo pipefail

ROOT=$HOME/prime-repro
OUT_DIR=$ROOT/gpu_baseline/memtraces
mkdir -p "$OUT_DIR"

MODEL=SmolLM2-135M
VOCAB=49152
HIDDEN=576
SEED=0

for L in 128 512 1024 2048; do
  TRACE=$OUT_DIR/accelsim_memtrace_smol135m_seq${L}.csv

  echo "===== memory trace: $MODEL seq=$L =====" >&2
  rm -f "$TRACE"

  ACCELSIM_MEM_TRACE="$TRACE" \
  bash "$ROOT/gpu_baseline/run_accelsim_one.sh" \
    "$MODEL" "$VOCAB" "$HIDDEN" "$L" "$SEED" \
    | tee "$OUT_DIR/accelsim_memtrace_smol135m_seq${L}.row.csv"

  if [[ ! -f "$TRACE" ]]; then
    echo "[ERROR] trace not generated: $TRACE" >&2
    exit 1
  fi

  echo "[OK] wrote $TRACE" >&2
  wc -l "$TRACE" >&2
done
