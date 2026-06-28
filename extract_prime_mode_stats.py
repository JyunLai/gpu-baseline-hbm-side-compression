import re
from pathlib import Path
import csv

root = Path.home() / "prime-repro"
out = Path("accelsim_realram_prime_smol135m_chunk_stats.csv")

rows = []
for L in [128, 512, 1024, 2048]:
    log = root / "accel_runs" / f"SmolLM2_135M_seq{L}_seed0_sm86" / "accel_sim.log"
    txt = log.read_text(errors="ignore")

    lines = [x for x in txt.splitlines() if "[prime_ramulator_bridge] destroy" in x]
    if not lines:
        rows.append({
            "seq_len": L,
            "status": "missing_destroy_line",
        })
        continue

    line = lines[-1]

    def get_int(name):
        m = re.search(rf"{name}=([0-9]+)", line)
        return int(m.group(1)) if m else -1

    rows.append({
        "seq_len": L,
        "cycle": get_int("cycle"),
        "sent": get_int("sent"),
        "completed": get_int("completed"),
        "prime_chunks_issued": get_int("prime_chunks_issued"),
        "prime_chunks_completed": get_int("prime_chunks_completed"),
        "prime_physical_reads_sent": get_int("prime_physical_reads_sent"),
        "prime_retry_q": get_int("prime_retry_q"),
        "status": "ok",
    })

with open(out, "w", newline="") as f:
    fieldnames = [
        "seq_len",
        "cycle",
        "sent",
        "completed",
        "prime_chunks_issued",
        "prime_chunks_completed",
        "prime_physical_reads_sent",
        "prime_retry_q",
        "status",
    ]
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    for r in rows:
        w.writerow(r)

print(out)
with open(out) as f:
    print(f.read())
