import csv
from pathlib import Path
import matplotlib.pyplot as plt

orig_path = Path("accelsim_smol135m_sm86_once.csv")
real_path = Path("accelsim_realram_smol135m_ch8.csv")

out_summary = Path("figN_accelsim_realram_coupling_summary.csv")
out_table_csv = Path("tableN_cycle_level_coupling_validation.csv")
out_table_md = Path("tableN_cycle_level_coupling_validation.md")

figN_png = Path("figN_accelsim_realram_coupling.png")
figN_svg = Path("figN_accelsim_realram_coupling.svg")
figN2_png = Path("figN2_accelsim_realram_overhead_ratio.png")
figN2_svg = Path("figN2_accelsim_realram_overhead_ratio.svg")

def load(path):
    out = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            seq = int(r["seq_len"])
            out[seq] = {
                "gpu_cycles": int(r["gpu_cycles"]),
                "gpu_insn": int(r["gpu_insn"]),
                "vocab_size": int(r["vocab_size"]),
                "hidden_dim": int(r["hidden_dim"]),
                "model": r["model"],
                "seed": int(r["seed"]),
            }
    return out

orig = load(orig_path)
real = load(real_path)
seqs = sorted(real)

trace_lines = {}
for L in seqs:
    p = Path(f"accelsim_memtrace_realram_smol135m_seq{L}.csv")
    if p.exists():
        with open(p) as f:
            trace_lines[L] = sum(1 for _ in f)
    else:
        trace_lines[L] = -1

rows = []
for L in seqs:
    o = orig[L]["gpu_cycles"]
    r = real[L]["gpu_cycles"]
    ratio = r / o
    delta = r - o
    overhead_pct = (ratio - 1.0) * 100.0
    rows.append({
        "seq_len": L,
        "original_cycles": o,
        "realram_cycles": r,
        "realram_over_original": ratio,
        "delta_cycles": delta,
        "overhead_percent": overhead_pct,
        "gpu_insn": real[L]["gpu_insn"],
        "memtrace_lines": trace_lines[L],
        "status": "completed",
    })

with open(out_summary, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=[
        "seq_len",
        "original_cycles",
        "realram_cycles",
        "realram_over_original",
        "delta_cycles",
        "overhead_percent",
    ])
    w.writeheader()
    for x in rows:
        w.writerow({k: x[k] for k in w.fieldnames})

with open(out_table_csv, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=[
        "seq_len",
        "original_cycles",
        "realram_cycles",
        "realram_over_original",
        "delta_cycles",
        "overhead_percent",
        "gpu_insn",
        "memtrace_lines",
        "status",
    ])
    w.writeheader()
    for x in rows:
        w.writerow(x)

with open(out_table_md, "w") as f:
    f.write("| Seq. length | Original Accel-Sim cycles | Accel-Sim + Ramulator cycles | Overhead | Delta cycles | Instructions | Memtrace lines | Status |\n")
    f.write("|---:|---:|---:|---:|---:|---:|---:|---|\n")
    for x in rows:
        f.write(
            f"| {x['seq_len']} "
            f"| {x['original_cycles']} "
            f"| {x['realram_cycles']} "
            f"| {x['overhead_percent']:.2f}% "
            f"| {x['delta_cycles']} "
            f"| {x['gpu_insn']} "
            f"| {x['memtrace_lines']} "
            f"| {x['status']} |\n"
        )

# Figure N: absolute cycles
plt.figure(figsize=(7, 4.2))
plt.plot(seqs, [orig[L]["gpu_cycles"] for L in seqs], marker="o", label="Original Accel-Sim DRAM")
plt.plot(seqs, [real[L]["gpu_cycles"] for L in seqs], marker="o", label="Accel-Sim + Ramulator HBM2")
plt.xlabel("Sequence length")
plt.ylabel("GPU cycles")
plt.title("Figure N: Cycle-Level Accel-Sim + Ramulator Coupling")
plt.ylim(bottom=0)
plt.grid(True, linestyle="--", alpha=0.4)
plt.legend()
plt.tight_layout()
plt.savefig(figN_png, dpi=300)
plt.savefig(figN_svg)
plt.close()

# Figure N-2: overhead ratio
plt.figure(figsize=(7, 4.2))
plt.bar([str(L) for L in seqs], [real[L]["gpu_cycles"] / orig[L]["gpu_cycles"] for L in seqs])
plt.xlabel("Sequence length")
plt.ylabel("Real-Ramulator / Original cycles")
plt.title("Figure N-2: Cycle-Level Coupling Overhead Ratio")
plt.ylim(bottom=1.0)
plt.grid(True, axis="y", linestyle="--", alpha=0.4)
plt.tight_layout()
plt.savefig(figN2_png, dpi=300)
plt.savefig(figN2_svg)
plt.close()

print("Wrote:")
for p in [out_summary, out_table_csv, out_table_md, figN_png, figN_svg, figN2_png, figN2_svg]:
    print(" ", p)
