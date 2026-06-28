#!/usr/bin/env python3
import csv
import os
from pathlib import Path
from collections import defaultdict

GPU_CLOCK_MHZ = float(os.environ.get("GPU_CLOCK_MHZ", "1132"))
RAM_CLOCK_MHZ = float(os.environ.get("RAM_CLOCK_MHZ", "1000"))
CH = int(os.environ.get("HBM_CHANNELS", "8"))
SEED_BEGIN = int(os.environ.get("SEED_BEGIN", "0"))
SEED_END = int(os.environ.get("SEED_END", "9"))

gpu_csv = Path("gpu_baseline/accelsim_fig8_sm86_once.csv")
event_csv = Path(f"ramulator2.1/results/fig8_prime_event_ch{CH}_seed{SEED_BEGIN}_{SEED_END}.csv")

out_detail = Path(f"gpu_baseline/fig8_sm86_vs_prime_event_ch{CH}_seed{SEED_BEGIN}_{SEED_END}.csv")
out_seq = Path(f"gpu_baseline/fig8_sm86_vs_prime_event_ch{CH}_seed{SEED_BEGIN}_{SEED_END}_seq_avg.csv")

gpu = {}
with open(gpu_csv, newline="") as f:
    reader = csv.DictReader(f)
    for r in reader:
        gpu[(r["model"], int(r["seq_len"]))] = float(r["gpu_cycles"])

rows = []

with open(event_csv, newline="") as f:
    reader = csv.DictReader(f)
    for r in reader:
        model = r["model"]
        seq_len = int(r["seq_len"])
        seed = int(r["seed"])

        key = (model, seq_len)
        if key not in gpu:
            raise RuntimeError(f"Missing GPU baseline for {key}")

        gpu_time_ns = gpu[key] * 1000.0 / GPU_CLOCK_MHZ

        read_only_time_ns = float(r["read_only_cycles"]) * 1000.0 / RAM_CLOCK_MHZ
        decomp_time_ns = float(r["event_decomp_cycles"]) * 1000.0 / RAM_CLOCK_MHZ
        wb1_time_ns = float(r["event_decomp_wb1_cycles"]) * 1000.0 / RAM_CLOCK_MHZ
        wb4_time_ns = float(r["event_decomp_wb4_cycles"]) * 1000.0 / RAM_CLOCK_MHZ

        rows.append({
            "model": model,
            "seq_len": seq_len,
            "seed": seed,
            "num_channels": CH,
            "gpu_time_ns": gpu_time_ns,
            "prime_readonly_time_ns": read_only_time_ns,
            "prime_event_decomp_time_ns": decomp_time_ns,
            "prime_event_wb1_time_ns": wb1_time_ns,
            "prime_event_wb4_time_ns": wb4_time_ns,
            "prime_readonly_norm_vs_gpu": gpu_time_ns / read_only_time_ns,
            "prime_event_decomp_norm_vs_gpu": gpu_time_ns / decomp_time_ns,
            "prime_event_wb1_norm_vs_gpu": gpu_time_ns / wb1_time_ns,
            "prime_event_wb4_norm_vs_gpu": gpu_time_ns / wb4_time_ns,
            "wb4_overhead_pct": float(r["wb4_overhead_pct"]),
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

    def avg(k):
        return sum(x[k] for x in g) / len(g)

    seq_rows.append({
        "seq_len": seq_len,
        "num_rows": len(g),
        "num_models": 10,
        "num_seeds": SEED_END - SEED_BEGIN + 1,
        "num_channels": CH,
        "gpu_clock_mhz": GPU_CLOCK_MHZ,
        "ram_clock_mhz": RAM_CLOCK_MHZ,
        "prime_readonly_norm_vs_gpu": avg("prime_readonly_norm_vs_gpu"),
        "prime_event_decomp_norm_vs_gpu": avg("prime_event_decomp_norm_vs_gpu"),
        "prime_event_wb1_norm_vs_gpu": avg("prime_event_wb1_norm_vs_gpu"),
        "prime_event_wb4_norm_vs_gpu": avg("prime_event_wb4_norm_vs_gpu"),
        "avg_wb4_overhead_pct": avg("wb4_overhead_pct"),
    })

with open(out_seq, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(seq_rows[0].keys()))
    writer.writeheader()
    writer.writerows(seq_rows)

print(f"Wrote {out_detail}")
print(f"Wrote {out_seq}")
print()
print("=== GPU vs PriME event-level timing ===")
for r in seq_rows:
    print(
        f"seq={r['seq_len']:4d} "
        f"prime-ro/GPU={r['prime_readonly_norm_vs_gpu']:.3f}x "
        f"prime-event-decomp/GPU={r['prime_event_decomp_norm_vs_gpu']:.3f}x "
        f"prime-event-wb1/GPU={r['prime_event_wb1_norm_vs_gpu']:.3f}x "
        f"prime-event-wb4/GPU={r['prime_event_wb4_norm_vs_gpu']:.3f}x "
        f"avg-wb4-overhead={r['avg_wb4_overhead_pct']:.4f}%"
    )
