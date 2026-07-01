#!/usr/bin/env bash
set -u

ROOT="$HOME/prime-repro"
GPU_BASELINE="$ROOT/gpu_baseline"
RAMULATOR="$ROOT/ramulator2.1"

CONFIG_CSV="${CONFIG_CSV:-$RAMULATOR/results/fig8_model_configs.csv}"
OUTDIR="${OUTDIR:-$GPU_BASELINE/full_sweep_hbm_side_comp_v1}"
RAW="$OUTDIR/fig8_hbm_side_comp_v1_raw.csv"
FAILED="$OUTDIR/fig8_hbm_side_comp_v1_failed.csv"
LOGDIR="$OUTDIR/debug_logs"

BRIDGE_LIB="$RAMULATOR/accelsim_bridge/build/libprime_ramulator_bridge.so"
HBM2_CONFIG="${HBM2_CONFIG:-$RAMULATOR/configs/accelsim_bridge_hbm2_ch16.yaml}"

SEEDS="${SEEDS:-0}"
SEQS="${SEQS:-128 512 1024 2048}"

mkdir -p "$OUTDIR" "$LOGDIR"

if [ ! -f "$RAW" ]; then
  echo "mode,model,seq_len,seed,vocab_size,hidden_dim,gpu_cycles,gpu_insn" > "$RAW"
fi

if [ ! -f "$FAILED" ]; then
  echo "mode,model,seq_len,seed,vocab_size,hidden_dim,status,log" > "$FAILED"
fi

if [ ! -f "$CONFIG_CSV" ]; then
  echo "[ERROR] missing config csv: $CONFIG_CSV" >&2
  exit 1
fi

if [ ! -f "$BRIDGE_LIB" ]; then
  echo "[ERROR] missing bridge lib: $BRIDGE_LIB" >&2
  exit 1
fi

if [ ! -f "$HBM2_CONFIG" ]; then
  echo "[ERROR] missing HBM2 config: $HBM2_CONFIG" >&2
  exit 1
fi

run_one() {
  local model="$1"
  local vocab="$2"
  local hidden="$3"
  local seq="$4"
  local seed="$5"

  local safe_model
  safe_model=$(echo "$model" | sed 's/[^A-Za-z0-9_]/_/g')

  local log="$LOGDIR/hbm_side_comp_${safe_model}_seq${seq}_seed${seed}.log"
  local trace="$OUTDIR/memtrace_hbm_side_comp_${safe_model}_seq${seq}_seed${seed}.csv"

  echo "[RUN] mode=hbm_side_comp model=$model seq=$seq seed=$seed"

  set +e
  ACCELSIM_USE_RAMULATOR=1 \
  ACCELSIM_IGNORE_DRAM_CREDIT=1 \
  ACCELSIM_RAMULATOR_QUEUE_SIZE=1048576 \
  ACCELSIM_RAMULATOR_RETURN_BUDGET=1 \
  ACCELSIM_HBM_SIDE_COMP_MODE=1 \
  ACCELSIM_HBM_COMP_LOGICAL_CHUNK_BYTES=128 \
  ACCELSIM_HBM_COMP_COMPRESSED_BYTES=96 \
  ACCELSIM_HBM_COMP_DECOMP_LATENCY=3 \
  ACCELSIM_HBM_COMP_MAPPING_LATENCY=0 \
  ACCELSIM_RAMULATOR_LIB="$BRIDGE_LIB" \
  ACCELSIM_RAMULATOR_CONFIG="$HBM2_CONFIG" \
  ACCELSIM_MEM_TRACE="$trace" \
  bash "$GPU_BASELINE/run_accelsim_one.sh" "$model" "$vocab" "$hidden" "$seq" "$seed" \
    > "$log" 2>&1
  local rc=$?
  set -e

  if [ "$rc" -ne 0 ]; then
    echo "hbm_side_comp,$model,$seq,$seed,$vocab,$hidden,rc_${rc},$log" >> "$FAILED"
    echo "[FAIL] rc=$rc log=$log"
    return
  fi

  local row
  row=$(awk -F, -v m="$model" '$1 == m {print $0}' "$log" | tail -1)

  if [ -z "$row" ]; then
    echo "hbm_side_comp,$model,$seq,$seed,$vocab,$hidden,no_result_row,$log" >> "$FAILED"
    echo "[FAIL] no result row log=$log"
    return
  fi

  echo "hbm_side_comp,$row" >> "$RAW"
  echo "[OK] hbm_side_comp,$row"
}

tail -n +2 "$CONFIG_CSV" | while IFS=, read -r model repo vocab hidden status; do
  if [ -z "$model" ]; then
    continue
  fi

  for seed in $SEEDS; do
    for seq in $SEQS; do
      run_one "$model" "$vocab" "$hidden" "$seq" "$seed"
    done
  done
done
