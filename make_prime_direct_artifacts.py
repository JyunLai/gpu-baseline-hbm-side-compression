import csv
from pathlib import Path
import matplotlib.pyplot as plt

def load_cycles(path):
    out = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            out[int(r["seq_len"])] = {
                "cycles": int(r["gpu_cycles"]),
                "insn": int(r["gpu_insn"]),
            }
    return out

def analyze_memtrace(seq_len):
    p = Path(f"accelsim_memtrace_realram_prime_direct_smol135m_seq{seq_len}.csv")
    if not p.exists():
        return {
            "parent_read_reqs": -1,
            "parent_write_reqs": -1,
            "logical_128b_chunks": -1,
            "hbm2_read_bytes": -1,
            "prime_subreads_est": -1,
            "prime_read_bytes_est": -1,
            "read_reduction_pct": -1.0,
            "status": "missing_trace",
        }

    with open(p, newline="") as f:
        rows = list(csv.DictReader(f))

    reads = [r for r in rows if r["is_write"] == "0"]
    writes = [r for r in rows if r["is_write"] == "1"]

    chunk_keys = set(int(r["addr"]) // 128 for r in reads)

    parent_read_reqs = len(reads)
    parent_write_reqs = len(writes)
    logical_chunks = len(chunk_keys)

    hbm2_read_bytes = parent_read_reqs * 32
    prime_subreads_est = logical_chunks * 3
    prime_read_bytes_est = prime_subreads_est * 32

    if hbm2_read_bytes > 0:
        read_reduction_pct = (1.0 - prime_read_bytes_est / hbm2_read_bytes) * 100.0
    else:
        read_reduction_pct = 0.0

    return {
        "parent_read_reqs": parent_read_reqs,
        "parent_write_reqs": parent_write_reqs,
        "logical_128b_chunks": logical_chunks,
        "hbm2_read_bytes": hbm2_read_bytes,
        "prime_subreads_est": prime_subreads_est,
        "prime_read_bytes_est": prime_read_bytes_est,
        "read_reduction_pct": read_reduction_pct,
        "status": "ok",
    }

orig = load_cycles("accelsim_smol135m_sm86_once.csv")
hbm2 = load_cycles("accelsim_realram_smol135m_ch8.csv")
prime_v1 = load_cycles("accelsim_realram_prime_smol135m_ch8.csv")
prime_direct = load_cycles("accelsim_realram_prime_direct_smol135m_ch8.csv")

seqs = sorted(prime_direct)

summary_csv = Path("figP_primehbm12_direct_coupling_summary.csv")
table_csv = Path("tableP_primehbm12_direct_validation.csv")
table_md = Path("tableP_primehbm12_direct_validation.md")
mem_csv = Path("accelsim_realram_prime_direct_smol135m_memtrace_chunk_stats.csv")

rows = []
mem_rows = []

for L in seqs:
    m = analyze_memtrace(L)

    o = orig[L]["cycles"]
    h = hbm2[L]["cycles"]
    v1 = prime_v1[L]["cycles"]
    d = prime_direct[L]["cycles"]

    row = {
        "seq_len": L,
        "original_cycles": o,
        "hbm2_coupling_cycles": h,
        "prime_v1_bridge_cycles": v1,
        "primehbm12_direct_cycles": d,
        "hbm2_over_original": h / o,
        "prime_v1_speedup_over_hbm2": h / v1,
        "primehbm12_direct_speedup_over_hbm2": h / d,
        "primehbm12_direct_speedup_over_prime_v1": v1 / d,
        "primehbm12_direct_delta_vs_hbm2_cycles": d - h,
        "primehbm12_direct_improvement_vs_hbm2_percent": (1.0 - d / h) * 100.0,
        "gpu_insn": prime_direct[L]["insn"],
    }
    rows.append(row)

    mem_rows.append({
        "seq_len": L,
        **m,
    })

with open(summary_csv, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

with open(mem_csv, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(mem_rows[0].keys()))
    w.writeheader()
    w.writerows(mem_rows)

table_rows = []
for r, m in zip(rows, mem_rows):
    table_rows.append({
        "seq_len": r["seq_len"],
        "hbm2_cycles": r["hbm2_coupling_cycles"],
        "prime_v1_cycles": r["prime_v1_bridge_cycles"],
        "primehbm12_direct_cycles": r["primehbm12_direct_cycles"],
        "direct_speedup_over_hbm2": r["primehbm12_direct_speedup_over_hbm2"],
        "direct_improvement_pct": r["primehbm12_direct_improvement_vs_hbm2_percent"],
        "logical_128b_chunks": m["logical_128b_chunks"],
        "prime_subreads_est": m["prime_subreads_est"],
        "read_reduction_pct": m["read_reduction_pct"],
        "gpu_insn": r["gpu_insn"],
        "status": "completed",
    })

with open(table_csv, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(table_rows[0].keys()))
    w.writeheader()
    w.writerows(table_rows)

with open(table_md, "w") as f:
    f.write("| Seq. length | HBM2 coupling cycles | PriME v1 bridge cycles | PrimeHBM12 direct cycles | Direct speedup over HBM2 | Direct improvement | Logical 128B chunks | Prime subreads est. | Read reduction | Instructions | Status |\n")
    f.write("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|\n")
    for r in table_rows:
        f.write(
            f"| {r['seq_len']} "
            f"| {r['hbm2_cycles']} "
            f"| {r['prime_v1_cycles']} "
            f"| {r['primehbm12_direct_cycles']} "
            f"| {r['direct_speedup_over_hbm2']:.3f}× "
            f"| {r['direct_improvement_pct']:.2f}% "
            f"| {r['logical_128b_chunks']} "
            f"| {r['prime_subreads_est']} "
            f"| {r['read_reduction_pct']:.2f}% "
            f"| {r['gpu_insn']} "
            f"| {r['status']} |\n"
        )

# Figure P: absolute cycles
plt.figure(figsize=(7, 4.2))
plt.plot(seqs, [orig[L]["cycles"] for L in seqs], marker="o", label="Original Accel-Sim DRAM")
plt.plot(seqs, [hbm2[L]["cycles"] for L in seqs], marker="o", label="Accel-Sim + Ramulator HBM2")
plt.plot(seqs, [prime_v1[L]["cycles"] for L in seqs], marker="o", label="PriME v1 bridge")
plt.plot(seqs, [prime_direct[L]["cycles"] for L in seqs], marker="o", label="PrimeHBM12 direct")
plt.xlabel("Sequence length")
plt.ylabel("GPU cycles")
plt.title("Figure P: Cycle-Level Accel-Sim + PrimeHBM12 Direct Coupling")
plt.ylim(bottom=0)
plt.grid(True, linestyle="--", alpha=0.4)
plt.legend()
plt.tight_layout()
plt.savefig("figP_primehbm12_direct_coupling.png", dpi=300)
plt.savefig("figP_primehbm12_direct_coupling.svg")
plt.close()

# Figure P-2: direct speedup over HBM2
plt.figure(figsize=(7, 4.2))
plt.bar([str(L) for L in seqs], [hbm2[L]["cycles"] / prime_direct[L]["cycles"] for L in seqs])
plt.axhline(1.0, linestyle="--", linewidth=1)
plt.xlabel("Sequence length")
plt.ylabel("Speedup over HBM2 coupling")
plt.title("Figure P-2: PrimeHBM12 Direct Speedup over HBM2 Coupling")
plt.ylim(bottom=0.95)
plt.grid(True, axis="y", linestyle="--", alpha=0.4)
plt.tight_layout()
plt.savefig("figP2_primehbm12_direct_speedup_over_hbm2.png", dpi=300)
plt.savefig("figP2_primehbm12_direct_speedup_over_hbm2.svg")
plt.close()

print("Wrote:")
for p in [
    summary_csv,
    mem_csv,
    table_csv,
    table_md,
    Path("figP_primehbm12_direct_coupling.png"),
    Path("figP_primehbm12_direct_coupling.svg"),
    Path("figP2_primehbm12_direct_speedup_over_hbm2.png"),
    Path("figP2_primehbm12_direct_speedup_over_hbm2.svg"),
]:
    print(" ", p)

print()
print(table_md.read_text())
