#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""设计方差（strata + PSU）下的维度差异检验：Taylor 线性化。

模型与 02c_dimension_diff.py 完全一致（同样的 X、同样的 WTDRD1 归一化、同样的 keep 规则），
唯一差别：标准误改为 NHANES 分层整群设计下的线性化方差（Taylor linearization）。

Var(beta) = A * V * A,  A = (X'WX)^-1,
V = sum_h [n_h/(n_h-1)] * sum_j (S_hj - mean_h)(S_hj - mean_h)'
S_hj = sum_{i in PSU j of stratum h} w_i * x_i * resid_i
p 值用 t 分布（df = PSU 数 - strata 数）。
"""
import os
import numpy as np
import pandas as pd
from scipy import stats

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAB = os.path.join(ROOT, "results", "tables")
DF = pd.read_csv(os.path.join(ROOT, "data", "analysis_dataset.csv"))

NUTS = ["DR1TVC", "DR1TVD", "DR1TZINC", "DR1TMAGN", "DR1TCALC",
        "DR1TIRON", "DR1TVB12", "DR1TVB6", "DR1TFIBE", "DR1TPOTA",
        "DR1TSODI", "DR1TATOC"]
NAME = {"VC": "Vitamin C", "VD": "Vitamin D", "ZINC": "Zinc", "MAGN": "Magnesium",
        "CALC": "Calcium", "IRON": "Iron", "VB12": "Vitamin B12", "VB6": "Vitamin B6",
        "FIBE": "Dietary fiber", "POTA": "Potassium", "SODI": "Sodium",
        "ATOC": "Alpha-tocopherol"}

for n in NUTS:
    DF[n + "_d"] = (DF[n] / (DF["DR1TKCAL"] / 1000.0)).replace([np.inf, -np.inf], np.nan)

for c, new in [("somatic_score", "som_z"), ("cognitive_score", "cog_z")]:
    v = DF[c].astype(float)
    DF[new] = (v - v.mean()) / v.std()
DF["diff_z"] = DF["cog_z"] - DF["som_z"]


def build_X(n):
    cols = [n + "_d", "RIDAGEYR", "RIAGENDR", "INDFMPIR", "BMXBMI", "SMQ040", "ALQ101"]
    X = DF[cols].astype(float).copy()
    for k in [2, 3, 4, 5]:
        X[f"race{k}"] = (DF["RIDRETH1"] == k).astype(float)
    for y in [2009, 2011, 2013, 2015, 2017]:
        X[f"yr{y}"] = (DF["cycle_year"] == y).astype(float)
    X = X.replace([np.inf, -np.inf], np.nan).fillna(X.median())
    return np.column_stack([np.ones(len(X)), X.values])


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
    """WLS + Taylor 线性化设计方差（全样本，strata 已在周期内唯一）。"""
    n, k = X.shape
    XtW = X.T * w
    A = np.linalg.pinv(XtW @ X)
    beta = A @ (XtW @ y)
    resid = y - X @ beta
    # 模型标准误（与 02c 一致）
    sigma2 = np.sum(w * resid ** 2) / (n - k)
    cov_model = sigma2 * A
    se_model = np.sqrt(max(cov_model[1, 1], 1e-300))
    # 设计方差：PSU 层得分合计
    u = (w * resid)[:, None] * X            # n x k
    key = pd.DataFrame({"h": strata, "p": psu, "idx": np.arange(n)})
    P = key.groupby(["h", "p"])["idx"].apply(lambda s: u[s.values].sum(axis=0))
    P = np.vstack(P.values)                 # PSU x k
    lab = np.vstack(key.groupby(["h", "p"])["idx"].apply(lambda s: np.array([strata[s.iloc[0]], psu[s.iloc[0]]])).values)
    hs = lab[:, 0].astype(float)
    V = np.zeros((k, k))
    n_psu_total = 0
    for h in np.unique(hs):
        idx = np.where(hs == h)[0]
        Ph = P[idx]
        nh = len(idx)
        n_psu_total += nh
        if nh < 2:
            continue
        d = Ph - Ph.mean(axis=0)
        V += (nh / (nh - 1.0)) * (d.T @ d)
    cov_des = A @ V @ A
    se_des = np.sqrt(max(cov_des[1, 1], 1e-300))
    df = n_psu_total - len(np.unique(hs))
    tval = beta[1] / se_des
    p_des = 2 * stats.t.sf(np.abs(tval), df)
    # som / cog 的关联：用同一设计方差函数另行计算
    return beta[1], se_model, se_des, p_des, df, n_psu_total, len(np.unique(hs))


def one(ycol, Xk, wk, hk, pk):
    b, sm, sd, p, df, npsu, nstr = wls_design(Xk, ycol, wk, hk, pk)
    return b, sm, sd, p


rows = []
w_full = DF["WTDRD1"].values.astype(float)
for n in NUTS:
    X = build_X(n)
    keep = np.isfinite(X).all(axis=1) & np.isfinite(DF[n + "_d"])
    Xk = X[keep]
    wk = w_full[keep] / w_full[keep].mean()
    hk = DF.loc[keep, "SDMVSTRA"].values
    pk = DF.loc[keep, "SDMVPSU"].values
    yd = DF.loc[keep, "diff_z"].values
    ys = DF.loc[keep, "som_z"].values
    yc = DF.loc[keep, "cog_z"].values
    b, sm, sd, pdes, df, npsu, nstr = wls_design(Xk, yd, wk, hk, pk)
    _, ss_m, ss_d, ps_des = one(ys, Xk, wk, hk, pk)
    _, sc_m, sc_d, pc_des = one(yc, Xk, wk, hk, pk)
    rows.append(dict(nutrient=NAME[n.replace("DR1T", "")], beta_diff=b,
                     se_model=sm, se_design=sd, p_design=pdes,
                     se_som_design=ss_d, p_som_design=ps_des,
                     se_cog_design=sc_d, p_cog_design=pc_des,
                     df=df, n_psu=npsu, n_strata=nstr))

r = pd.DataFrame(rows)
# 模型标准误版 p（用于并排展示）
mm = pd.read_csv(os.path.join(TAB, "dimension_diff_results.csv"))
mm["nutrient"] = mm["nutrient"].map(lambda x: NAME.get(x, x))
r = r.merge(mm[["nutrient", "p_diff", "q_diff", "p_som", "p_cog"]], on="nutrient", how="left")
r["q_design"] = bh_fdr(r["p_design"].values)
r["deff"] = (r["se_design"] / r["se_model"]) ** 2
r = r.rename(columns={"p_diff": "p_model", "q_diff": "q_model",
                      "p_som": "p_som_model", "p_cog": "p_cog_model"})
cols = ["nutrient", "beta_diff", "se_model", "se_design", "deff", "p_model", "p_design",
        "q_model", "q_design", "p_som_model", "p_som_design", "p_cog_model", "p_cog_design",
        "df", "n_psu", "n_strata"]
r = r[cols].sort_values("p_design")
op = os.path.join(TAB, "jad_rev_design_variance.csv")
r.to_csv(op, index=False)

pd.set_option("display.width", 260)
print(f"N = {len(DF)} | strata = {r.n_strata.iloc[0]} | PSU = {r.n_psu.iloc[0]} | df = {r.df.iloc[0]}")
print(r[["nutrient", "beta_diff", "se_model", "se_design", "deff", "p_model", "p_design",
         "q_model", "q_design"]].round(5).to_string(index=False))
print("\n设计方差下 FDR 显著 (q_design<0.05):", int((r.q_design < 0.05).sum()), "/ 12")
print("模型方差下 FDR 显著 (q_model<0.05):", int((r.q_model < 0.05).sum()), "/ 12")
print("Saved:", op)