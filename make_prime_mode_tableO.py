import csv
from pathlib import Path

summary = Path("figO_accelsim_realram_prime_mode_summary.csv")
chunk = Path("accelsim_realram_prime_smol135m_memtrace_chunk_stats.csv")

chunk_rows = {}
with open(chunk, newline="") as f:
    for r in csv.DictReader(f):
        chunk_rows[int(r["seq_len"])] = r

out_csv = Path("tableO_prime_mode_validation.csv")
out_md = Path("tableO_prime_mode_validation.md")

rows = []
with open(summary, newline="") as f:
    for r in csv.DictReader(f):
        L = int(r["seq_len"])
        c = chunk_rows[L]
        rows.append({
            "seq_len": L,
            "hbm2_cycles": int(r["hbm2_coupling_cycles"]),
            "prime_cycles": int(r["prime_mode_cycles"]),
            "speedup": float(r["prime_speedup_over_hbm2"]),
            "improvement_pct": float(r["prime_improvement_vs_hbm2_percent"]),
            "logical_chunks": int(c["logical_128b_chunks"]),
            "hbm2_read_bytes": int(c["hbm2_read_bytes"]),
            "prime_read_bytes_est": int(c["prime_read_bytes_est"]),
            "read_reduction_pct": float(c["prime_read_reduction_vs_hbm2"]) * 100.0,
            "gpu_insn": int(r["gpu_insn"]),
            "status": "completed",
        })

with open(out_csv, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=[
        "seq_len",
        "hbm2_cycles",
        "prime_cycles",
        "speedup",
        "improvement_pct",
        "logical_chunks",
        "hbm2_read_bytes",
        "prime_read_bytes_est",
        "read_reduction_pct",
        "gpu_insn",
        "status",
    ])
    w.writeheader()
    for r in rows:
        w.writerow(r)

with open(out_md, "w") as f:
    f.write("| Seq. length | HBM2 coupling cycles | PriME v1 cycles | Speedup over HBM2 | Improvement | Logical 128B chunks | HBM2 read bytes | PriME read bytes est. | Read reduction | Instructions | Status |\n")
    f.write("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|\n")
    for r in rows:
        f.write(
            f"| {r['seq_len']} "
            f"| {r['hbm2_cycles']} "
            f"| {r['prime_cycles']} "
            f"| {r['speedup']:.3f}× "
            f"| {r['improvement_pct']:.2f}% "
            f"| {r['logical_chunks']} "
            f"| {r['hbm2_read_bytes']} "
            f"| {r['prime_read_bytes_est']} "
            f"| {r['read_reduction_pct']:.2f}% "
            f"| {r['gpu_insn']} "
            f"| {r['status']} |\n"
        )

print(out_csv)
print(out_md)
print(out_md.read_text())
