import csv
import matplotlib.pyplot as plt

orig_path = "accelsim_smol135m_sm86_once.csv"
real_path = "accelsim_realram_smol135m_ch8.csv"

def load(path):
    out = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            out[int(r["seq_len"])] = int(r["gpu_cycles"])
    return out

orig = load(orig_path)
real = load(real_path)

seqs = sorted(real)

with open("figN_accelsim_realram_coupling_summary.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["seq_len", "original_cycles", "realram_cycles", "realram_over_original", "delta_cycles"])
    for L in seqs:
        w.writerow([L, orig[L], real[L], real[L] / orig[L], real[L] - orig[L]])

plt.figure(figsize=(7, 4.2))
plt.plot(seqs, [orig[L] for L in seqs], marker="o", label="Original Accel-Sim")
plt.plot(seqs, [real[L] for L in seqs], marker="o", label="Accel-Sim + Ramulator")

plt.xlabel("Sequence length")
plt.ylabel("GPU cycles")
plt.title("Figure N: Cycle-Level Accel-Sim + Ramulator Coupling")
plt.grid(True, linestyle="--", alpha=0.4)
plt.legend()
plt.tight_layout()
plt.savefig("figN_accelsim_realram_coupling.png", dpi=300)
plt.savefig("figN_accelsim_realram_coupling.svg")

print("Wrote figN_accelsim_realram_coupling_summary.csv")
print("Wrote figN_accelsim_realram_coupling.png/svg")
