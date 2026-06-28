#!/usr/bin/env python3
import csv
import re
from pathlib import Path
from collections import Counter

OUT = Path("memtraces/accelsim_memtrace_summary.csv")

SEQ_RE = re.compile(r"accelsim_memtrace_smol135m_seq(\d+)\.csv$")

def is_trace_file(path):
    return SEQ_RE.match(path.name) is not None

TRACES = sorted(
    [p for p in Path("memtraces").glob("accelsim_memtrace_smol135m_seq*.csv") if is_trace_file(p)],
    key=lambda p: int(SEQ_RE.match(p.name).group(1))
)

def parse_seq(path):
    m = SEQ_RE.match(path.name)
    if not m:
        raise ValueError(f"not a trace file: {path}")
    return int(m.group(1))

def analyze(path):
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            rows.append(r)

    seq_len = parse_seq(path)
    expected_bytes = seq_len * 576 * 2
    expected_32b = expected_bytes // 32

    reads = [r for r in rows if r["is_write"] == "0"]
    writes = [r for r in rows if r["is_write"] == "1"]

    data_sizes = Counter(r["data_size"] for r in rows)
    dram_ids = Counter(r["dram_id"] for r in rows)

    cycles = [int(r["cycle"]) for r in rows] if rows else [0]
    addrs = [int(r["addr"]) for r in rows] if rows else [0]

    return {
        "trace": str(path),
        "seq_len": seq_len,
        "num_requests": len(rows),
        "num_reads": len(reads),
        "num_writes": len(writes),
        "expected_embedding_bytes": expected_bytes,
        "expected_32b_reads": expected_32b,
        "request_count_over_expected": len(rows) / expected_32b if expected_32b else 0,
        "unique_dram_ids": len(dram_ids),
        "cycle_min": min(cycles),
        "cycle_max": max(cycles),
        "cycle_span": max(cycles) - min(cycles),
        "addr_min_hex": hex(min(addrs)),
        "addr_max_hex": hex(max(addrs)),
        "data_size_distribution": dict(data_sizes),
        "dram_id_distribution": dict(dram_ids),
    }

def main():
    if not TRACES:
        raise SystemExit("ERROR: no memory trace files found under memtraces/")

    print("Found trace files:")
    for p in TRACES:
        print(" ", p)
    print()

    OUT.parent.mkdir(parents=True, exist_ok=True)

    rows = [analyze(p) for p in TRACES]

    fieldnames = [
        "trace",
        "seq_len",
        "num_requests",
        "num_reads",
        "num_writes",
        "expected_embedding_bytes",
        "expected_32b_reads",
        "request_count_over_expected",
        "unique_dram_ids",
        "cycle_min",
        "cycle_max",
        "cycle_span",
        "addr_min_hex",
        "addr_max_hex",
        "data_size_distribution",
        "dram_id_distribution",
    ]

    with open(OUT, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {OUT}")
    print()
    print("seq_len,num_requests,expected_32b_reads,ratio,reads,writes,cycle_span,unique_dram_ids")
    for r in rows:
        print(
            f"{r['seq_len']},"
            f"{r['num_requests']},"
            f"{r['expected_32b_reads']},"
            f"{r['request_count_over_expected']:.6f},"
            f"{r['num_reads']},"
            f"{r['num_writes']},"
            f"{r['cycle_span']},"
            f"{r['unique_dram_ids']}"
        )

if __name__ == "__main__":
    main()
