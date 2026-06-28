#!/usr/bin/env python3
import csv
import os
from pathlib import Path
from collections import defaultdict

ROOT = Path.home() / "prime-repro"

in_csv = ROOT / "gpu_baseline" / "fig8_sm86_vs_ramulator_readonly.csv"
out_csv = ROOT / "gpu_baseline" / "fig8_sm86_vs_ramulator_readonly_time.csv"
seq_out_csv = ROOT / "gpu_baseline" / "fig8_sm86_vs_ramulator_readonly_time_seq_avg.csv"

# Default values:
# GPU clock should be replaced by the SM86 config's first -gpgpu_clock_domains value.
# Ramulator HBM2_2000Mbps command/controller cycle is commonly treated as 1.0 GHz here.
GPU_CLOCK_MHZ = float(os.environ.get("GPU_CLOCK_MHZ", "1710.0"))
RAM_CLOCK_MHZ = float(os.environ.get("RAM_CLOCK_MHZ", "1000.0"))

if not in_csv.exists():
    raise FileNotFoundError(in_csv)

rows = []
with in_csv.open() as f:
    reader = csv.DictReader(f)
    for r in reader:
        gpu_cycles = float(r["gpu_cycles"])
        naive_cycles = float(r["ram_naive_cycles"])
        prime_cycles = float(r["ram_prime_readonly_cycles"])

        gpu_time_ns = gpu_cycles * 1000.0 / GPU_CLOCK_MHZ
        naive_time_ns = naive_cycles * 1000.0 / RAM_CLOCK_MHZ
        prime_time_ns = prime_cycles * 1000.0 / RAM_CLOCK_MHZ

        r["gpu_clock_mhz"] = GPU_CLOCK_MHZ
        r["ram_clock_mhz"] = RAM_CLOCK_MHZ
        r["gpu_time_ns"] = gpu_time_ns
        r["ram_naive_time_ns"] = naive_time_ns
        r["ram_prime_readonly_time_ns"] = prime_time_ns
        r["naive_norm_vs_gpu_time"] = gpu_time_ns / naive_time_ns
        r["prime_readonly_norm_vs_gpu_time"] = gpu_time_ns / prime_time_ns
        r["prime_speedup_vs_naive_time"] = naive_time_ns / prime_time_ns
        rows.append(r)

fieldnames = list(rows[0].keys())
with out_csv.open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

groups = defaultdict(list)
for r in rows:
    groups[int(r["seq_len"])].append(r)

seq_rows = []
for seq_len in sorted(groups):
    group = groups[seq_len]
    n = len(group)

    def avg(name):
        return sum(float(x[name]) for x in group) / n

    avg_gpu_time = avg("gpu_time_ns")
    avg_naive_time = avg("ram_naive_time_ns")
    avg_prime_time = avg("ram_prime_readonly_time_ns")

    seq_rows.append({
        "seq_len": seq_len,
        "num_models": n,
        "gpu_clock_mhz": GPU_CLOCK_MHZ,
        "ram_clock_mhz": RAM_CLOCK_MHZ,
        "avg_gpu_time_ns": avg_gpu_time,
        "avg_ram_naive_time_ns": avg_naive_time,
        "avg_ram_prime_readonly_time_ns": avg_prime_time,
        "naive_norm_vs_gpu_time": avg_gpu_time / avg_naive_time,
        "prime_readonly_norm_vs_gpu_time": avg_gpu_time / avg_prime_time,
        "prime_speedup_vs_naive_time": avg_naive_time / avg_prime_time,
    })

with seq_out_csv.open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(seq_rows[0].keys()))
    writer.writeheader()
    writer.writerows(seq_rows)

print(f"[INFO] GPU_CLOCK_MHZ={GPU_CLOCK_MHZ}")
print(f"[INFO] RAM_CLOCK_MHZ={RAM_CLOCK_MHZ}")
print(f"[DONE] wrote {out_csv}")
print(f"[DONE] wrote {seq_out_csv}")

print()
print("=== Sequence-length average, time-normalized ===")
for r in seq_rows:
    print(
        f"seq={r['seq_len']:4d} "
        f"gpu_time={r['avg_gpu_time_ns']:.2f} ns "
        f"naive_time={r['avg_ram_naive_time_ns']:.2f} ns "
        f"prime_time={r['avg_ram_prime_readonly_time_ns']:.2f} ns "
        f"naive/GPU={r['naive_norm_vs_gpu_time']:.3f}x "
        f"prime/GPU={r['prime_readonly_norm_vs_gpu_time']:.3f}x "
        f"prime/naive={r['prime_speedup_vs_naive_time']:.3f}x"
    )
