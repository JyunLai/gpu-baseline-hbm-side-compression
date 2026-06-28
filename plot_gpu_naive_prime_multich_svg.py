#!/usr/bin/env python3
import csv
from pathlib import Path

CH = 8
IN = Path(f"gpu_baseline/fig8_sm86_vs_ramulator_multich_ch{CH}_time_seq_avg.csv")
OUT = Path(f"gpu_baseline/fig8_sm86_vs_ramulator_multich_ch{CH}_time_seq_avg.svg")

rows = []
with open(IN, newline="") as f:
    reader = csv.DictReader(f)
    for r in reader:
        rows.append({
            "seq_len": r["seq_len"],
            "gpu": 1.0,
            "naive": float(r["naive_norm_vs_gpu_time"]),
            "prime": float(r["prime_readonly_norm_vs_gpu_time"]),
        })

width = 900
height = 520
margin_left = 90
margin_right = 40
margin_top = 70
margin_bottom = 90
plot_w = width - margin_left - margin_right
plot_h = height - margin_top - margin_bottom

ymax = max(max(r["gpu"], r["naive"], r["prime"]) for r in rows)
ymax = max(4.0, ((ymax + 0.49) // 0.5) * 0.5)

group_w = plot_w / len(rows)
bar_w = group_w * 0.18
gap = bar_w * 0.25

def x_for(i, j):
    center = margin_left + group_w * (i + 0.5)
    return center + (j - 1) * (bar_w + gap) - bar_w / 2

def y_for(v):
    return margin_top + plot_h * (1 - v / ymax)

def h_for(v):
    return plot_h * v / ymax

svg = []
svg.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">')
svg.append('<rect width="100%" height="100%" fill="white"/>')

svg.append(f'<text x="{width/2}" y="32" text-anchor="middle" font-family="Arial" font-size="22" font-weight="700">GPU Baseline vs. Naive-8ch vs. PriME-readonly-8ch</text>')
svg.append(f'<text x="{width/2}" y="56" text-anchor="middle" font-family="Arial" font-size="14" fill="#555">Time-normalized performance, GPU baseline = 1.0</text>')

# axes
x0 = margin_left
y0 = margin_top + plot_h
svg.append(f'<line x1="{x0}" y1="{margin_top}" x2="{x0}" y2="{y0}" stroke="#222" stroke-width="1.5"/>')
svg.append(f'<line x1="{x0}" y1="{y0}" x2="{width-margin_right}" y2="{y0}" stroke="#222" stroke-width="1.5"/>')

# grid and y labels
tick = 0.5
v = 0.0
while v <= ymax + 1e-9:
    y = y_for(v)
    svg.append(f'<line x1="{margin_left}" y1="{y}" x2="{width-margin_right}" y2="{y}" stroke="#e6e6e6" stroke-width="1"/>')
    svg.append(f'<text x="{margin_left-12}" y="{y+5}" text-anchor="end" font-family="Arial" font-size="12">{v:.1f}</text>')
    v += tick

# y-axis label
svg.append(f'<text x="24" y="{margin_top + plot_h/2}" text-anchor="middle" font-family="Arial" font-size="14" transform="rotate(-90 24 {margin_top + plot_h/2})">Normalized performance vs. GPU</text>')

colors = {
    "gpu": "#9a9a9a",
    "naive": "#e39d3c",
    "prime": "#4a78c2",
}
labels = {
    "gpu": "GPU baseline",
    "naive": "Naive HBM 8ch",
    "prime": "PriME-readonly 8ch",
}

for i, r in enumerate(rows):
    for j, key in enumerate(["gpu", "naive", "prime"]):
        v = r[key]
        x = x_for(i, j)
        y = y_for(v)
        h = h_for(v)
        svg.append(f'<rect x="{x}" y="{y}" width="{bar_w}" height="{h}" fill="{colors[key]}"/>')
        svg.append(f'<text x="{x + bar_w/2}" y="{y - 6}" text-anchor="middle" font-family="Arial" font-size="11">{v:.2f}×</text>')

    cx = margin_left + group_w * (i + 0.5)
    svg.append(f'<text x="{cx}" y="{y0 + 28}" text-anchor="middle" font-family="Arial" font-size="13">{r["seq_len"]}</text>')

svg.append(f'<text x="{margin_left + plot_w/2}" y="{height-28}" text-anchor="middle" font-family="Arial" font-size="14">Sequence length</text>')

# legend
legend_x = margin_left + 20
legend_y = margin_top + 10
for k, key in enumerate(["gpu", "naive", "prime"]):
    x = legend_x + k * 190
    svg.append(f'<rect x="{x}" y="{legend_y}" width="16" height="16" fill="{colors[key]}"/>')
    svg.append(f'<text x="{x+24}" y="{legend_y+13}" font-family="Arial" font-size="13">{labels[key]}</text>')

svg.append('</svg>')

OUT.write_text("\n".join(svg))
print(f"Wrote {OUT}")
