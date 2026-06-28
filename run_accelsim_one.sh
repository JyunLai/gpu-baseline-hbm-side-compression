#!/usr/bin/env bash
set -euo pipefail

# Usage:
#   ./gpu_baseline/run_accelsim_one.sh MODEL_NAME VOCAB_SIZE HIDDEN_DIM SEQ_LEN [SEED]
#
# Example:
#   ./gpu_baseline/run_accelsim_one.sh SmolLM2-135M 49152 576 128 0

MODEL_NAME=$1
VOCAB_SIZE=$2
HIDDEN_DIM=$3
SEQ_LEN=$4
SEED=${5:-0}

SAFE_MODEL=$(echo "$MODEL_NAME" | sed 's/[^A-Za-z0-9_]/_/g')

ROOT=$HOME/prime-repro
ACCELSIM=$ROOT/accelsim

TRACE_ROOT=$ROOT/traces/${SAFE_MODEL}_seq${SEQ_LEN}_seed${SEED}
TRACE_DIR=$TRACE_ROOT/traces
RUN_DIR=$ROOT/accel_runs/${SAFE_MODEL}_seq${SEQ_LEN}_seed${SEED}_sm86

POST=$ACCELSIM/util/tracer_nvbit/tracer_tool/traces-processing/post-traces-processing

echo "[INFO] model=$MODEL_NAME seq_len=$SEQ_LEN seed=$SEED" >&2
echo "[INFO] trace root: $TRACE_ROOT" >&2
echo "[INFO] run dir:    $RUN_DIR" >&2

rm -rf "$TRACE_ROOT"
mkdir -p "$TRACE_ROOT"

cd "$ROOT"

export CUDA_INSTALL_PATH=/usr/local/cuda
export PATH=$CUDA_INSTALL_PATH/bin:$PATH

export ACCELSIM_ROOT=$ACCELSIM
export LD_PRELOAD=$ACCELSIM/util/tracer_nvbit/tracer_tool/tracer_tool.so
export USER_DEFINED_FOLDERS=1
export TRACES_FOLDER=$TRACE_ROOT

# Our CUDA program launches:
#   kernel 1 = warmup
#   kernel 2 = measured embedding lookup
# So we trace only kernel 2.
export DYNAMIC_KERNEL_RANGE=2

echo "[INFO] generating NVBit trace..." >&2

./gpu_baseline/embedding_lookup_fp16 \
  --vocab-size "$VOCAB_SIZE" \
  --hidden-dim "$HIDDEN_DIM" \
  --seq-len "$SEQ_LEN" \
  --seed "$SEED" \
  --iters 1 > "$TRACE_ROOT/native_trace.log" 2>&1

unset LD_PRELOAD
unset USER_DEFINED_FOLDERS
unset TRACES_FOLDER
unset DYNAMIC_KERNEL_RANGE

if ! ls "$TRACE_DIR"/kernelslist_ctx_* >/dev/null 2>&1; then
  echo "[ERROR] kernelslist_ctx_* not found in $TRACE_DIR" >&2
  echo "[ERROR] native trace log:" >&2
  tail -80 "$TRACE_ROOT/native_trace.log" >&2 || true
  exit 1
fi

echo "[INFO] post-processing trace..." >&2

"$POST" "$TRACE_DIR"/kernelslist_ctx_* > "$TRACE_ROOT/postprocess.log" 2>&1

if [[ ! -f "$TRACE_DIR/kernelslist.g" ]]; then
  echo "[ERROR] kernelslist.g not generated in $TRACE_DIR" >&2
  echo "[ERROR] postprocess log:" >&2
  tail -80 "$TRACE_ROOT/postprocess.log" >&2 || true
  exit 1
fi

mkdir -p "$RUN_DIR"
cd "$RUN_DIR"

echo "[INFO] running Accel-Sim SM86..." >&2

# setup_environment.sh may reference unset variables, so disable nounset only here.
set +u
source "$ACCELSIM/gpu-simulator/setup_environment.sh" > setup.log 2>&1
set -u

"$ACCELSIM/gpu-simulator/bin/release/accel-sim.out" \
  -trace "$TRACE_DIR/kernelslist.g" \
  -config "$ACCELSIM/gpu-simulator/gpgpu-sim/configs/tested-cfgs/SM86_RTX3070/gpgpusim.config" \
  -config "$ACCELSIM/gpu-simulator/configs/tested-cfgs/SM86_RTX3070/trace.config" \
  ${ACCELSIM_EXTRA_OPTIONS:-} \
  > accel_sim.log 2>&1

cycles=$(grep "gpu_tot_sim_cycle" accel_sim.log | tail -1 | awk '{print $3}')
insn=$(grep "gpu_tot_sim_insn" accel_sim.log | tail -1 | awk '{print $3}')

if [[ -z "$cycles" || -z "$insn" ]]; then
  echo "[ERROR] failed to extract cycles/insn from $RUN_DIR/accel_sim.log" >&2
  echo "[ERROR] Accel-Sim log tail:" >&2
  tail -100 "$RUN_DIR/accel_sim.log" >&2 || true
  exit 1
fi

# Keep stdout as one clean CSV row.
echo "$MODEL_NAME,$SEQ_LEN,$SEED,$VOCAB_SIZE,$HIDDEN_DIM,$cycles,$insn"