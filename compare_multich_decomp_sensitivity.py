#!/usr/bin/env python3
import csv
import math
import os
from pathlib import Path
from collections import defaultdict

GPU_CLOCK_MHZ = float(os.environ.get("GPU_CLOCK_MHZ", "1132"))
RAM_CLOCK_MHZ = float(os.environ.get("RAM_CLOCK_MHZ", "1000"))
CH = int(os.environ.get("HBM_CHANNELS", "8"))
DECOMP_LATENCY = int(os.environ.get("DECOMP_LATENCY", "3"))

gpu_csv = Path("gpu_baseline/accelsim_fig8_sm86_once.csv")
ram_csv = Path(f"ramulator2.1/results/fig8_ramulator_multich_ch{CH}_once.csv")

out_detail = Path(f"gpu_baseline/fig8_sm86_vs_prime_ch{CH}_decomp_sensitivity.csv")
out_seq = Path(f"gpu_baseline/fig8_sm86_vs_prime_ch{CH}_decomp_sensitivity_seq_avg.csv")

gpu = {}
with open(gpu_csv, newline="") as f:
    reader = csv.DictReader(f)
    for r in reader:
        key = (r["model"], int(r["seq_len"]))
        gpu[key] = {
            "gpu_cycles": float(r["gpu_cycles"]),
            "gpu_insn": float(r["gpu_insn"]),
        }

rows = []

with open(ram_csv, newline="") as f:
    reader = csv.DictReader(f)
    for r in reader:
        model = r["model"]
        seq_len = int(r["seq_len"])
        key = (model, seq_len)

        if key not in gpu:
            raise RuntimeError(f"Missing GPU row for {key}")

        gpu_cycles = float(gpu[key]["gpu_cycles"])
        naive_cycles = float(r["naive_cycles"])
        prime_readonly_cycles = float(r["prime_readonly_cycles"])
        prime_reads = float(r["prime_reads"])

        # PriME 96B chunk = 3 x 32B reads
        prime_chunks = prime_reads / 3.0

        # Case A: read-only, current model
        prime_ro_cycles = prime_readonly_cycles

        # Case B: one pipelined decompressor per HBM channel.
        # 3-cycle latency means pipeline fill cost is roughly latency - 1.
        # If throughput is one chunk/cycle per channel:
        # total extra cycles ~= ceil(chunks / channels) + latency - 1
        decomp_pipe_ch_cycles = math.ceil(prime_chunks / CH) + (DECOMP_LATENCY - 1)

        # Non-overlap conservative pipelined model
        prime_pipe_ch_nonoverlap_cycles = prime_readonly_cycles + decomp_pipe_ch_cycles

        # Fully overlapped pipelined model
        prime_pipe_ch_overlap_cycles = max(prime_readonly_cycles, decomp_pipe_ch_cycles)

        # Case C: extremely conservative raw serial upper bound
        decomp_raw_serial_cycles = prime_chunks * DECOMP_LATENCY
        prime_raw_serial_upper_cycles = prime_readonly_cycles + decomp_raw_serial_cycles

        gpu_time_ns = gpu_cycles * 1000.0 / GPU_CLOCK_MHZ
        naive_time_ns = naive_cycles * 1000.0 / RAM_CLOCK_MHZ
        prime_ro_time_ns = prime_ro_cycles * 1000.0 / RAM_CLOCK_MHZ
        prime_pipe_ch_nonoverlap_time_ns = prime_pipe_ch_nonoverlap_cycles * 1000.0 / RAM_CLOCK_MHZ
        prime_pipe_ch_overlap_time_ns = prime_pipe_ch_overlap_cycles * 1000.0 / RAM_CLOCK_MHZ
        prime_raw_serial_upper_time_ns = prime_raw_serial_upper_cycles * 1000.0 / RAM_CLOCK_MHZ

        rows.append({
            "model": model,
            "seq_len": seq_len,
            "seed": int(r["seed"]),
            "num_channels": CH,
            "gpu_cycles": gpu_cycles,
            "naive_cycles": naive_cycles,
            "prime_readonly_cycles": prime_readonly_cycles,
            "prime_reads": prime_reads,
            "prime_chunks": prime_chunks,
            "decomp_pipe_ch_cycles": decomp_pipe_ch_cycles,
            "decomp_raw_serial_cycles": decomp_raw_serial_cycles,
            "gpu_time_ns": gpu_time_ns,
            "naive_time_ns": naive_time_ns,
            "prime_readonly_time_ns": prime_ro_time_ns,
            "prime_pipe_ch_nonoverlap_time_ns": prime_pipe_ch_nonoverlap_time_ns,
            "prime_pipe_ch_overlap_time_ns": prime_pipe_ch_overlap_time_ns,
            "prime_raw_serial_upper_time_ns": prime_raw_serial_upper_time_ns,
            "naive_norm_vs_gpu": gpu_time_ns / naive_time_ns,
            "prime_readonly_norm_vs_gpu": gpu_time_ns / prime_ro_time_ns,
            "prime_pipe_ch_nonoverlap_norm_vs_gpu": gpu_time_ns / prime_pipe_ch_nonoverlap_time_ns,
            "prime_pipe_ch_overlap_norm_vs_gpu": gpu_time_ns / prime_pipe_ch_overlap_time_ns,
            "prime_raw_serial_upper_norm_vs_gpu": gpu_time_ns / prime_raw_serial_upper_time_ns,
        })

with open(out_detail, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)

groups = defaultdict(list)
for r in rows:
    groups[r["seq_len"]].append(r)

seq_rows = []

for seq_len in sorted(groups):
    g = groups[seq_len]
    n = len(g)

    def avg(k):
        return sum(x[k] for x in g) / n

    avg_gpu_time = avg("gpu_time_ns")
    avg_naive_time = avg("naive_time_ns")
    avg_prime_ro_time = avg("prime_readonly_time_ns")
    avg_prime_pipe_nonoverlap_time = avg("prime_pipe_ch_nonoverlap_time_ns")
    avg_prime_pipe_overlap_time = avg("prime_pipe_ch_overlap_time_ns")
    avg_prime_raw_upper_time = avg("prime_raw_serial_upper_time_ns")

    seq_rows.append({
        "seq_len": seq_len,
        "num_models": n,
        "num_channels": CH,
        "gpu_clock_mhz": GPU_CLOCK_MHZ,
        "ram_clock_mhz": RAM_CLOCK_MHZ,
        "decomp_latency": DECOMP_LATENCY,
        "avg_gpu_time_ns": avg_gpu_time,
        "avg_naive_time_ns": avg_naive_time,
        "avg_prime_readonly_time_ns": avg_prime_ro_time,
        "avg_prime_pipe_ch_nonoverlap_time_ns": avg_prime_pipe_nonoverlap_time,
        "avg_prime_pipe_ch_overlap_time_ns": avg_prime_pipe_overlap_time,
        "avg_prime_raw_serial_upper_time_ns": avg_prime_raw_upper_time,
        "naive_norm_vs_gpu": avg_gpu_time / avg_naive_time,
        "prime_readonly_norm_vs_gpu": avg_gpu_time / avg_prime_ro_time,
        "prime_pipe_ch_nonoverlap_norm_vs_gpu": avg_gpu_time / avg_prime_pipe_nonoverlap_time,
        "prime_pipe_ch_overlap_norm_vs_gpu": avg_gpu_time / avg_prime_pipe_overlap_time,
        "prime_raw_serial_upper_norm_vs_gpu": avg_gpu_time / avg_prime_raw_upper_time,
    })

with open(out_seq, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(seq_rows[0].keys()))
    writer.writeheader()
    writer.writerows(seq_rows)

print(f"Wrote {out_detail}")
print(f"Wrote {out_seq}")
print()
print("=== Decompressor sensitivity, sequence-length average ===")
for r in seq_rows:
    print(
        f"seq={r['seq_len']:4d} "
        f"naive8/GPU={r['naive_norm_vs_gpu']:.3f}x "
        f"prime-readonly/GPU={r['prime_readonly_norm_vs_gpu']:.3f}x "
        f"prime-pipe-nonoverlap/GPU={r['prime_pipe_ch_nonoverlap_norm_vs_gpu']:.3f}x "
        f"prime-pipe-overlap/GPU={r['prime_pipe_ch_overlap_norm_vs_gpu']:.3f}x "
        f"prime-raw-upper/GPU={r['prime_raw_serial_upper_norm_vs_gpu']:.3f}x"
    )
