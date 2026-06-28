#!/usr/bin/env python3
import csv
from pathlib import Path
from collections import defaultdict

GPU_CLOCK_MHZ = float(__import__("os").environ.get("GPU_CLOCK_MHZ", "1132"))
RAM_CLOCK_MHZ = float(__import__("os").environ.get("RAM_CLOCK_MHZ", "1000"))
CH = __import__("os").environ.get("HBM_CHANNELS", "8")

gpu_csv = Path("gpu_baseline/accelsim_fig8_sm86_once.csv")
ram_csv = Path(f"ramulator2.1/results/fig8_ramulator_multich_ch{CH}_once.csv")

out_detail = Path(f"gpu_baseline/fig8_sm86_vs_ramulator_multich_ch{CH}_time.csv")
out_seq = Path(f"gpu_baseline/fig8_sm86_vs_ramulator_multich_ch{CH}_time_seq_avg.csv")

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
        key = (r["model"], int(r["seq_len"]))
        if key not in gpu:
            raise RuntimeError(f"Missing GPU row for {key}")

        gpu_cycles = gpu[key]["gpu_cycles"]
        naive_cycles = float(r["naive_cycles"])
        prime_cycles = float(r["prime_readonly_cycles"])

        gpu_time_ns = gpu_cycles * 1000.0 / GPU_CLOCK_MHZ
        naive_time_ns = naive_cycles * 1000.0 / RAM_CLOCK_MHZ
        prime_time_ns = prime_cycles * 1000.0 / RAM_CLOCK_MHZ

        rows.append({
            "model": r["model"],
            "seq_len": int(r["seq_len"]),
            "seed": int(r["seed"]),
            "num_channels": int(r["num_channels"]),
            "gpu_clock_mhz": GPU_CLOCK_MHZ,
            "ram_clock_mhz": RAM_CLOCK_MHZ,
            "gpu_cycles": gpu_cycles,
            "naive_cycles": naive_cycles,
            "prime_readonly_cycles": prime_cycles,
            "gpu_time_ns": gpu_time_ns,
            "naive_time_ns": naive_time_ns,
            "prime_readonly_time_ns": prime_time_ns,
            "naive_norm_vs_gpu_time": gpu_time_ns / naive_time_ns,
            "prime_readonly_norm_vs_gpu_time": gpu_time_ns / prime_time_ns,
            "prime_speedup_vs_naive_time": naive_time_ns / prime_time_ns,
        })

out_detail.parent.mkdir(parents=True, exist_ok=True)
with open(out_detail, "w", newline="") as f:
    fieldnames = list(rows[0].keys())
    writer = csv.DictWriter(f, fieldnames=fieldnames)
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

    seq_rows.append({
        "seq_len": seq_len,
        "num_models": n,
        "num_channels": int(CH),
        "gpu_clock_mhz": GPU_CLOCK_MHZ,
        "ram_clock_mhz": RAM_CLOCK_MHZ,
        "avg_gpu_cycles": avg("gpu_cycles"),
        "avg_naive_cycles": avg("naive_cycles"),
        "avg_prime_readonly_cycles": avg("prime_readonly_cycles"),
        "avg_gpu_time_ns": avg("gpu_time_ns"),
        "avg_naive_time_ns": avg("naive_time_ns"),
        "avg_prime_readonly_time_ns": avg("prime_readonly_time_ns"),
        "naive_norm_vs_gpu_time": avg("gpu_time_ns") / avg("naive_time_ns"),
        "prime_readonly_norm_vs_gpu_time": avg("gpu_time_ns") / avg("prime_readonly_time_ns"),
        "prime_speedup_vs_naive_time": avg("naive_time_ns") / avg("prime_readonly_time_ns"),
    })

with open(out_seq, "w", newline="") as f:
    fieldnames = list(seq_rows[0].keys())
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(seq_rows)

print(f"Wrote {out_detail}")
print(f"Wrote {out_seq}")
print()
print("=== Sequence-length average, time-normalized ===")
for r in seq_rows:
    print(
        f"seq={r['seq_len']:4d} "
        f"gpu_time={r['avg_gpu_time_ns']:.2f} ns "
        f"naive8_time={r['avg_naive_time_ns']:.2f} ns "
        f"prime8_time={r['avg_prime_readonly_time_ns']:.2f} ns "
        f"naive8/GPU={r['naive_norm_vs_gpu_time']:.3f}x "
        f"prime8/GPU={r['prime_readonly_norm_vs_gpu_time']:.3f}x "
        f"prime8/naive8={r['prime_speedup_vs_naive_time']:.3f}x"
    )
