import csv
from pathlib import Path
import matplotlib.pyplot as plt

p = Path("figO_accelsim_realram_prime_mode_summary.csv")

seqs = []
orig = []
hbm2 = []
prime = []
speedup = []

with open(p, newline="") as f:
    for r in csv.DictReader(f):
        seqs.append(int(r["seq_len"]))
        orig.append(int(r["original_cycles"]))
        hbm2.append(int(r["hbm2_coupling_cycles"]))
        prime.append(int(r["prime_mode_cycles"]))
        speedup.append(float(r["prime_speedup_over_hbm2"]))

plt.figure(figsize=(7, 4.2))
plt.plot(seqs, orig, marker="o", label="Original Accel-Sim DRAM")
plt.plot(seqs, hbm2, marker="o", label="Accel-Sim + Ramulator HBM2")
plt.plot(seqs, prime, marker="o", label="Accel-Sim + Ramulator PriME v1")
plt.xlabel("Sequence length")
plt.ylabel("GPU cycles")
plt.title("Figure O: Cycle-Level Accel-Sim + Ramulator PriME Mode")
plt.ylim(bottom=0)
plt.grid(True, linestyle="--", alpha=0.4)
plt.legend()
plt.tight_layout()
plt.savefig("figO_accelsim_realram_prime_mode.png", dpi=300)
plt.savefig("figO_accelsim_realram_prime_mode.svg")
plt.close()

plt.figure(figsize=(7, 4.2))
plt.bar([str(x) for x in seqs], speedup)
plt.axhline(1.0, linestyle="--", linewidth=1)
plt.xlabel("Sequence length")
plt.ylabel("Speedup over HBM2 coupling")
plt.title("Figure O-2: PriME Mode Speedup over HBM2 Coupling")
plt.ylim(bottom=0.95)
plt.grid(True, axis="y", linestyle="--", alpha=0.4)
plt.tight_layout()
plt.savefig("figO2_prime_speedup_over_hbm2.png", dpi=300)
plt.savefig("figO2_prime_speedup_over_hbm2.svg")
plt.close()

print("Wrote figO_accelsim_realram_prime_mode.png/svg")
print("Wrote figO2_prime_speedup_over_hbm2.png/svg")
