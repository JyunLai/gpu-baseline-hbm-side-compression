#!/usr/bin/env python3
import csv
import os
from pathlib import Path
from collections import defaultdict

GPU_CLOCK_MHZ = float(os.environ.get("GPU_CLOCK_MHZ", "1132"))
RAM_CLOCK_MHZ = float(os.environ.get("RAM_CLOCK_MHZ", "1000"))
CH = int(os.environ.get("HBM_CHANNELS", "8"))
DECOMP_LATENCY = int(os.environ.get("DECOMP_LATENCY", "3"))

gpu_csv = Path("gpu_baseline/accelsim_fig8_sm86_once.csv")
ram_csv = Path(f"ramulator2.1/results/fig8_ramulator_bankpair_ch{CH}_once.csv")

out_detail = Path(f"gpu_baseline/fig8_sm86_vs_bankpair_ch{CH}_decomp_writeback.csv")
out_seq = Path(f"gpu_baseline/fig8_sm86_vs_bankpair_ch{CH}_decomp_writeback_seq_avg.csv")

gpu = {}
with open(gpu_csv, newline="") as f:
    reader = csv.DictReader(f)
    for r in reader:
        gpu[(r["model"], int(r["seq_len"]))] = {
            "gpu_cycles": float(r["gpu_cycles"]),
            "gpu_insn": float(r["gpu_insn"]),
        }

rows = []

with open(ram_csv, newline="") as f:
    reader = csv.DictReader(f)

    for r in reader:
        key = (r["model"], int(r["seq_len"]))
        if key not in gpu:
            raise RuntimeError(f"Missing GPU row for {key}")

        gpu_cycles = float(gpu[key]["gpu_cycles"])
        naive_cycles = float(r["naive_cycles"])
        prime_ro_cycles = float(r["prime_readonly_cycles"])

        max_chunks_per_channel = float(r["max_chunks_per_channel"])
        max_chunks_per_odd_bank = float(r["max_chunks_per_odd_bank"])

        # One pipelined decompressor per HBM channel.
        # Throughput = 1 chunk/cycle/channel.
        # 3-cycle latency => +2 pipeline fill cost.
        decomp_cycles = max_chunks_per_channel + (DECOMP_LATENCY - 1)

        # Internal writeback approximations.
        # Optimistic: one 128B decompressed chunk per odd bank per cycle.
        writeback_128b_cycles = max_chunks_per_odd_bank

        # Conservative: 128B = four 32B internal column slots.
        writeback_32b_cycles = max_chunks_per_odd_bank * 4.0

        prime_decomp_cycles = prime_ro_cycles + decomp_cycles
        prime_decomp_wb128_cycles = prime_ro_cycles + decomp_cycles + writeback_128b_cycles
        prime_decomp_wb32_cycles = prime_ro_cycles + decomp_cycles + writeback_32b_cycles

        gpu_time_ns = gpu_cycles * 1000.0 / GPU_CLOCK_MHZ
        naive_time_ns = naive_cycles * 1000.0 / RAM_CLOCK_MHZ
        prime_ro_time_ns = prime_ro_cycles * 1000.0 / RAM_CLOCK_MHZ
        prime_decomp_time_ns = prime_decomp_cycles * 1000.0 / RAM_CLOCK_MHZ
        prime_decomp_wb128_time_ns = prime_decomp_wb128_cycles * 1000.0 / RAM_CLOCK_MHZ
        prime_decomp_wb32_time_ns = prime_decomp_wb32_cycles * 1000.0 / RAM_CLOCK_MHZ

        rows.append({
            "model": r["model"],
            "seq_len": int(r["seq_len"]),
            "seed": int(r["seed"]),
            "num_channels": CH,
            "gpu_cycles": gpu_cycles,
            "naive_cycles": naive_cycles,
            "prime_readonly_cycles": prime_ro_cycles,
            "max_chunks_per_channel": max_chunks_per_channel,
            "max_chunks_per_odd_bank": max_chunks_per_odd_bank,
            "decomp_cycles": decomp_cycles,
            "writeback_128b_cycles": writeback_128b_cycles,
            "writeback_32b_cycles": writeback_32b_cycles,
            "gpu_time_ns": gpu_time_ns,
            "naive_time_ns": naive_time_ns,
            "prime_readonly_time_ns": prime_ro_time_ns,
            "prime_decomp_time_ns": prime_decomp_time_ns,
            "prime_decomp_wb128_time_ns": prime_decomp_wb128_time_ns,
            "prime_decomp_wb32_time_ns": prime_decomp_wb32_time_ns,
            "naive_norm_vs_gpu": gpu_time_ns / naive_time_ns,
            "prime_readonly_norm_vs_gpu": gpu_time_ns / prime_ro_time_ns,
            "prime_decomp_norm_vs_gpu": gpu_time_ns / prime_decomp_time_ns,
            "prime_decomp_wb128_norm_vs_gpu": gpu_time_ns / prime_decomp_wb128_time_ns,
            "prime_decomp_wb32_norm_vs_gpu": gpu_time_ns / prime_decomp_wb32_time_ns,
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
    avg_prime_decomp_time = avg("prime_decomp_time_ns")
    avg_prime_decomp_wb128_time = avg("prime_decomp_wb128_time_ns")
    avg_prime_decomp_wb32_time = avg("prime_decomp_wb32_time_ns")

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
        "avg_prime_decomp_time_ns": avg_prime_decomp_time,
        "avg_prime_decomp_wb128_time_ns": avg_prime_decomp_wb128_time,
        "avg_prime_decomp_wb32_time_ns": avg_prime_decomp_wb32_time,
        "naive_norm_vs_gpu": avg_gpu_time / avg_naive_time,
        "prime_readonly_norm_vs_gpu": avg_gpu_time / avg_prime_ro_time,
        "prime_decomp_norm_vs_gpu": avg_gpu_time / avg_prime_decomp_time,
        "prime_decomp_wb128_norm_vs_gpu": avg_gpu_time / avg_prime_decomp_wb128_time,
        "prime_decomp_wb32_norm_vs_gpu": avg_gpu_time / avg_prime_decomp_wb32_time,
    })

with open(out_seq, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(seq_rows[0].keys()))
    writer.writeheader()
    writer.writerows(seq_rows)

print(f"Wrote {out_detail}")
print(f"Wrote {out_seq}")
print()
print("=== Bank-pair decompressor/writeback sensitivity ===")
for r in seq_rows:
    print(
        f"seq={r['seq_len']:4d} "
        f"naive/GPU={r['naive_norm_vs_gpu']:.3f}x "
        f"prime-ro/GPU={r['prime_readonly_norm_vs_gpu']:.3f}x "
        f"prime+decomp/GPU={r['prime_decomp_norm_vs_gpu']:.3f}x "
        f"prime+decomp+wb128/GPU={r['prime_decomp_wb128_norm_vs_gpu']:.3f}x "
        f"prime+decomp+wb32/GPU={r['prime_decomp_wb32_norm_vs_gpu']:.3f}x"
    )
