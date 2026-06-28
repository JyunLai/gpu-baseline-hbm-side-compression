#!/usr/bin/env bash
set -euo pipefail

ROOT=$HOME/prime-repro
OUT=$ROOT/gpu_baseline/accelsim_realram_smol135m_ch8.csv

MODEL=SmolLM2-135M
VOCAB=49152
HIDDEN=576
SEED=0

echo "model,seq_len,seed,vocab_size,hidden_dim,gpu_cycles,gpu_insn" > "$OUT"

for L in 128 512 1024 2048; do
  echo "===== real Ramulator coupling: $MODEL seq=$L =====" >&2

  TRACE=$ROOT/gpu_baseline/accelsim_memtrace_realram_smol135m_seq${L}.csv
  rm -f "$TRACE"

  row=$(
    ACCELSIM_USE_RAMULATOR=1 \
    ACCELSIM_RAMULATOR_LIB=$ROOT/ramulator2.1/accelsim_bridge/build/libprime_ramulator_bridge.so \
    ACCELSIM_RAMULATOR_CONFIG=$ROOT/ramulator2.1/configs/accelsim_bridge_hbm2_ch8.yaml \
    ACCELSIM_MEM_TRACE=$TRACE \
    bash $ROOT/gpu_baseline/run_accelsim_one.sh \
      "$MODEL" "$VOCAB" "$HIDDEN" "$L" "$SEED"
  )

  echo "$row" | tee -a "$OUT"

  if [[ ! -f "$TRACE" ]]; then
    echo "[ERROR] missing trace: $TRACE" >&2
    exit 1
  fi

  wc -l "$TRACE" >&2
done

cat "$OUT"
