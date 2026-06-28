import csv
from pathlib import Path

def load(path):
    out = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            out[int(r["seq_len"])] = {
                "cycles": int(r["gpu_cycles"]),
                "insn": int(r["gpu_insn"]),
            }
    return out

orig = load("accelsim_smol135m_sm86_once.csv")
hbm2 = load("accelsim_realram_smol135m_ch8.csv")
prime = load("accelsim_realram_prime_smol135m_ch8.csv")

out = Path("figO_accelsim_realram_prime_mode_summary.csv")

with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow([
        "seq_len",
        "original_cycles",
        "hbm2_coupling_cycles",
        "prime_mode_cycles",
        "hbm2_over_original",
        "prime_over_original",
        "prime_speedup_over_hbm2",
        "prime_delta_vs_hbm2_cycles",
        "prime_improvement_vs_hbm2_percent",
        "gpu_insn",
    ])

    for L in sorted(prime):
        orig_c = orig[L]["cycles"]
        hbm2_c = hbm2[L]["cycles"]
        prime_c = prime[L]["cycles"]

        w.writerow([
            L,
            orig_c,
            hbm2_c,
            prime_c,
            hbm2_c / orig_c,
            prime_c / orig_c,
            hbm2_c / prime_c,
            prime_c - hbm2_c,
            (1.0 - prime_c / hbm2_c) * 100.0,
            prime[L]["insn"],
        ])

print(out)
with open(out) as f:
    print(f.read())
