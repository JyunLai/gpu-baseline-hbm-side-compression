#!/usr/bin/env python3
import csv
from pathlib import Path

ROOT = Path.home() / "prime-repro"
IN_CSV = ROOT / "gpu_baseline" / "fig8_sm86_vs_ramulator_readonly_time_seq_avg.csv"
OUT_SVG = ROOT / "gpu_baseline" / "fig8_sm86_vs_ramulator_readonly_time_seq_avg.svg"

rows = []
with IN_CSV.open() as f:
    reader = csv.DictReader(f)
    for r in reader:
        rows.append({
            "seq_len": r["seq_len"],
            "GPU": 1.0,
            "Naive": float(r["naive_norm_vs_gpu_time"]),
            "PriME-readonly": float(r["prime_readonly_norm_vs_gpu_time"]),
        })

# Canvas
W, H = 920, 520
margin_l, margin_r = 90, 30
margin_t, margin_b = 60, 90
plot_w = W - margin_l - margin_r
plot_h = H - margin_t - margin_b

# Y axis scale
ymax = 1.1

def y_map(v):
    return margin_t + plot_h * (1 - v / ymax)

def rect(x, y, w, h, fill, stroke="none"):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" stroke="{stroke}"/>'

svg = []
svg.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
svg.append('<rect width="100%" height="100%" fill="white"/>')

# Title
svg.append(f'<text x="{W/2}" y="28" text-anchor="middle" font-family="Arial" font-size="20" font-weight="bold">GPU Baseline vs. Naive vs. PriME-readonly (Time-normalized)</text>')
svg.append(f'<text x="{W/2}" y="50" text-anchor="middle" font-family="Arial" font-size="12" fill="#555">SM86 Accel-Sim GPU baseline + Ramulator2.1 read-only PriME approximation</text>')

# Axes
x0 = margin_l
y0 = margin_t + plot_h
svg.append(f'<line x1="{x0}" y1="{margin_t}" x2="{x0}" y2="{y0}" stroke="black" stroke-width="1.2"/>')
svg.append(f'<line x1="{x0}" y1="{y0}" x2="{W-margin_r}" y2="{y0}" stroke="black" stroke-width="1.2"/>')

# Y grid / ticks
ticks = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
for t in ticks:
    yy = y_map(t)
    svg.append(f'<line x1="{x0}" y1="{yy:.1f}" x2="{W-margin_r}" y2="{yy:.1f}" stroke="#dddddd" stroke-width="1"/>')
    svg.append(f'<text x="{x0-10}" y="{yy+4:.1f}" text-anchor="end" font-family="Arial" font-size="12">{t:.1f}</text>')

# Bars
group_w = plot_w / len(rows)
bar_w = 42
colors = {
    "GPU": "#999999",
    "Naive": "#e39d3c",
    "PriME-readonly": "#4a78c2",
}

for i, r in enumerate(rows):
    cx = margin_l + group_w * i + group_w / 2

    values = [
        ("GPU", r["GPU"], cx - 1.5 * bar_w - 8),
        ("Naive", r["Naive"], cx - 0.5 * bar_w),
        ("PriME-readonly", r["PriME-readonly"], cx + 0.5 * bar_w + 8),
    ]

    for label, val, x in values:
        yy = y_map(val)
        hh = y0 - yy
        svg.append(rect(x, yy, bar_w, hh, colors[label]))
        text = f"{val:.2f}" if label != "GPU" else "1.00"
        svg.append(f'<text x="{x + bar_w/2:.1f}" y="{yy-6:.1f}" text-anchor="middle" font-family="Arial" font-size="12">{text}</text>')

    # x tick label
    svg.append(f'<text x="{cx:.1f}" y="{y0+24}" text-anchor="middle" font-family="Arial" font-size="13">{r["seq_len"]}</text>')

# Axis labels
svg.append(f'<text x="{W/2}" y="{H-32}" text-anchor="middle" font-family="Arial" font-size="15">Sequence Length</text>')
svg.append(f'<text x="28" y="{H/2}" text-anchor="middle" font-family="Arial" font-size="15" transform="rotate(-90 28 {H/2})">Normalized Performance vs. GPU</text>')

# Legend
legend_x = W - 255
legend_y = 82

svg.append(rect(legend_x, legend_y, 16, 16, colors["GPU"]))
svg.append(f'<text x="{legend_x+24}" y="{legend_y+13}" font-family="Arial" font-size="13">GPU baseline</text>')

svg.append(rect(legend_x, legend_y+26, 16, 16, colors["Naive"]))
svg.append(f'<text x="{legend_x+24}" y="{legend_y+39}" font-family="Arial" font-size="13">Naive FP16 HBM</text>')

svg.append(rect(legend_x, legend_y+52, 16, 16, colors["PriME-readonly"]))
svg.append(f'<text x="{legend_x+24}" y="{legend_y+65}" font-family="Arial" font-size="13">PriME compressed read-only</text>')

# Footer
svg.append(f'<text x="{W/2}" y="{H-8}" text-anchor="middle" font-family="Arial" font-size="10" fill="#666">GPU=1.0; Naive and PriME are computed as GPU_time / target_time</text>')

svg.append('</svg>')

OUT_SVG.write_text("\n".join(svg), encoding="utf-8")
print(f"Wrote {OUT_SVG}")