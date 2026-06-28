#!/usr/bin/env python3
import csv
import os
import statistics
from pathlib import Path
from collections import defaultdict

GPU_CLOCK_MHZ = float(os.environ.get("GPU_CLOCK_MHZ", "1132"))
RAM_CLOCK_MHZ = float(os.environ.get("RAM_CLOCK_MHZ", "1000"))
CH = int(os.environ.get("HBM_CHANNELS", "8"))
SEED_BEGIN = int(os.environ.get("SEED_BEGIN", "0"))
SEED_END = int(os.environ.get("SEED_END", "9"))
DECOMP_LATENCY = int(os.environ.get("DECOMP_LATENCY", "3"))

gpu_csv = Path("gpu_baseline/accelsim_fig8_sm86_once.csv")
ram_csv = Path(f"ramulator2.1/results/fig8_ramulator_bankpair_ch{CH}_seed{SEED_BEGIN}_{SEED_END}_raw.csv")

out_detail = Path(f"gpu_baseline/fig8_sm86_vs_bankpair_ch{CH}_seed{SEED_BEGIN}_{SEED_END}_decomp_writeback.csv")
out_seq = Path(f"gpu_baseline/fig8_sm86_vs_bankpair_ch{CH}_seed{SEED_BEGIN}_{SEED_END}_decomp_writeback_seq_avg.csv")
out_model_avg = Path(f"gpu_baseline/fig8_sm86_vs_bankpair_ch{CH}_seed{SEED_BEGIN}_{SEED_END}_decomp_writeback_model_avg.csv")

gpu = {}
with open(gpu_csv, newline="") as f:
    reader = csv.DictReader(f)
    for r in reader:
        gpu[(r["model"], int(r["seq_len"]))] = float(r["gpu_cycles"])

rows = []

with open(ram_csv, newline="") as f:
    reader = csv.DictReader(f)
    for r in reader:
        model = r["model"]
        seq_len = int(r["seq_len"])
        seed = int(r["seed"])

        key = (model, seq_len)
        if key not in gpu:
            raise RuntimeError(f"Missing GPU row for {key}")

        gpu_cycles = gpu[key]
        naive_cycles = float(r["naive_cycles"])
        prime_ro_cycles = float(r["prime_readonly_cycles"])
        max_chunks_per_channel = float(r["max_chunks_per_channel"])
        max_chunks_per_odd_bank = float(r["max_chunks_per_odd_bank"])

        decomp_cycles = max_chunks_per_channel + (DECOMP_LATENCY - 1)
        wb128_cycles = max_chunks_per_odd_bank
        wb32_cycles = max_chunks_per_odd_bank * 4.0

        prime_decomp_cycles = prime_ro_cycles + decomp_cycles
        prime_decomp_wb128_cycles = prime_ro_cycles + decomp_cycles + wb128_cycles
        prime_decomp_wb32_cycles = prime_ro_cycles + decomp_cycles + wb32_cycles

        gpu_time_ns = gpu_cycles * 1000.0 / GPU_CLOCK_MHZ
        naive_time_ns = naive_cycles * 1000.0 / RAM_CLOCK_MHZ
        prime_ro_time_ns = prime_ro_cycles * 1000.0 / RAM_CLOCK_MHZ
        prime_decomp_time_ns = prime_decomp_cycles * 1000.0 / RAM_CLOCK_MHZ
        prime_decomp_wb128_time_ns = prime_decomp_wb128_cycles * 1000.0 / RAM_CLOCK_MHZ
        prime_decomp_wb32_time_ns = prime_decomp_wb32_cycles * 1000.0 / RAM_CLOCK_MHZ

        rows.append({
            "model": model,
            "seq_len": seq_len,
            "seed": seed,
            "num_channels": CH,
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

model_groups = defaultdict(list)
for r in rows:
    model_groups[(r["model"], r["seq_len"])].append(r)

model_avg_rows = []

for (model, seq_len), g in sorted(model_groups.items(), key=lambda x: (x[0][1], x[0][0])):
    n = len(g)

    def avg(k):
        return sum(x[k] for x in g) / n

    def stdev(k):
        vals = [x[k] for x in g]
        return statistics.stdev(vals) if len(vals) > 1 else 0.0

    model_avg_rows.append({
        "model": model,
        "seq_len": seq_len,
        "num_seeds": n,
        "num_channels": CH,
        "avg_naive_norm_vs_gpu": avg("naive_norm_vs_gpu"),
        "std_naive_norm_vs_gpu": stdev("naive_norm_vs_gpu"),
        "avg_prime_readonly_norm_vs_gpu": avg("prime_readonly_norm_vs_gpu"),
        "std_prime_readonly_norm_vs_gpu": stdev("prime_readonly_norm_vs_gpu"),
        "avg_prime_decomp_norm_vs_gpu": avg("prime_decomp_norm_vs_gpu"),
        "std_prime_decomp_norm_vs_gpu": stdev("prime_decomp_norm_vs_gpu"),
        "avg_prime_decomp_wb128_norm_vs_gpu": avg("prime_decomp_wb128_norm_vs_gpu"),
        "std_prime_decomp_wb128_norm_vs_gpu": stdev("prime_decomp_wb128_norm_vs_gpu"),
        "avg_prime_decomp_wb32_norm_vs_gpu": avg("prime_decomp_wb32_norm_vs_gpu"),
        "std_prime_decomp_wb32_norm_vs_gpu": stdev("prime_decomp_wb32_norm_vs_gpu"),
    })

with open(out_model_avg, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(model_avg_rows[0].keys()))
    writer.writeheader()
    writer.writerows(model_avg_rows)

seq_groups = defaultdict(list)
for r in model_avg_rows:
    seq_groups[r["seq_len"]].append(r)

seq_rows = []

for seq_len in sorted(seq_groups):
    g = seq_groups[seq_len]
    n = len(g)

    def avg(k):
        return sum(x[k] for x in g) / n

    seq_rows.append({
        "seq_len": seq_len,
        "num_models": n,
        "num_seeds": SEED_END - SEED_BEGIN + 1,
        "num_channels": CH,
        "gpu_clock_mhz": GPU_CLOCK_MHZ,
        "ram_clock_mhz": RAM_CLOCK_MHZ,
        "decomp_latency": DECOMP_LATENCY,
        "naive_norm_vs_gpu": avg("avg_naive_norm_vs_gpu"),
        "prime_readonly_norm_vs_gpu": avg("avg_prime_readonly_norm_vs_gpu"),
        "prime_decomp_norm_vs_gpu": avg("avg_prime_decomp_norm_vs_gpu"),
        "prime_decomp_wb128_norm_vs_gpu": avg("avg_prime_decomp_wb128_norm_vs_gpu"),
        "prime_decomp_wb32_norm_vs_gpu": avg("avg_prime_decomp_wb32_norm_vs_gpu"),
    })

with open(out_seq, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(seq_rows[0].keys()))
    writer.writeheader()
    writer.writerows(seq_rows)

print(f"Wrote {out_detail}")
print(f"Wrote {out_model_avg}")
print(f"Wrote {out_seq}")
print()
print("=== Multi-seed bank-pair decompressor/writeback average ===")
for r in seq_rows:
    print(
        f"seq={r['seq_len']:4d} "
        f"naive/GPU={r['naive_norm_vs_gpu']:.3f}x "
        f"prime-ro/GPU={r['prime_readonly_norm_vs_gpu']:.3f}x "
        f"prime+decomp/GPU={r['prime_decomp_norm_vs_gpu']:.3f}x "
        f"prime+decomp+wb128/GPU={r['prime_decomp_wb128_norm_vs_gpu']:.3f}x "
        f"prime+decomp+wb32/GPU={r['prime_decomp_wb32_norm_vs_gpu']:.3f}x"
    )
