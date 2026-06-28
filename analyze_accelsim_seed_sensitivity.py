#!/usr/bin/env python3
import csv
import statistics
from collections import defaultdict
from pathlib import Path

IN = Path("gpu_baseline/accelsim_seed_sensitivity_subset.csv")
OUT = Path("gpu_baseline/accelsim_seed_sensitivity_subset_summary.csv")

groups = defaultdict(list)

with open(IN, newline="") as f:
    reader = csv.DictReader(f)
    for r in reader:
        key = (r["model"], int(r["seq_len"]))
        groups[key].append(float(r["gpu_cycles"]))

rows = []

for (model, seq_len), vals in sorted(groups.items(), key=lambda x: (x[0][1], x[0][0])):
    avg = statistics.mean(vals)
    std = statistics.stdev(vals) if len(vals) > 1 else 0.0
    cv = std / avg if avg > 0 else 0.0
    mn = min(vals)
    mx = max(vals)

    rows.append({
        "model": model,
        "seq_len": seq_len,
        "num_seeds": len(vals),
        "avg_gpu_cycles": avg,
        "std_gpu_cycles": std,
        "cv_gpu_cycles_percent": cv * 100.0,
        "min_gpu_cycles": mn,
        "max_gpu_cycles": mx,
        "max_over_min": mx / mn if mn > 0 else 0.0,
    })

with open(OUT, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)

print(f"Wrote {OUT}")
print()
print("=== GPU seed sensitivity summary ===")
for r in rows:
    print(
        f"{r['model']:15s} seq={r['seq_len']:4d} "
        f"avg={r['avg_gpu_cycles']:.1f} cycles "
        f"std={r['std_gpu_cycles']:.1f} "
        f"cv={r['cv_gpu_cycles_percent']:.2f}% "
        f"max/min={r['max_over_min']:.3f}"
    )
