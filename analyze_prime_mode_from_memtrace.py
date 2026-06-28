import csv
from pathlib import Path
from collections import Counter

out = Path("accelsim_realram_prime_smol135m_memtrace_chunk_stats.csv")

rows_out = []

for L in [128, 512, 1024, 2048]:
    p = Path(f"accelsim_memtrace_realram_prime_smol135m_seq{L}.csv")
    if not p.exists():
        rows_out.append({
            "seq_len": L,
            "status": "missing_trace",
        })
        continue

    with open(p, newline="") as f:
        rows = list(csv.DictReader(f))

    reads = [r for r in rows if r["is_write"] == "0"]
    writes = [r for r in rows if r["is_write"] == "1"]

    read_32b = len(reads)
    write_parent = len(writes)

    # PriME v1 groups uncompressed 128B logical chunks.
    # Each 128B chunk is modeled as 96B compressed data = 3 x 32B reads.
    chunk_keys = set(int(r["addr"]) // 128 for r in reads)
    logical_chunks = len(chunk_keys)
    prime_physical_32b_reads_est = logical_chunks * 3

    hbm2_read_bytes = read_32b * 32
    prime_read_bytes_est = prime_physical_32b_reads_est * 32

    rows_out.append({
        "seq_len": L,
        "parent_read_reqs": read_32b,
        "parent_write_reqs": write_parent,
        "logical_128b_chunks": logical_chunks,
        "hbm2_read_bytes": hbm2_read_bytes,
        "prime_physical_32b_reads_est": prime_physical_32b_reads_est,
        "prime_read_bytes_est": prime_read_bytes_est,
        "prime_read_reduction_vs_hbm2": 1.0 - (prime_read_bytes_est / hbm2_read_bytes if hbm2_read_bytes else 0),
        "status": "ok",
    })

fieldnames = [
    "seq_len",
    "parent_read_reqs",
    "parent_write_reqs",
    "logical_128b_chunks",
    "hbm2_read_bytes",
    "prime_physical_32b_reads_est",
    "prime_read_bytes_est",
    "prime_read_reduction_vs_hbm2",
    "status",
]

with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    for r in rows_out:
        w.writerow(r)

print(out)
with open(out) as f:
    print(f.read())
