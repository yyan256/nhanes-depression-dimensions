#!/usr/bin/env python3
"""23_jad_revision_analyses.py — 为 JAD 返修补齐"核心结论营养素"的支撑分析。

问题：06/07/08 三个脚本只针对钾(DR1TPOTA)、维C(DR1TVC)、纤维(DR1TFIBE)，
而正文结论已转为"镁 + 膳食纤维为核心"，导致外部验证/稳健性/亚组里没有镁。
本脚本按与 02c/06/07/08 完全相同的 WLS 设定，对全部 12 种营养素重跑：
  A) 跨周期外部验证（发现集 2007-2012 vs 验证集 2013-2018）
  B) 稳健性（剔除极端能量、不加权、置换负对照、E-value）— 镁/纤维为核心，另附VC和钾
  C) 亚组（性别/年龄/BMI）— 镁、纤维、钾、VC
  D) 镁的 RCS 非线性检验（沿用 05 的 4 结点设定，仅报告 ΔR²）
输出：results/tables/jad_rev_*.csv
"""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAB = os.path.join(ROOT, "results", "tables")
DF = pd.read_csv(os.path.join(ROOT, "data", "analysis_dataset.csv"))

NUTS = ["DR1TVC", "DR1TVD", "DR1TZINC", "DR1TMAGN", "DR1TCALC",
        "DR1TIRON", "DR1TVB12", "DR1TVB6", "DR1TFIBE", "DR1TPOTA",
        "DR1TSODI", "DR1TATOC"]
LABEL = {"DR1TVC": "Vitamin C", "DR1TVD": "Vitamin D", "DR1TZINC": "Zinc",
         "DR1TMAGN": "Magnesium", "DR1TCALC": "Calcium", "DR1TIRON": "Iron",
         "DR1TVB12": "Vitamin B12", "DR1TVB6": "Vitamin B6", "DR1TFIBE": "Dietary fiber",
         "DR1TPOTA": "Potassium", "DR1TSODI": "Sodium", "DR1TATOC": "Alpha-tocopherol"}
for n in NUTS:
    DF[n + "_d"] = (DF[n] / (DF.DR1TKCAL / 1000.0)).replace([np.inf, -np.inf], np.nan)
DF["som_z"] = (DF.somatic_score - DF.somatic_score.mean()) / DF.somatic_score.std()
DF["cog_z"] = (DF.cognitive_score - DF.cognitive_score.mean()) / DF.cognitive_score.std()
DF["diff_z"] = DF.cog_z - DF.som_z


def ncdf(z):
    z = np.asarray(z, float)
    t = 1 / (1 + 0.2316419 * np.abs(z))
    po = (((((1.330274429 * t - 1.821255978) * t + 1.781477937) * t
            - 0.356563782) * t + 0.319381530) * t)
    c = 1 - np.exp(-0.5 * z ** 2) / np.sqrt(2 * np.pi) * po
    return np.where(z >= 0, c, 1 - c)


def design(df, col, with_sex=True):
    cv = ["RIDAGEYR", "RIAGENDR", "INDFMPIR", "BMXBMI", "SMQ040", "ALQ101"] if with_sex \
        else ["RIDAGEYR", "INDFMPIR", "BMXBMI", "SMQ040", "ALQ101"]
    X = df[cv].astype(float).copy()
    for k in [2, 3, 4, 5]:
        X[f"race{k}"] = (df.RIDRETH1 == k).astype(float)
    for y in [2009, 2011, 2013, 2015, 2017]:
        X[f"yr{y}"] = (df.cycle_year == y).astype(float)
    X = X.replace([np.inf, -np.inf], np.nan).fillna(X.median())
    return np.column_stack([np.ones(len(X)), df[col + "_d"].values, X.values])


def fit(X, y, w):
    sw = np.sqrt(w)
    b, *_ = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)
    r = y - X @ b
    s2 = np.sum(w * r ** 2) / (len(y) - X.shape[1])
    cov = s2 * np.linalg.pinv((X * w[:, None]).T @ X)
    se = np.sqrt(np.maximum(np.diag(cov), 1e-300))
    return b[1], float(2 * (1 - ncdf(abs(b[1] / se[1]))))


def bh_fdr(p):
    p = np.asarray(p)
    order = np.argsort(p)
    q = np.empty_like(p)
    m = len(p)
    prev = 1.0
    for rank, idx in enumerate(order[::-1]):
        i = m - rank
        prev = min(prev, p[idx] * m / i)
        q[idx] = prev
    return q


# ---------------- A) 外部验证：全部 12 种 ----------------
disc = DF[DF.cycle_year <= 2011].copy()
val = DF[DF.cycle_year >= 2013].copy()
print(f"A) External validation — discovery N={len(disc)}, validation N={len(val)}")
outA = []
for n in NUTS:
    res = {}
    for key, sub in [("disc", disc), ("val", val)]:
        X = design(sub, n)
        w = sub.WTDRD1.values.astype(float); w /= w.mean()
        keep = np.isfinite(X).all(1) & np.isfinite(sub[n + "_d"].values)
        res[key] = fit(X[keep], sub.loc[keep, "diff_z"].values, w[keep])
    same = np.sign(res["disc"][0]) == np.sign(res["val"][0])
    both = res["disc"][1] < 0.05 and res["val"][1] < 0.05
    outA.append((LABEL[n], res["disc"][0], res["disc"][1], res["val"][0], res["val"][1], same, both))
    print(f"  {LABEL[n]:16s} disc β={res['disc'][0]:+.5f} p={res['disc'][1]:.3f} | "
          f"val β={res['val'][0]:+.5f} p={res['val'][1]:.3f} | same_sign={same} both_sig={both}")
rA = pd.DataFrame(outA, columns=["nutrient", "beta_disc", "p_disc", "beta_val", "p_val",
                                 "same_sign", "both_sig"])
rA.to_csv(os.path.join(TAB, "jad_rev_external_validation_all12.csv"), index=False)

# ---------------- B) 稳健性：Mg / 纤维（+ VC、钾 对照） ----------------
CORE = ["DR1TMAGN", "DR1TFIBE", "DR1TVC", "DR1TPOTA", "DR1TVB12", "DR1TSODI"]
print("\nB) Robustness")
outB = []
lo, hi = DF.DR1TKCAL.mean() - 3 * DF.DR1TKCAL.std(), DF.DR1TKCAL.mean() + 3 * DF.DR1TKCAL.std()
DFtr = DF[(DF.DR1TKCAL >= lo) & (DF.DR1TKCAL <= hi)].copy()
DFu = DF.copy(); DFu["W_UNIFORM"] = 1.0
rng = np.random.default_rng(42)

for n in CORE:
    w = DF.WTDRD1.values.astype(float); w /= w.mean()
    X = design(DF, n); keep = np.isfinite(X).all(1)
    b0, p0 = fit(X[keep], DF.loc[keep, "diff_z"].values, w[keep])
    outB.append((LABEL[n], "primary", b0, p0, int(keep.sum())))
    # 剔除极端能量
    Xt = design(DFtr, n); wt = DFtr.WTDRD1.values.astype(float); wt /= wt.mean()
    kt = np.isfinite(Xt).all(1)
    bt, pt = fit(Xt[kt], DFtr.loc[kt, "diff_z"].values, wt[kt])
    outB.append((LABEL[n], "exclude_extreme_energy", bt, pt, int(kt.sum())))
    # 不加权
    Xu = design(DFu, n); wu = DFu.W_UNIFORM.values.astype(float)
    ku = np.isfinite(Xu).all(1)
    bu, pu = fit(Xu[ku], DFu.loc[ku, "diff_z"].values, wu[ku])
    outB.append((LABEL[n], "unweighted", bu, pu, int(ku.sum())))
    # 置换负对照
    y = DF.loc[keep, "diff_z"].values
    boots = np.array([fit(X[keep], rng.permutation(y), w[keep])[0] for _ in range(200)])
    pct = float((np.abs(boots) >= abs(b0)).mean())
    outB.append((LABEL[n], "permutation_null_p", b0, pct, int(keep.sum())))
    # E-value（沿用 07 的近似：RR≈1+|β·SD|）
    sd = np.nanstd(DF[n + "_d"])
    rr = abs(b0 * sd) + 1
    ev = rr + np.sqrt(rr * (rr - 1)) if rr > 1 else 1.0
    outB.append((LABEL[n], "E_value", b0, ev, int(keep.sum())))
    print(f"  {LABEL[n]:14s} primary p={p0:.4f} | excl-extreme p={pt:.4f} | "
          f"unweighted p={pu:.4f} | perm p={pct:.3f} | E={ev:.3f}")
rB = pd.DataFrame(outB, columns=["nutrient", "analysis", "beta", "p_or_value", "n"])
rB.to_csv(os.path.join(TAB, "jad_rev_robustness.csv"), index=False)

# ---------------- C) 亚组：Mg / 纤维 / 钾 / VC ----------------
print("\nC) Subgroup")
SG = {"Men": DF.RIAGENDR == 1, "Women": DF.RIAGENDR == 2,
      "18-44 y": (DF.RIDAGEYR >= 18) & (DF.RIDAGEYR < 45),
      "45-64 y": (DF.RIDAGEYR >= 45) & (DF.RIDAGEYR < 65),
      ">=65 y": DF.RIDAGEYR >= 65,
      "BMI <25": DF.BMXBMI < 25, "BMI 25-30": (DF.BMXBMI >= 25) & (DF.BMXBMI < 30),
      "BMI >=30": DF.BMXBMI >= 30}
outC = []
for n in ["DR1TMAGN", "DR1TFIBE", "DR1TPOTA", "DR1TVC"]:
    for sg, mask in SG.items():
        sub = DF[mask]
        X = design(sub, n); w = sub.WTDRD1.values.astype(float); w /= w.mean()
        keep = np.isfinite(X).all(1) & np.isfinite(sub[n + "_d"].values)
        b, p = fit(X[keep], sub.loc[keep, "diff_z"].values, w[keep])
        outC.append((LABEL[n], sg, b, p, int(keep.sum())))
rC = pd.DataFrame(outC, columns=["nutrient", "subgroup", "beta_diff", "p", "n"])
rC.to_csv(os.path.join(TAB, "jad_rev_subgroup.csv"), index=False)
for lab in ["Magnesium", "Dietary fiber"]:
    print(" ", lab, rC[rC.nutrient == lab][["subgroup", "beta_diff", "p"]].round(5).to_dict("records"))

# ---------------- D) 镁的 RCS 非线性检验（4 结点，与 05 一致） ----------------
print("\nD) RCS (magnesium, diff_z)")


def rcs_basis(x, knots):
    k = len(knots)
    out = [x]
    for j in range(k - 2):
        t = (np.maximum(x - knots[j], 0) ** 3
             - np.maximum(x - knots[-1], 0) ** 3 * (knots[-1] - knots[j]) / (knots[-1] - knots[-2])
             + np.maximum(x - knots[-2], 0) ** 3 * (knots[-1] - knots[j]) / (knots[-1] - knots[-2]))
        out.append(t)
    return np.column_stack(out)


def r2_wls(X, y, w):
    sw = np.sqrt(w)
    b, *_ = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)
    r = y - X @ b
    return 1 - np.sum(w * r ** 2) / np.sum(w * (y - np.average(y, weights=w)) ** 2)


for n in ["DR1TMAGN", "DR1TFIBE"]:
    ok = DF[n + "_d"].notna()
    x = DF.loc[ok, n + "_d"].values.astype(float)
    y = DF.loc[ok, "diff_z"].values.astype(float)
    w = DF.loc[ok, "WTDRD1"].values.astype(float); w /= w.mean()
    Xlin = design(DF[ok].reset_index(drop=True), n)
    keep = np.isfinite(Xlin).all(1) & np.isfinite(x) & np.isfinite(y)
    x, y, w, Xlin = x[keep], y[keep], w[keep], Xlin[keep]
    qs = np.quantile(x, [0.05, 0.35, 0.65, 0.95])
    B = rcs_basis(x, qs)
    Xr = np.column_stack([Xlin[:, :1], B, Xlin[:, 2:]])
    r2_lin, r2_rcs = r2_wls(Xlin, y, w), r2_wls(Xr, y, w)
    dR2 = r2_rcs - r2_lin
    # 非线性项的联合 Wald 检验
    sw = np.sqrt(w)
    b, *_ = np.linalg.lstsq(Xr * sw[:, None], y * sw, rcond=None)
    r = y - Xr @ b
    s2 = np.sum(w * r ** 2) / (len(y) - Xr.shape[1])
    cov = s2 * np.linalg.pinv((Xr * w[:, None]).T @ Xr)
    idx = [2, 3]
    bb = b[idx]
    V = cov[np.ix_(idx, idx)]
    chi2 = float(bb @ np.linalg.pinv(V) @ bb)
    from scipy.stats import chi2 as chi2dist
    p_nl = float(1 - chi2dist.cdf(chi2, df=2))
    print(f"  {LABEL[n]}: R2 lin={r2_lin:.5f} rcs={r2_rcs:.5f} dR2={dR2:.5f} p_nonlin={p_nl:.3f}")

print("\nDONE: jad_rev_external_validation_all12.csv / jad_rev_robustness.csv / jad_rev_subgroup.csv")