#!/usr/bin/env python3
"""生成论文图表（纯 matplotlib，若不可用则输出 SVG）。

图1: 营养素对躯体 vs 认知维度标准化回归系数对比（森林图式）
图2: 维度差异化效应（diff_z）FDR 显著性
图3: 可解释性排列重要性 躯体 vs 认知 对比
"""
import os
import csv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAB = os.path.join(ROOT, "results", "tables")
FIG = os.path.join(ROOT, "results", "figures")
os.makedirs(FIG, exist_ok=True)


def read_csv(p):
    with open(p, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def svg_forest(data, xlabel, title, fname, w=760, rowh=26):
    n = len(data)
    left, right = 300, w - 60
    top = 70
    h = top + n * rowh + 60
    xs = [float(d[1]) for d in data]
    xmin, xmax = min(xs + [0]) * 1.3, max(xs + [0]) * 1.3
    if xmin == xmax:
        xmax = xmin + 1
    def sx(v):
        return left + (v - xmin) / (xmax - xmin) * (right - left)
    zero = sx(0)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" '
             f'font-family="system-ui,sans-serif">']
    parts.append(f'<rect width="{w}" height="{h}" fill="#ffffff"/>')
    parts.append(f'<text x="24" y="34" font-size="16" font-weight="600" fill="#0d5c63">{esc(title)}</text>')
    parts.append(f'<text x="24" y="54" font-size="12" fill="#666">{esc(xlabel)}</text>')
    parts.append(f'<line x1="{zero:.1f}" y1="{top-10}" x2="{zero:.1f}" y2="{top+n*rowh}" stroke="#999" stroke-dasharray="4 3"/>')
    for i, (name, val, p, q) in enumerate(data):
        y = top + i * rowh + 10
        parts.append(f'<text x="{left-10}" y="{y+4}" font-size="12" text-anchor="end" fill="#222">{esc(name)}</text>')
        sig = (q is not None and q < 0.05)
        color = "#c0392b" if sig else "#14919b"
        xi = sx(float(val))
        parts.append(f'<line x1="{zero:.1f}" y1="{y}" x2="{xi:.1f}" y2="{y}" stroke="{color}" stroke-width="2"/>')
        parts.append(f'<circle cx="{xi:.1f}" cy="{y}" r="4" fill="{color}"/>')
        lbl = f"{float(val):+.4f}" + (" *" if sig else "")
        parts.append(f'<text x="{right+4}" y="{y+4}" font-size="11" fill="{color}">{lbl}</text>')
    parts.append('</svg>')
    with open(os.path.join(FIG, fname), "w", encoding="utf-8") as f:
        f.write("\n".join(parts))


def main():
    dd = read_csv(os.path.join(TAB, "dimension_diff_results.csv"))
    pi = read_csv(os.path.join(TAB, "permutation_importance.csv"))

    # 图1: 躯体 vs 认知 标准化系数（并列展示两组点，用 diff 表已有 som/cog beta）
    som = [(r["nutrient"], float(r["beta_som"]), float(r["p_som"]), None) for r in dd]
    cog = [(r["nutrient"], float(r["beta_cog"]), float(r["p_cog"]), None) for r in dd]
    svg_forest(sorted(som, key=lambda d: -abs(d[1])),
               "Standardized β (per SD nutrient density)",
               "图1a 营养素与躯体维度关联", "fig1a_somatic.svg")
    svg_forest(sorted(cog, key=lambda d: -abs(d[1])),
               "Standardized β (per SD nutrient density)",
               "图1b 营养素与认知-情感维度关联", "fig1b_cognitive.svg")

    # 图2: 差异化效应 diff_z，标注FDR
    diff = [(r["nutrient"], float(r["beta_diff"]), float(r["p_diff"]), float(r["q_diff"])) for r in dd]
    svg_forest(sorted(diff, key=lambda d: float(r["q_diff"]) if False else -abs(d[1])),
               "β_diff = cognitive_z − somatic_z  (* = FDR q<0.05)",
               "图2 营养素效应的维度差异（认知−躯体）", "fig2_dimension_diff.svg")

    # 图3: 排列重要性对比（文本表，便于核对）
    lines = ["feature,imp_somatic,imp_cognitive,delta(som-cog)"]
    for r in pi:
        a, b = float(r["imp_somatic"]), float(r["imp_cognitive"])
        lines.append(f"{r['feature']},{a:.4f},{b:.4f},{a-b:+.4f}")
    with open(os.path.join(TAB, "importance_comparison.csv"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print("Figures written to:", FIG)
    for f in sorted(os.listdir(FIG)):
        print("  ", f)


if __name__ == "__main__":
    main()
