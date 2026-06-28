#!/usr/bin/env bash
set -euo pipefail

ROOT=$HOME/prime-repro
CFG=$ROOT/ramulator2.1/results/fig8_model_configs.csv

OUTDIR=$ROOT/gpu_baseline/full_sweep_all_modes_ignore_credit
LOGDIR=$OUTDIR/logs
TRACEDIR=$OUTDIR/memtraces

mkdir -p "$OUTDIR" "$LOGDIR" "$TRACEDIR"

SEQS_STR="${SEQS:-128 512 1024 2048}"
SEEDS_STR="${SEEDS:-0 1 2 3 4 5 6 7 8 9}"
MODES_STR="${MODES:-original hbm2 prime_v1 prime_direct}"

HBM2_CONFIG=$ROOT/ramulator2.1/configs/accelsim_bridge_hbm2_ch16.yaml
PRIME_DIRECT_CONFIG=$ROOT/ramulator2.1/configs/accelsim_prime_direct_hbm2_ch8.yaml
BRIDGE_LIB=$ROOT/ramulator2.1/accelsim_bridge/build/libprime_ramulator_bridge.so

RAW=$OUTDIR/fig8_all_modes_full_raw.csv
FAILED=$OUTDIR/fig8_all_modes_full_failed.csv

if [[ ! -f "$RAW" ]]; then
  echo "mode,model,seq_len,seed,vocab_size,hidden_dim,gpu_cycles,gpu_insn" > "$RAW"
fi

if [[ ! -f "$FAILED" ]]; then
  echo "mode,model,seq_len,seed,vocab_size,hidden_dim,status,log" > "$FAILED"
fi

safe_name() {
  echo "$1" | tr -cs 'A-Za-z0-9_' '_'
}

already_done() {
  local mode="$1"
  local model="$2"
  local seq="$3"
  local seed="$4"
  awk -F, -v mode="$mode" -v model="$model" -v seq="$seq" -v seed="$seed" '
    NR > 1 && $1 == mode && $2 == model && $3 == seq && $4 == seed { found=1 }
    END { exit found ? 0 : 1 }
  ' "$RAW"
}

run_one() {
  local mode="$1"
  local model="$2"
  local vocab="$3"
  local hidden="$4"
  local seq="$5"
  local seed="$6"

  local safe
  safe=$(safe_name "${model}")

  local log="$LOGDIR/${mode}_${safe}_seq${seq}_seed${seed}.log"
  local trace="$TRACEDIR/${mode}_${safe}_seq${seq}_seed${seed}.csv"

  if already_done "$mode" "$model" "$seq" "$seed"; then
    echo "[SKIP] $mode $model seq=$seq seed=$seed"
    return 0
  fi

  echo "===== RUN mode=$mode model=$model seq=$seq seed=$seed ====="

  rm -f "$trace"

  if [[ "$mode" == "original" ]]; then
    env \
      bash "$ROOT/gpu_baseline/run_accelsim_one.sh" \
        "$model" "$vocab" "$hidden" "$seq" "$seed" \
        > "$log" 2>&1

  elif [[ "$mode" == "hbm2" ]]; then
    env \
      ACCELSIM_USE_RAMULATOR=1 \
ACCELSIM_IGNORE_DRAM_CREDIT=1 \
      ACCELSIM_RAMULATOR_LIB="$BRIDGE_LIB" \
      ACCELSIM_RAMULATOR_CONFIG="$HBM2_CONFIG" \
      ACCELSIM_MEM_TRACE="$trace" \
      bash "$ROOT/gpu_baseline/run_accelsim_one.sh" \
        "$model" "$vocab" "$hidden" "$seq" "$seed" \
        > "$log" 2>&1

  elif [[ "$mode" == "prime_v1" ]]; then
    env \
      ACCELSIM_USE_RAMULATOR=1 \
ACCELSIM_IGNORE_DRAM_CREDIT=1 \
      ACCELSIM_RAMULATOR_PRIME_MODE=1 \
      ACCELSIM_PRIME_DECOMP_LATENCY=3 \
      ACCELSIM_PRIME_WB_LATENCY=4 \
      ACCELSIM_RAMULATOR_LIB="$BRIDGE_LIB" \
      ACCELSIM_RAMULATOR_CONFIG="$HBM2_CONFIG" \
      ACCELSIM_MEM_TRACE="$trace" \
      bash "$ROOT/gpu_baseline/run_accelsim_one.sh" \
        "$model" "$vocab" "$hidden" "$seq" "$seed" \
        > "$log" 2>&1

  elif [[ "$mode" == "prime_direct" ]]; then
    env \
      ACCELSIM_USE_RAMULATOR=1 \
ACCELSIM_IGNORE_DRAM_CREDIT=1 \
      ACCELSIM_RAMULATOR_PRIME_DIRECT=1 \
      ACCELSIM_PRIME_DECOMP_LATENCY=3 \
      ACCELSIM_PRIME_WB_LATENCY=4 \
      ACCELSIM_PRIME_DIRECT_CHANNELS=8 \
      PRIME_WB_TIMING_MODE=device \
      ACCELSIM_RAMULATOR_LIB="$BRIDGE_LIB" \
      ACCELSIM_RAMULATOR_CONFIG="$PRIME_DIRECT_CONFIG" \
      ACCELSIM_MEM_TRACE="$trace" \
      bash "$ROOT/gpu_baseline/run_accelsim_one.sh" \
        "$model" "$vocab" "$hidden" "$seq" "$seed" \
        > "$log" 2>&1

  else
    echo "[ERROR] unknown mode=$mode"
    echo "$mode,$model,$seq,$seed,$vocab,$hidden,unknown_mode,$log" >> "$FAILED"
    return 1
  fi

  local row
  row=$(grep "^${model}," "$log" | tail -1 || true)

  if [[ -z "$row" ]]; then
    echo "[FAIL] no CSV result row: mode=$mode model=$model seq=$seq seed=$seed"
    echo "$mode,$model,$seq,$seed,$vocab,$hidden,no_result_row,$log" >> "$FAILED"
    return 1
  fi

  local got_model got_seq got_seed got_vocab got_hidden got_cycles got_insn
  IFS=',' read -r got_model got_seq got_seed got_vocab got_hidden got_cycles got_insn <<< "$row"

  if [[ "$got_insn" == "" || "$got_cycles" == "" ]]; then
    echo "[FAIL] malformed result row: $row"
    echo "$mode,$model,$seq,$seed,$vocab,$hidden,malformed_row,$log" >> "$FAILED"
    return 1
  fi

  echo "$mode,$row" >> "$RAW"

  echo "[OK] $mode $model seq=$seq seed=$seed cycles=$got_cycles insn=$got_insn"

  if [[ "$mode" != "original" ]]; then
    if [[ ! -f "$trace" ]]; then
      echo "[WARN] missing memtrace: $trace"
    else
      wc -l "$trace"
    fi
  fi
}

tail -n +2 "$CFG" | while IFS=',' read -r model repo vocab hidden status; do
  for mode in $MODES_STR; do
    for seq in $SEQS_STR; do
      for seed in $SEEDS_STR; do
        run_one "$mode" "$model" "$vocab" "$hidden" "$seq" "$seed" || true
      done
    done
  done
done

echo "===== DONE ====="
echo "RAW:    $RAW"
echo "FAILED: $FAILED"
wc -l "$RAW" "$FAILED"
