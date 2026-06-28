#!/usr/bin/env python3
import csv
from pathlib import Path

CH = 8
SEED_BEGIN = 0
SEED_END = 9

IN = Path(f"gpu_baseline/fig8_sm86_vs_bankpair_ch{CH}_seed{SEED_BEGIN}_{SEED_END}_decomp_writeback_seq_avg.csv")
OUT = Path(f"gpu_baseline/fig8_sm86_vs_bankpair_ch{CH}_seed{SEED_BEGIN}_{SEED_END}_decomp_writeback.svg")

rows = []
with open(IN, newline="") as f:
    reader = csv.DictReader(f)
    for r in reader:
        rows.append({
            "seq_len": r["seq_len"],
            "gpu": 1.0,
            "naive": float(r["naive_norm_vs_gpu"]),
            "prime_ro": float(r["prime_readonly_norm_vs_gpu"]),
            "prime_decomp": float(r["prime_decomp_norm_vs_gpu"]),
            "prime_wb32": float(r["prime_decomp_wb32_norm_vs_gpu"]),
        })

width = 1100
height = 580
margin_left = 90
margin_right = 40
margin_top = 85
margin_bottom = 95
plot_w = width - margin_left - margin_right
plot_h = height - margin_top - margin_bottom

ymax = max(max(r[k] for k in ["gpu", "naive", "prime_ro", "prime_decomp", "prime_wb32"]) for r in rows)
ymax = max(4.5, ((ymax + 0.49) // 0.5) * 0.5)

group_w = plot_w / len(rows)
bar_w = group_w * 0.12
gap = bar_w * 0.18

def x_for(i, j):
    center = margin_left + group_w * (i + 0.5)
    return center + (j - 2) * (bar_w + gap) - bar_w / 2

def y_for(v):
    return margin_top + plot_h * (1 - v / ymax)

def h_for(v):
    return plot_h * v / ymax

svg = []
svg.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">')
svg.append('<rect width="100%" height="100%" fill="white"/>')

svg.append(f'<text x="{width/2}" y="34" text-anchor="middle" font-family="Arial" font-size="22" font-weight="700">GPU vs. Bank-pair-aware PriME-8ch</text>')
svg.append(f'<text x="{width/2}" y="61" text-anchor="middle" font-family="Arial" font-size="14" fill="#555">Ramulator averaged over seeds 0–9; GPU baseline = 1.0</text>')

x0 = margin_left
y0 = margin_top + plot_h
svg.append(f'<line x1="{x0}" y1="{margin_top}" x2="{x0}" y2="{y0}" stroke="#222" stroke-width="1.5"/>')
svg.append(f'<line x1="{x0}" y1="{y0}" x2="{width-margin_right}" y2="{y0}" stroke="#222" stroke-width="1.5"/>')

v = 0.0
while v <= ymax + 1e-9:
    y = y_for(v)
    svg.append(f'<line x1="{margin_left}" y1="{y}" x2="{width-margin_right}" y2="{y}" stroke="#e6e6e6" stroke-width="1"/>')
    svg.append(f'<text x="{margin_left-12}" y="{y+5}" text-anchor="end" font-family="Arial" font-size="12">{v:.1f}</text>')
    v += 0.5

svg.append(f'<text x="24" y="{margin_top + plot_h/2}" text-anchor="middle" font-family="Arial" font-size="14" transform="rotate(-90 24 {margin_top + plot_h/2})">Normalized performance vs. GPU</text>')

colors = {
    "gpu": "#9a9a9a",
    "naive": "#e39d3c",
    "prime_ro": "#4a78c2",
    "prime_decomp": "#5e9f62",
    "prime_wb32": "#9b6acb",
}

labels = {
    "gpu": "GPU baseline",
    "naive": "Naive HBM 8ch",
    "prime_ro": "PriME read-only",
    "prime_decomp": "PriME + decomp",
    "prime_wb32": "PriME + decomp + wb32",
}

keys = ["gpu", "naive", "prime_ro", "prime_decomp", "prime_wb32"]

for i, r in enumerate(rows):
    for j, key in enumerate(keys):
        val = r[key]
        x = x_for(i, j)
        y = y_for(val)
        h = h_for(val)
        svg.append(f'<rect x="{x}" y="{y}" width="{bar_w}" height="{h}" fill="{colors[key]}"/>')
        svg.append(f'<text x="{x + bar_w/2}" y="{y - 6}" text-anchor="middle" font-family="Arial" font-size="10">{val:.2f}×</text>')

    cx = margin_left + group_w * (i + 0.5)
    svg.append(f'<text x="{cx}" y="{y0 + 30}" text-anchor="middle" font-family="Arial" font-size="13">{r["seq_len"]}</text>')

svg.append(f'<text x="{margin_left + plot_w/2}" y="{height-30}" text-anchor="middle" font-family="Arial" font-size="14">Sequence length</text>')

legend_x = margin_left
legend_y = margin_top + 10
legend_step = 195
for k, key in enumerate(keys):
    x = legend_x + k * legend_step
    svg.append(f'<rect x="{x}" y="{legend_y}" width="14" height="14" fill="{colors[key]}"/>')
    svg.append(f'<text x="{x+20}" y="{legend_y+12}" font-family="Arial" font-size="12">{labels[key]}</text>')

svg.append('</svg>')

OUT.write_text("\n".join(svg))
print(f"Wrote {OUT}")
