#!/usr/bin/env python3
"""18_obs8_margins_ci.py — 为调整后边际均值补设计法 95% CI（供 Fig 4 重绘用）

读 data/survivor_analysis_dataset.csv，复算 16_survey_design_triangulation.py 中
margins_by_group 的三分位/四分位调整后边际均值，并给出 Taylor 线性化（层+PSU）SE。
写出 results/tables/obs8_dose_response_adj_ci.csv（不改动 obs8 原文件）。
"""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DF = pd.read_csv(os.path.join(ROOT, "data", "survivor_analysis_dataset.csv"))

for c, new in [("somatic_score", "som_z"), ("cognitive_score", "cog_z")]:
    v = DF[c].astype(float)
    DF[new] = (v - v.mean()) / v.std()

DF["logCRP"] = np.log(DF["CRP"].clip(lower=0.01))
DF["w"] = DF["WTDRD1"].astype(float)
DF["w"] = DF["w"] / DF["w"].mean()
DF.loc[DF["SMQ040"] == 7, "SMQ040"] = 3.0
DF.loc[DF["ALQ101"] == 9, "ALQ101"] = 2.0
DF["hs_assay"] = (DF["cycle_year"] >= 2015).astype(float)
DF["stratum"] = DF["SDMVSTRA"].astype(int)
DF["psu"] = DF["SDMVSTRA"].astype(str) + "_" + DF["SDMVPSU"].astype(int).astype(str)


def build_cov(df):
    X = df[["RIDAGEYR", "INDFMPIR", "BMXBMI"]].astype(float).copy()
    X["male"] = (df["RIAGENDR"] == 1).astype(float)
    X["smoke"] = df["SMQ040"].astype(float)
    X["alcohol"] = (df["ALQ101"] == 1).astype(float)
    for k in [2, 3, 4, 5]:
        X[f"race{k}"] = (df["RIDRETH1"] == k).astype(float)
    for y in [2009, 2011, 2013, 2015, 2017]:
        X[f"yr{y}"] = (df["cycle_year"] == y).astype(float)
    return X


def design(df, extra=None):
    Xc = build_cov(df)
    if extra is not None:
        for name, col in extra.items():
            Xc[name] = col
    X = np.column_stack([np.ones(len(df)), Xc.values.astype(float)])
    return np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)


def wls_fit(X, y, w, strata, psu):
    sw = np.sqrt(w)
    beta, *_ = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)
    resid = y - X @ beta
    A_inv = np.linalg.pinv((X * w[:, None]).T @ X)
    u = X * (w * resid)[:, None]
    up = pd.DataFrame(u)
    up["_s"] = strata
    up["_p"] = psu
    cluster = up.groupby(["_s", "_p"], sort=False).sum()
    V = np.zeros((X.shape[1], X.shape[1]))
    for h, g in cluster.groupby(level=0):
        M = g.values
        nh = M.shape[0]
        if nh < 2:
            continue
        d = M - M.mean(axis=0)
        V += nh / (nh - 1.0) * d.T @ d
    cov_design = A_inv @ V @ A_inv
    return beta, cov_design


def margins_with_ci(sub, group, y):
    d = sub.copy()
    lv = sorted(d[group].dropna().unique())
    Xg = design(d, {f"g{i}": (d[group] == g).astype(float) for i, g in enumerate(lv)})
    beta, V = wls_fit(Xg, d[y].values, d["w"].values, d["stratum"].values, d["psu"].values)
    out = []
    for i, g in enumerate(lv):
        d2 = d.copy()
        for j in range(len(lv)):
            d2[f"g{j}"] = float(j == i)
        Xm = design(d2, {f"g{j}": d2[f"g{j}"].values for j in range(len(lv))})
        cvec = np.average(Xm, axis=0, weights=d2["w"].values)   # mu = c'vec @ beta
        mu = float(cvec @ beta)
        se = float(np.sqrt(max(cvec @ V @ cvec, 1e-300)))
        out.append({"group": str(g), "n": int((d[group] == g).sum()), "adj_mean_z": mu,
                    "se_design": se, "ci_low": mu - 1.96 * se, "ci_high": mu + 1.96 * se,
                    "median_crp": float(d.loc[d[group].astype(str) == str(g), "CRP"].median())})
    return out


surv = DF[DF["cancer"] == 1].copy()
m = surv["logCRP"].notna().to_numpy()
sub = surv[m].copy()
sub["tertile"] = pd.qcut(sub["logCRP"], 3, labels=["T1", "T2", "T3"])
sub["quartile"] = pd.qcut(sub["logCRP"], 4, labels=["Q1", "Q2", "Q3", "Q4"])

rows = []
for lab in ["tertile", "quartile"]:
    for r in margins_with_ci(sub, lab, "som_z"):
        r["grouping"] = lab
        rows.append(r)
out = pd.DataFrame(rows)
out.to_csv(os.path.join(ROOT, "results", "tables", "obs8_dose_response_adj_ci.csv"), index=False)
print(out.round(4).to_string(index=False))