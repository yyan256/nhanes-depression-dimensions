# -*- coding: utf-8 -*-
"""JAD 投稿图（无图内标题；图题在正文中）：Figure_1/2/3 -> PDF(矢量) + 1000 dpi TIF。
全部数据来自 results/tables 实际输出。
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from scipy.stats import norm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAB = os.path.join(ROOT, "results", "tables")
OUT = r"D:\豆包资料迁移\20261225\生物模型生物制药\Journal of Affective Disorders"
PREV = os.path.join(ROOT, "results", "figures", "jad_preview")
os.makedirs(PREV, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.linewidth": 0.8,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

SOM = "#14919b"
COG = "#b03a48"
GREY = "#7a7a7a"
NAME = {"VC": "Vitamin C", "VD": "Vitamin D", "ZINC": "Zinc", "MAGN": "Magnesium",
        "CALC": "Calcium", "IRON": "Iron", "VB12": "Vitamin B12", "VB6": "Vitamin B6",
        "FIBE": "Dietary fibre", "POTA": "Potassium", "SODI": "Sodium",
        "ATOC": "Vitamin E"}
NUTS = list(NAME.keys())

DF = pd.read_csv(os.path.join(ROOT, "data", "analysis_dataset.csv"))
SD1_ALL = {}
for n in NUTS:
    v = (DF["DR1T" + n] / (DF["DR1TKCAL"] / 1000.0)).replace([np.inf, -np.inf], np.nan)
    SD1_ALL[n] = float(v.std())


def se_from_p(b, p):
    p = np.clip(np.asarray(p, dtype=float), 1e-300, 1.0)
    z = norm.isf(p / 2.0)
    return np.abs(b) / np.maximum(z, 1e-12)


def save(fig, stem):
    pdf = os.path.join(OUT, stem + ".pdf")
    tif = os.path.join(OUT, stem + ".tif")
    png = os.path.join(PREV, stem + ".png")
    fig.savefig(pdf, bbox_inches="tight")
    fig.savefig(tif, dpi=1000, bbox_inches="tight", pil_kwargs={"compression": "tiff_lzw"})
    # flatten RGBA -> RGB for journal production compatibility
    from PIL import Image
    im = Image.open(tif).convert("RGB")
    im.save(tif, dpi=(1000, 1000), compression="tiff_lzw")
    fig.savefig(png, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("saved", pdf, os.path.getsize(pdf), "|", tif, os.path.getsize(tif))


# =========================================================================
# Figure 1: standardized beta_diff per SD with design-based 95% CI
# =========================================================================
CODE2DES = {"FIBE": "Dietary fiber", "VB12": "Vitamin B12", "SODI": "Sodium",
            "POTA": "Potassium", "VC": "Vitamin C", "MAGN": "Magnesium", "CALC": "Calcium",
            "ZINC": "Zinc", "ATOC": "Alpha-tocopherol", "VB6": "Vitamin B6", "VD": "Vitamin D",
            "IRON": "Iron"}
dv = pd.read_csv(os.path.join(TAB, "jad_rev_design_variance.csv")).set_index("nutrient")
dd = pd.DataFrame({"nutrient": NUTS})
dd["beta_diff"] = dd["nutrient"].map(lambda k: dv.loc[CODE2DES[k], "beta_diff"])
dd["se_design"] = dd["nutrient"].map(lambda k: dv.loc[CODE2DES[k], "se_design"])
dd["q_design"] = dd["nutrient"].map(lambda k: dv.loc[CODE2DES[k], "q_design"])
dd["sd"] = dd["nutrient"].map(SD1_ALL)
dd["b_std"] = dd["beta_diff"] * dd["sd"]
dd["se_std"] = dd["se_design"] * dd["sd"]
dd = dd.sort_values("b_std").reset_index(drop=True)

fig, ax = plt.subplots(figsize=(7.2, 4.6))
ys = np.arange(len(dd))
for i, r in dd.iterrows():
    col = SOM if r.b_std > 0 else COG
    sig = r.q_design < 0.05
    lo, hi = r.b_std - 1.96 * r.se_std, r.b_std + 1.96 * r.se_std
    ax.plot([lo, hi], [i, i], color=col, lw=1.6, solid_capstyle="round", alpha=0.95)
    ax.plot(r.b_std, i, "o", ms=6.2, color=col if sig else "white",
            markeredgecolor=col, markeredgewidth=1.4, zorder=3)
    if sig:
        ax.text(hi + 0.0014, i, "*", color=col, va="center", ha="left", fontsize=13,
                fontweight="bold")
ax.axvline(0, color=GREY, lw=0.9, ls=(0, (4, 3)), zorder=0)
ax.set_yticks(ys)
ax.set_yticklabels([NAME[n] for n in dd["nutrient"]])
ax.set_xlabel("β$_{diff}$ per 1-SD higher nutrient density (cognitive − somatic, SD units)")
ax.set_ylim(-0.7, len(dd) - 0.3)
ax.tick_params(axis="y", length=0)
xlim = ax.get_xlim()
ax.set_xlim(xlim[0] - 0.002, xlim[1] + 0.006)
leg = [Line2D([0], [0], marker="o", color="none", markerfacecolor=SOM, markeredgecolor=SOM,
              ms=6, label="Positive β$_{diff}$: relatively more negative for somatic"),
       Line2D([0], [0], marker="o", color="none", markerfacecolor=COG, markeredgecolor=COG,
              ms=6, label="Negative β$_{diff}$: relatively more negative for cognitive-affective"),
       Line2D([0], [0], marker="o", color="none", markerfacecolor="white", markeredgecolor=GREY,
              markeredgewidth=1.4, ms=6, label="Open: q ≥ 0.05"),
       Line2D([0], [0], marker="o", color="none", markerfacecolor=GREY, markeredgecolor=GREY,
              ms=6, label="Filled + *: q < 0.05 (design-based BH, 12 tests)")]
ax.legend(handles=leg, loc="lower left", bbox_to_anchor=(0.0, 1.01), ncol=2, frameon=False,
          fontsize=7.4, handletextpad=0.3, columnspacing=1.2, borderaxespad=0.0)
save(fig, "Figure_1")

# =========================================================================
# Figure 2: SHAP importance, somatic vs cognitive
# =========================================================================
sh = pd.read_csv(os.path.join(TAB, "shap_importance.csv"))
sh["label"] = sh["nutrient"].map(NAME)
sh = sh.sort_values("delta_som_minus_cog").reset_index(drop=True)

fig, ax = plt.subplots(figsize=(7.2, 4.8))
ys = np.arange(len(sh))
h = 0.36
ax.barh(ys + h / 2, sh["shap_importance_somatic"], height=h, color=SOM, label="Somatic")
ax.barh(ys - h / 2, sh["shap_importance_cognitive"], height=h, color=COG,
        label="Cognitive-affective")
ax.set_yticks(ys)
ax.set_yticklabels(sh["label"])
ax.set_xlabel("Mean |SHAP| value (standardised features)")
ax.set_ylim(-0.7, len(sh) - 0.3)
ax.tick_params(axis="y", length=0)
ax.legend(frameon=False, loc="lower right", bbox_to_anchor=(1.0, 1.0), ncol=2, fontsize=8)
save(fig, "Figure_2")

# =========================================================================
# Figure 3: single-day vs two-day beta_diff per SD
# =========================================================================
s = pd.read_csv(os.path.join(TAB, "sensitivity_1d_vs_2d.csv"))
assert len(s) == 12
# two-day SD from raw DR2TOT merge (same logic as 10_dr2_sensitivity.py)
RAW = os.path.join(ROOT, "data", "raw")
CYCLES = [(2007, "E"), (2009, "F"), (2011, "G"), (2013, "H"), (2015, "I"), (2017, "J")]
parts = []
for year, _ in CYCLES:
    fp = os.path.join(RAW, f"DR2TOT_{year}-{year+1}.xpt")
    if not os.path.exists(fp):
        continue
    d = pd.read_sas(fp, format="xport")
    need = ["SEQN", "WTDR2D", "DR2TKCAL"] + [f"DR2T{n}" for n in NUTS]
    d = d[[c for c in need if c in d.columns]].copy()
    for c in d.columns:
        if c.startswith("DR2"):
            d[c] = pd.to_numeric(d[c], errors="coerce")
            d[c] = d[c].mask((d[c] > 0) & (d[c] < 1e-70), 0.0)
    parts.append(d)
d2 = pd.concat(parts, ignore_index=True)
DF2 = DF.merge(d2, on="SEQN", how="inner")
DF2 = DF2[DF2["DR2TKCAL"].notna() & (DF2["DR2TKCAL"] > 0)
          & (DF2["WTDR2D"].fillna(0) > 0)].copy()
N2 = len(DF2)
SD1, SD2 = {}, {}
for n in NUTS:
    d1d = (DF2["DR1T" + n] / (DF2["DR1TKCAL"] / 1000.0)).replace([np.inf, -np.inf], np.nan)
    kcal = (DF2["DR1TKCAL"] + DF2["DR2TKCAL"]) / 2.0
    dd2 = (((DF2["DR1T" + n] + DF2["DR2T" + n]) / 2.0) / (kcal / 1000.0)).replace(
        [np.inf, -np.inf], np.nan)
    SD1[n] = float(d1d.std())
    SD2[n] = float(dd2.std())
print("two-day subsample N =", N2)

# design-based SE / q: single-day from jad_rev_design_variance.csv, two-day from secondary
sec = pd.read_csv(os.path.join(TAB, "jad_rev_design_variance_secondary.csv")).set_index("nutrient")
s["beta_diff_1d"] = s["nutrient"].map(lambda k: dv.loc[CODE2DES[k], "beta_diff"])
s["se_1d_design"] = s["nutrient"].map(lambda k: dv.loc[CODE2DES[k], "se_design"])
s["q_diff_1d"] = s["nutrient"].map(lambda k: dv.loc[CODE2DES[k], "q_design"])
s["beta_diff_2d"] = s["nutrient"].map(lambda k: sec.loc[CODE2DES[k], "beta_2d_design"])
s["se_2d_design"] = s["nutrient"].map(lambda k: sec.loc[CODE2DES[k], "se_2d_design"])
s["q_diff_2d"] = s["nutrient"].map(lambda k: sec.loc[CODE2DES[k], "q_2d_design"])
s["b1"] = s["beta_diff_1d"] * s["nutrient"].map(SD1)
s["se1"] = s["se_1d_design"] * s["nutrient"].map(SD1)
s["b2"] = s["beta_diff_2d"] * s["nutrient"].map(SD2)
s["se2"] = s["se_2d_design"] * s["nutrient"].map(SD2)
s = s.sort_values("b1").reset_index(drop=True)

fig, ax = plt.subplots(figsize=(7.2, 4.8))
ys = np.arange(len(s))
for i, r in s.iterrows():
    ax.plot([r.b1 - 1.96 * r.se1, r.b1 + 1.96 * r.se1], [i + 0.13, i + 0.13],
            color=GREY, lw=1.2, alpha=0.8)
    ax.plot([r.b2 - 1.96 * r.se2, r.b2 + 1.96 * r.se2], [i - 0.13, i - 0.13],
            color=SOM, lw=1.5, alpha=0.95)
    ax.plot(r.b1, i + 0.13, "o", ms=5.6, color=GREY if r.q_diff_1d < 0.05 else "white",
            markeredgecolor=GREY, markeredgewidth=1.2, zorder=3)
    ax.plot(r.b2, i - 0.13, "^", ms=6.2, color=SOM if r.q_diff_2d < 0.05 else "white",
            markeredgecolor=SOM, markeredgewidth=1.2, zorder=3)
ax.axvline(0, color="black", lw=0.8, ls=(0, (4, 3)), zorder=0)
ax.set_yticks(ys)
ax.set_yticklabels([NAME[n] for n in s["nutrient"]])
ax.set_xlabel("β$_{diff}$ per 1-SD higher nutrient density (cognitive − somatic, SD units)")
ax.set_ylim(-0.7, len(s) - 0.3)
ax.tick_params(axis="y", length=0)
leg = [Line2D([0], [0], marker="o", color="none", markerfacecolor=GREY, markeredgecolor=GREY,
              ms=6, label="Single-day recall, design-based q < 0.05 (filled)"),
       Line2D([0], [0], marker="o", color="none", markerfacecolor="white", markeredgecolor=GREY,
              markeredgewidth=1.2, ms=6, label="Single-day recall, q ≥ 0.05 (open)"),
       Line2D([0], [0], marker="^", color="none", markerfacecolor=SOM, markeredgecolor=SOM,
              ms=6, label="Two-day mean, design-based q < 0.05 (filled)"),
       Line2D([0], [0], marker="^", color="none", markerfacecolor="white", markeredgecolor=SOM,
              markeredgewidth=1.2, ms=6, label="Two-day mean, q ≥ 0.05 (open)")]
ax.legend(handles=leg, loc="lower right", frameon=False, fontsize=7.0, handletextpad=0.3,
          borderaxespad=0.2)
save(fig, "Figure_3")
print("N two-day:", N2)
print("SD1:", {k: round(v, 3) for k, v in SD1.items()})
print("SD2:", {k: round(v, 3) for k, v in SD2.items()})