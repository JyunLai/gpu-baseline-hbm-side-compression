#!/usr/bin/env python3
import csv
from pathlib import Path

CH = 8
SEED_BEGIN = 0
SEED_END = 9

aggregate_csv = Path(f"gpu_baseline/fig8_sm86_vs_bankpair_ch{CH}_seed{SEED_BEGIN}_{SEED_END}_decomp_writeback_seq_avg.csv")
event_csv = Path(f"gpu_baseline/fig8_sm86_vs_prime_event_ch{CH}_seed{SEED_BEGIN}_{SEED_END}_seq_avg.csv")
out_csv = Path(f"gpu_baseline/fig8_final_gpu_vs_prime_event_ch{CH}_seed{SEED_BEGIN}_{SEED_END}.csv")

agg = {}
with open(aggregate_csv, newline="") as f:
    reader = csv.DictReader(f)
    for r in reader:
        seq = int(r["seq_len"])
        agg[seq] = r

event = {}
with open(event_csv, newline="") as f:
    reader = csv.DictReader(f)
    for r in reader:
        seq = int(r["seq_len"])
        event[seq] = r

rows = []
for seq in sorted(event):
    rows.append({
        "seq_len": seq,
        "gpu_baseline": 1.0,
        "naive_hbm_bankpair_8ch": float(agg[seq]["naive_norm_vs_gpu"]),
        "prime_aggregate_wb32": float(agg[seq]["prime_decomp_wb32_norm_vs_gpu"]),
        "prime_event_wb4": float(event[seq]["prime_event_wb4_norm_vs_gpu"]),
        "event_wb4_overhead_pct": float(event[seq]["avg_wb4_overhead_pct"]),
    })

with open(out_csv, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)

print(f"Wrote {out_csv}")
for r in rows:
    print(
        f"seq={r['seq_len']:4d} "
        f"gpu={r['gpu_baseline']:.3f}x "
        f"naive={r['naive_hbm_bankpair_8ch']:.3f}x "
        f"agg_wb32={r['prime_aggregate_wb32']:.3f}x "
        f"event_wb4={r['prime_event_wb4']:.3f}x "
        f"event_wb4_overhead={r['event_wb4_overhead_pct']:.4f}%"
    )
