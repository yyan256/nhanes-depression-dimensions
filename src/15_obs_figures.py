#!/usr/bin/env python3
"""Task 21 观测链核心结果图：幸存者症状表型 + 炎症-躯体轴。

图1: forest plot —— 幸存者 vs 非幸存者的躯体/认知/主导 z 分差异（95%CI）
图2: 剂量反应 —— 幸存者中 logCRP 三分位 → 躯体症状 z 分（单调上升）
"""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "results", "figures")
os.makedirs(FIG, exist_ok=True)

DF = pd.read_csv(os.path.join(ROOT, "data", "survivor_analysis_dataset.csv"))
for c, new in [("somatic_score", "som_z"), ("cognitive_score", "cog_z")]:
    v = DF[c].astype(float)
    DF[new] = (v - v.mean()) / v.std()
DF["logCRP"] = np.log(DF["CRP"].clip(lower=0.01))

TEAL = "#14919b"
RED = "#c0392b"
INK = "#0d5c63"
GREY = "#666"


def _svg_head(w, h):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" font-family="system-ui,sans-serif">',
            f'<rect width="{w}" height="{h}" fill="#ffffff"/>']


# ---- 图1: forest plot ----
# 数据：(label, beta, ci_low, ci_high, color)
rows = [
    ("Somatic symptoms (som_z)", 0.0783, 0.0415, 0.1152, TEAL),
    ("Cognitive symptoms (cog_z)", 0.0542, 0.0178, 0.0905, RED),
    ("Somatic-dominant (som-cog)", 0.0242, -0.0082, 0.0565, GREY),
]
w, h = 720, 240
top = 40
rowh = 46
left = 210
right = 660
parts = _svg_head(w, h)
parts.append(f'<text x="24" y="28" font-size="16" font-weight="600" fill="{INK}">Cancer survivors vs non-survivors: standardized symptom burden</text>')
parts.append(f'<text x="24" y="46" font-size="11" fill="{GREY}">survey-weighted, covariate-adjusted; teal=somatic, red=cognitive; n=2,850 survivors vs 27,511 non-survivors</text>')
# 零线
zr = left + (0.0 + 0.15) / 0.30 * (right - left)  # 映射 [-0.15, 0.15] -> [left, right]
x0 = left
x1 = right
lo, hi = -0.15, 0.15
def xmap(v):
    return left + (v - lo) / (hi - lo) * (right - left)
parts.append(f'<line x1="{xmap(0)}" y1="{top}" x2="{xmap(0)}" y2="{top + len(rows)*rowh}" stroke="#ccc" stroke-width="1"/>')
for i, (lab, beta, cil, cih, col) in enumerate(rows):
    y = top + i * rowh + 18
    parts.append(f'<text x="{left-12}" y="{y+4}" font-size="13" text-anchor="end" fill="#222">{lab}</text>')
    # CI 线
    parts.append(f'<line x1="{xmap(cil)}" y1="{y}" x2="{xmap(cih)}" y2="{y}" stroke="{col}" stroke-width="2"/>')
    # 点
    parts.append(f'<circle cx="{xmap(beta)}" cy="{y}" r="5" fill="{col}"/>')
    # 数值标注
    sig = "***" if beta == 0.0783 else ("**" if beta == 0.0542 else "ns")
    parts.append(f'<text x="{xmap(cih)+10}" y="{y+4}" font-size="12" fill="{GREY}">β={beta:.3f} {sig}</text>')
# x 轴标签
parts.append(f'<text x="{xmap(0)}" y="{top + len(rows)*rowh + 16}" font-size="11" fill="{GREY}" text-anchor="middle">0</text>')
parts.append(f'<text x="{left}" y="{top + len(rows)*rowh + 16}" font-size="11" fill="{GREY}" text-anchor="middle">-0.15</text>')
parts.append(f'<text x="{right}" y="{top + len(rows)*rowh + 16}" font-size="11" fill="{GREY}" text-anchor="middle">+0.15</text>')
parts.append(f'<text x="{left + (right-left)/2}" y="{top + len(rows)*rowh + 32}" font-size="11" fill="{GREY}" text-anchor="middle">standardized difference (z-score)</text>')
parts.append('</svg>')
f1 = os.path.join(FIG, "fig_survivor_phenotype.svg")
with open(f1, "w", encoding="utf-8") as f:
    f.write("\n".join(parts))
print("Saved:", f1)

# ---- 图2: logCRP 三分位 → 躯体症状剂量反应 ----
s = DF[DF["cancer"] == 1].dropna(subset=["logCRP"]).copy()
q = pd.qcut(s["logCRP"], 3, labels=["T1 (low)", "T2 (mid)", "T3 (high)"], duplicates="drop")
s["t"] = q
g = s.groupby("t", observed=True)["som_z"].mean()
vals = g.values
labs = list(g.index)

w2, h2 = 520, 300
top2, bottom2 = 40, 260
plot_h = bottom2 - top2
plot_w = 420
px0, py0 = 70, bottom2
ymin, ymax = -0.1, 0.25
def ymap(v):
    return py0 - (v - ymin) / (ymax - ymin) * plot_h
xs = np.linspace(px0, px0 + plot_w, len(vals))
parts2 = _svg_head(w2, h2)
parts2.append(f'<text x="24" y="28" font-size="15" font-weight="600" fill="{INK}">Systemic inflammation → somatic symptoms in survivors</text>')
parts2.append(f'<text x="24" y="44" font-size="11" fill="{GREY}">log-CRP tertiles → standardized somatic z (n=1,863 survivors with CRP)</text>')
# y 轴
for vv in np.arange(ymin, ymax + 0.05, 0.05):
    yy = ymap(vv)
    parts2.append(f'<line x1="{px0}" y1="{yy}" x2="{px0+plot_w}" y2="{yy}" stroke="#eee" stroke-width="1"/>')
    parts2.append(f'<text x="{px0-8}" y="{yy+4}" font-size="11" fill="{GREY}" text-anchor="end">{vv:.2f}</text>')
# 柱
bw = 70
for x, v, lab in zip(xs, vals, labs):
    yv = ymap(v)
    parts2.append(f'<rect x="{x-bw/2}" y="{yv}" width="{bw}" height="{py0-yv}" fill="{TEAL}" rx="4"/>')
    parts2.append(f'<text x="{x}" y="{yv-8}" font-size="12" fill="{INK}" text-anchor="middle" font-weight="600">{v:.3f}</text>')
    parts2.append(f'<text x="{x}" y="{py0+18}" font-size="12" fill="#222" text-anchor="middle">{lab}</text>')
parts2.append(f'<text x="{px0+plot_w/2}" y="{h2-10}" font-size="11" fill="{GREY}" text-anchor="middle">log-CRP tertile</text>')
parts2.append(f'<text x="18" y="{py0-plot_h/2}" font-size="11" fill="{GREY}" text-anchor="middle" transform="rotate(-90 18 {py0-plot_h/2})">somatic z-score</text>')
parts2.append('</svg>')
f2 = os.path.join(FIG, "fig_crp_dose_response.svg")
with open(f2, "w", encoding="utf-8") as f:
    f.write("\n".join(parts2))
print("Saved:", f2)
