#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""设计方差下的双日敏感性与跨时段分析（strata + PSU，Taylor 线性化）。
复用 26_design_based_variance.py 的 wls_design 与 X 构造。"""
import os
import numpy as np
import pandas as pd
from scipy import stats

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAB = os.path.join(ROOT, "results", "tables")

DF = pd.read_csv(os.path.join(ROOT, "data", "analysis_dataset.csv"))
NUTS = ["VC", "VD", "ZINC", "MAGN", "CALC", "IRON", "VB12", "VB6", "FIBE", "POTA", "SODI", "ATOC"]
NAME = {"VC": "Vitamin C", "VD": "Vitamin D", "ZINC": "Zinc", "MAGN": "Magnesium",
        "CALC": "Calcium", "IRON": "Iron", "VB12": "Vitamin B12", "VB6": "Vitamin B6",
        "FIBE": "Dietary fiber", "POTA": "Potassium", "SODI": "Sodium",
        "ATOC": "Alpha-tocopherol"}


def bh_fdr(p):
    p = np.asarray(p, float)
    order = np.argsort(p)
    q = np.empty_like(p)
    m = len(p)
    prev = 1.0
    for rank, idx in enumerate(order[::-1]):
        i = m - rank
        prev = min(prev, p[idx] * m / i)
        q[idx] = prev
    return q


def wls_design(X, y, w, strata, psu):
    n, k = X.shape
    XtW = X.T * w
    A = np.linalg.pinv(XtW @ X)
    beta = A @ (XtW @ y)
    resid = y - X @ beta
    sigma2 = np.sum(w * resid ** 2) / (n - k)
    se_model = np.sqrt(max((sigma2 * A)[1, 1], 1e-300))
    u = (w * resid)[:, None] * X
    key = pd.DataFrame({"h": strata, "p": psu, "idx": np.arange(n)})
    g = key.groupby(["h", "p"])["idx"]
    P = np.vstack(g.apply(lambda s: u[s.values].sum(axis=0)).values)
    hs = np.array([k_[0] for k_ in g.apply(lambda s: s.iloc[0]).index.values], dtype=float)
    V = np.zeros((k, k))
    n_psu = 0
    for h in np.unique(hs):
        idx = np.where(hs == h)[0]
        Ph = P[idx]
        nh = len(idx)
        n_psu += nh
        if nh < 2:
            continue
        d = Ph - Ph.mean(axis=0)
        V += (nh / (nh - 1.0)) * (d.T @ d)
    se_des = np.sqrt(max((A @ V @ A)[1, 1], 1e-300))
    df = n_psu - len(np.unique(hs))
    p = 2 * stats.t.sf(np.abs(beta[1] / se_des), df)
    return beta[1], se_model, se_des, p, df


def make_X(df, dens_col):
    cols = [dens_col, "RIDAGEYR", "RIAGENDR", "INDFMPIR", "BMXBMI", "SMQ040", "ALQ101"]
    X = df[cols].astype(float).copy()
    for k in [2, 3, 4, 5]:
        X[f"race{k}"] = (df["RIDRETH1"] == k).astype(float)
    for y in [2009, 2011, 2013, 2015, 2017]:
        X[f"yr{y}"] = (df["cycle_year"] == y).astype(float)
    X = X.replace([np.inf, -np.inf], np.nan).fillna(X.median())
    return np.column_stack([np.ones(len(X)), X.values])


# ---------------- 2-day ----------------
RAW = os.path.join(ROOT, "data", "raw")
parts = []
for y in [2007, 2009, 2011, 2013, 2015, 2017]:
    d = pd.read_sas(os.path.join(RAW, f"DR2TOT_{y}-{y+1}.xpt"), format="xport")
    need = ["SEQN", "WTDR2D", "DR2TKCAL"] + [f"DR2T{n}" for n in NUTS]
    d = d[[c for c in need if c in d.columns]].copy()
    for c in d.columns:
        if c.startswith("DR2"):
            d[c] = pd.to_numeric(d[c], errors="coerce")
            d[c] = d[c].mask((d[c] > 0) & (d[c] < 1e-70), 0.0)
    parts.append(d)
d2 = pd.concat(parts, ignore_index=True)
DF2 = DF.merge(d2, on="SEQN", how="left")
# two-day analysis requires a valid second-day recall and the two-day dietary weight
DF2 = DF2[DF2["DR2TKCAL"].notna() & (DF2["DR2TKCAL"] > 0)
          & (DF2["WTDR2D"].fillna(0) > 0)].copy()
print("two-day complete-case N =", len(DF2))
kcal2 = (DF2["DR1TKCAL"] + DF2["DR2TKCAL"]) / 2.0
for n in NUTS:
    DF2[n + "_avg_d"] = (((DF2["DR1T" + n] + DF2["DR2T" + n]) / 2.0) / (kcal2 / 1000.0)).replace(
        [np.inf, -np.inf], np.nan)
for c, new in [("somatic_score", "som_z"), ("cognitive_score", "cog_z")]:
    v = DF2[c].astype(float)
    DF2[new] = (v - v.mean()) / v.std()
DF2["diff_z"] = DF2["cog_z"] - DF2["som_z"]

out = {}
w2 = DF2["WTDR2D"].values.astype(float)
for n in NUTS:
    X = make_X(DF2, n + "_avg_d")
    keep = np.isfinite(X).all(axis=1) & np.isfinite(DF2[n + "_avg_d"])
    wk = w2[keep] / w2[keep].mean()
    b, sm, sd, p, df_ = wls_design(X[keep], DF2.loc[keep, "diff_z"].values, wk,
                                   DF2.loc[keep, "SDMVSTRA"].values, DF2.loc[keep, "SDMVPSU"].values)
    out[n] = dict(beta_2d_design=b, p_2d_design=p, se_2d_design=sd, se_2d_model=sm,
                  n_2d=int(keep.sum()))

# ---------------- external: discovery vs validation ----------------
ext = {}
for n in NUTS:
    DF[n + "_d"] = (DF["DR1T" + n] / (DF["DR1TKCAL"] / 1000.0)).replace([np.inf, -np.inf], np.nan)
for c, new in [("somatic_score", "som_z"), ("cognitive_score", "cog_z")]:
    v = DF[c].astype(float)
    DF[new] = (v - v.mean()) / v.std()
DF["diff_z"] = DF["cog_z"] - DF["som_z"]
w1 = DF["WTDRD1"].values.astype(float)
for n in NUTS:
    X = make_X(DF, n + "_d")
    keep_all = np.isfinite(X).all(axis=1) & np.isfinite(DF[n + "_d"])
    res = {}
    for lab, mask in [("disc", DF["cycle_year"] <= 2012), ("val", DF["cycle_year"] >= 2013)]:
        keep = keep_all & mask.values
        wk = w1[keep] / w1[keep].mean()
        b, sm, sd, p, df_ = wls_design(X[keep], DF.loc[keep, "diff_z"].values, wk,
                                       DF.loc[keep, "SDMVSTRA"].values, DF.loc[keep, "SDMVPSU"].values)
        res[lab] = (b, p, sd, df_)
    ext[n] = dict(beta_disc_design=res["disc"][0], se_disc_design=res["disc"][2],
                  p_disc_design=res["disc"][1], beta_val_design=res["val"][0],
                  se_val_design=res["val"][2], p_val_design=res["val"][1])

rows = []
for n in NUTS:
    rows.append(dict(nutrient=NAME[n], n_2d=out[n]["n_2d"],
                     **{k: out[n][k] for k in ("beta_2d_design", "se_2d_design", "p_2d_design")},
                     **ext[n]))
r = pd.DataFrame(rows)
r["q_2d_design"] = bh_fdr(r["p_2d_design"].values)
r["same_sign_design"] = np.sign(r["beta_disc_design"]) == np.sign(r["beta_val_design"])
r["both_sig_design"] = (r["p_disc_design"] < 0.05) & (r["p_val_design"] < 0.05)
op = os.path.join(TAB, "jad_rev_design_variance_secondary.csv")
r.to_csv(op, index=False)
pd.set_option("display.width", 260)
print(r.round(5).to_string(index=False))
print("2-day design-variance FDR<0.05:", int((r.q_2d_design < 0.05).sum()), "/12")
print("Saved:", op)