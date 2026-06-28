#!/usr/bin/env python3
import csv
from pathlib import Path
from collections import defaultdict

ROOT = Path.home() / "prime-repro"

gpu_csv = ROOT / "gpu_baseline" / "accelsim_fig8_sm86_once.csv"
ram_csv = ROOT / "ramulator2.1" / "results" / "fig8_ramulator_100seed_avg.csv"
out_csv = ROOT / "gpu_baseline" / "fig8_sm86_vs_ramulator_readonly.csv"
seq_out_csv = ROOT / "gpu_baseline" / "fig8_sm86_vs_ramulator_readonly_seq_avg.csv"

if not gpu_csv.exists():
    raise FileNotFoundError(gpu_csv)
if not ram_csv.exists():
    raise FileNotFoundError(ram_csv)

gpu = {}
with gpu_csv.open() as f:
    reader = csv.DictReader(f)
    for r in reader:
        key = (r["model"], int(r["seq_len"]))
        gpu[key] = {
            "gpu_cycles": float(r["gpu_cycles"]),
            "gpu_insn": float(r["gpu_insn"]),
            "seed": int(r["seed"]),
            "vocab_size": int(r["vocab_size"]),
            "hidden_dim": int(r["hidden_dim"]),
        }

ram = {}
with ram_csv.open() as f:
    reader = csv.DictReader(f)
    for r in reader:
        key = (r["model"], int(r["seq_len"]))
        ram[key] = {
            "num_runs": int(r["num_runs"]),
            "avg_naive_cycles": float(r["avg_naive_cycles"]),
            "avg_prime_readonly_cycles": float(r["avg_prime_readonly_cycles"]),
        }

rows = []
for key in sorted(gpu.keys(), key=lambda x: (x[1], x[0])):
    if key not in ram:
        print(f"[WARN] missing Ramulator result for {key}")
        continue

    model, seq_len = key
    g = gpu[key]
    m = ram[key]

    gpu_cycles = g["gpu_cycles"]
    naive_cycles = m["avg_naive_cycles"]
    prime_cycles = m["avg_prime_readonly_cycles"]

    rows.append({
        "model": model,
        "seq_len": seq_len,
        "gpu_seed": g["seed"],
        "ram_num_runs": m["num_runs"],
        "vocab_size": g["vocab_size"],
        "hidden_dim": g["hidden_dim"],
        "gpu_cycles": gpu_cycles,
        "gpu_insn": g["gpu_insn"],
        "ram_naive_cycles": naive_cycles,
        "ram_prime_readonly_cycles": prime_cycles,
        "naive_norm_vs_gpu_raw_cycles": gpu_cycles / naive_cycles,
        "prime_readonly_norm_vs_gpu_raw_cycles": gpu_cycles / prime_cycles,
        "prime_speedup_vs_naive_ramulator": naive_cycles / prime_cycles,
    })

with out_csv.open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)

seq_groups = defaultdict(list)
for r in rows:
    seq_groups[int(r["seq_len"])].append(r)

seq_rows = []
for seq_len in sorted(seq_groups):
    group = seq_groups[seq_len]
    n = len(group)

    def avg(name):
        return sum(float(x[name]) for x in group) / n

    seq_rows.append({
        "seq_len": seq_len,
        "num_models": n,
        "avg_gpu_cycles": avg("gpu_cycles"),
        "avg_ram_naive_cycles": avg("ram_naive_cycles"),
        "avg_ram_prime_readonly_cycles": avg("ram_prime_readonly_cycles"),
        "naive_norm_vs_gpu_raw_cycles": avg("gpu_cycles") / avg("ram_naive_cycles"),
        "prime_readonly_norm_vs_gpu_raw_cycles": avg("gpu_cycles") / avg("ram_prime_readonly_cycles"),
        "prime_speedup_vs_naive_ramulator": avg("ram_naive_cycles") / avg("ram_prime_readonly_cycles"),
    })

with seq_out_csv.open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(seq_rows[0].keys()))
    writer.writeheader()
    writer.writerows(seq_rows)

print(f"[DONE] wrote {out_csv}")
print(f"[DONE] wrote {seq_out_csv}")

print()
print("=== Sequence-length average ===")
for r in seq_rows:
    print(
        f"seq={r['seq_len']:4d} "
        f"gpu={r['avg_gpu_cycles']:.1f} "
        f"naive={r['avg_ram_naive_cycles']:.1f} "
        f"prime={r['avg_ram_prime_readonly_cycles']:.1f} "
        f"naive/GPU={r['naive_norm_vs_gpu_raw_cycles']:.3f}x "
        f"prime/GPU={r['prime_readonly_norm_vs_gpu_raw_cycles']:.3f}x "
        f"prime/naive={r['prime_speedup_vs_naive_ramulator']:.3f}x"
    )
