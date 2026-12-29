# -*- coding: utf-8 -*-
"""Graphical abstract for JAD submission: >=1328 px wide, TIF (LZW, RGB) + PDF."""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAB = os.path.join(ROOT, "results", "tables")
OUT = r"D:\豆包资料迁移\20261225\生物模型生物制药\Journal of Affective Disorders"

plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42})

SOM = "#14919b"
COG = "#b03a48"
GREY = "#9a9a9a"
DARK = "#222222"

# data: design-based results
dv = pd.read_csv(os.path.join(TAB, "jad_rev_design_variance.csv"))
NAME = {"Dietary fiber": "Dietary fibre", "Vitamin B12": "Vitamin B12", "Sodium": "Sodium",
        "Potassium": "Potassium", "Vitamin C": "Vitamin C", "Magnesium": "Magnesium",
        "Calcium": "Calcium", "Zinc": "Zinc", "Alpha-tocopherol": "Vitamin E",
        "Vitamin B6": "Vitamin B6", "Vitamin D": "Vitamin D", "Iron": "Iron"}
# SD of nutrient density (single day, same sample as main analysis)
DF = pd.read_csv(os.path.join(ROOT, "data", "analysis_dataset.csv"))
CODE = {"Dietary fiber": "FIBE", "Vitamin B12": "VB12", "Sodium": "SODI",
        "Potassium": "POTA", "Vitamin C": "VC", "Magnesium": "MAGN", "Calcium": "CALC",
        "Zinc": "ZINC", "Alpha-tocopherol": "ATOC", "Vitamin B6": "VB6", "Vitamin D": "VD",
        "Iron": "IRON"}
sd = {}
for k, c in CODE.items():
    v = (DF["DR1T" + c] / (DF["DR1TKCAL"] / 1000.0)).replace([np.inf, -np.inf], np.nan)
    sd[k] = float(v.std())
dv["b_std"] = dv["beta_diff"] * dv["nutrient"].map(sd)
dv["se_std"] = dv["se_design"] * dv["nutrient"].map(sd)
dv["label"] = dv["nutrient"].map(NAME)
dv = dv.sort_values("b_std").reset_index(drop=True)

fig = plt.figure(figsize=(9.8, 5.4), dpi=160)
fig.patch.set_facecolor("white")
gs = fig.add_gridspec(1, 2, width_ratios=[1.12, 1.0], wspace=0.10,
                      left=0.135, right=0.995, top=0.775, bottom=0.125)

fig.text(0.5, 0.965, "Dietary nutrients and the two dimensions of depressive symptoms",
         ha="center", va="top", fontsize=15, fontweight="bold", color=DARK)
fig.text(0.5, 0.905, "NHANES 2007–2018 · N = 30,361 US adults · 12 energy-adjusted nutrients\n"
         "Survey-weighted within-person dimension contrast with design-based variance estimation",
         ha="center", va="top", fontsize=8.3, color="#444444", linespacing=1.35)

# ---- Panel A: forest of beta_diff per SD ----
ax = fig.add_subplot(gs[0, 0])
ys = np.arange(len(dv))
for i, r in dv.iterrows():
    sig = r.q_design < 0.05
    col = (SOM if r.b_std > 0 else COG) if sig else GREY
    lo, hi = r.b_std - 1.96 * r.se_std, r.b_std + 1.96 * r.se_std
    ax.plot([lo, hi], [i, i], color=col, lw=1.5 if sig else 1.0,
            solid_capstyle="round", alpha=0.95 if sig else 0.8)
    ax.plot(r.b_std, i, "o", ms=5.6, color=col if sig else "white",
            markeredgecolor=col, markeredgewidth=1.3, zorder=3)
ax.axvline(0, color="#666666", lw=0.8, ls=(0, (3, 2)), zorder=0)
ax.set_yticks(ys)
ax.set_yticklabels(dv["label"], fontsize=8.4,
                   fontweight="bold")
for tick in ax.get_yticklabels():
    lab = tick.get_text()
    if lab in ("Dietary fibre", "Vitamin B12"):
        tick.set_color(DARK)
    else:
        tick.set_color("#555555")
ax.tick_params(axis="y", length=0)
ax.tick_params(axis="x", labelsize=7.8)
ax.set_xlabel("β$_{diff}$ per 1-SD higher nutrient density (cognitive − somatic, SD units)",
              fontsize=8.4)
ax.set_ylim(-0.7, len(dv) - 0.3)
ax.set_xlim(-0.045, 0.045)
ax.spines[["top", "right"]].set_visible(False)
ax.set_title("A. Dimension-differential association\n(cognitive-affective minus somatic)",
             fontsize=9.8, loc="left", fontweight="bold", color=DARK, pad=6)

# ---- Panel B: key findings ----
ax2 = fig.add_subplot(gs[0, 1])
ax2.axis("off")
ax2.set_xlim(0, 1)
ax2.set_ylim(0, 1)

ax2.text(0.02, 0.99, "B. What the contrast shows", fontsize=9.8, fontweight="bold",
         va="top", color=DARK)

items = [
    (SOM, "Dietary fibre", "stronger inverse association with the somatic dimension\n"
     "β$_{diff}$ = +0.021 SD per SD · single-day q = 0.025\n"
     "two-day recalls (n = 26,601): q = 0.012"),
    (COG, "Vitamin B12", "associated with the somatic dimension only\n"
     "β$_{diff}$ = −0.019 SD per SD · single-day q = 0.037\n"
     "two-day recalls (n = 26,601): q = 0.43"),
    ("#c98a1b", "Design-based FDR", "accounts for NHANES strata and PSUs\n"
     "(DEFF 1.4–2.9): FDR-significant nutrients 6 → 2 of 12"),
    ("#6b6b6b", "Robustness", "two-day recalls: direction preserved (8/12);\n"
     "fibre remained FDR-significant (q = 0.012);\nno nutrient significant in both independent survey periods"),
]
y = 0.905
for col, head, body in items:
    ax2.plot([0.02], [y - 0.030], "o", ms=6.6, color=col)
    ax2.text(0.07, y, head, fontsize=9.0, fontweight="bold", va="top", color=col)
    ax2.text(0.07, y - 0.078, body, fontsize=7.5, va="top", color=DARK, linespacing=1.42)
    y -= 0.238

fig.text(0.5, 0.035, "Total-score analyses may conceal dimension-specific nutritional signals.",
         ha="center", va="center", fontsize=8.8, style="italic", color=DARK)

pdf = os.path.join(OUT, "Graphical_Abstract.pdf")
tif = os.path.join(OUT, "Graphical_Abstract.tif")
fig.savefig(pdf, dpi=160)
png = os.path.join(ROOT, "results", "figures", "jad_preview", "Graphical_Abstract.png")
fig.savefig(png, dpi=160, facecolor="white")
fig.savefig(tif, dpi=160, facecolor="white")
plt.close(fig)

im = Image.open(tif).convert("RGB")
im.save(tif, dpi=(160, 160), compression="tiff_lzw")
print("graphical abstract px:", im.size, "| tif bytes:", os.path.getsize(tif),
      "| pdf bytes:", os.path.getsize(pdf))
print("min width requirement 1328 px ->", "OK" if im.size[0] >= 1328 else "TOO NARROW")