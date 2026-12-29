#!/usr/bin/env python3
"""维度差异化效应的正确检验（标准化结局）。

关键修正：躯体子分(0-9, 3条目)与认知子分(0-18, 6条目)量纲不同，
原始系数不能直接相减。本脚本把两维度都标准化为 z 分后：
  结局1 som_z ~ nutrient    （对躯体的效应）
  结局2 cog_z ~ nutrient    （对认知的效应）
  结局3 diff_z = cog_z - som_z ~ nutrient  （差异化效应，直接检验）
并对营养素数做 BH-FDR 校正。
"""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DF = pd.read_csv(os.path.join(ROOT, "data", "analysis_dataset.csv"))

NUTS = ["DR1TVC", "DR1TVD", "DR1TZINC", "DR1TMAGN", "DR1TCALC",
        "DR1TIRON", "DR1TVB12", "DR1TVB6", "DR1TFIBE", "DR1TPOTA",
        "DR1TSODI", "DR1TATOC"]
for n in NUTS:
    DF[n + "_d"] = DF[n] / (DF["DR1TKCAL"] / 1000.0)
    DF[n + "_d"] = DF[n + "_d"].replace([np.inf, -np.inf], np.nan)

# 标准化两维度（z分，可直接比较）
for c, new in [("somatic_score", "som_z"), ("cognitive_score", "cog_z")]:
    v = DF[c].astype(float)
    DF[new] = (v - v.mean()) / v.std()
DF["diff_z"] = DF["cog_z"] - DF["som_z"]   # 认知相对躯体的差异化


def build_X(n):
    cols = [n + "_d", "RIDAGEYR", "RIAGENDR", "INDFMPIR", "BMXBMI", "SMQ040", "ALQ101"]
    X = DF[cols].astype(float).copy()
    for k in [2, 3, 4, 5]:
        X[f"race{k}"] = (DF["RIDRETH1"] == k).astype(float)
    for y in [2009, 2011, 2013, 2015, 2017]:
        X[f"yr{y}"] = (DF["cycle_year"] == y).astype(float)
    X = X.replace([np.inf, -np.inf], np.nan).fillna(X.median())
    return np.column_stack([np.ones(len(X)), X.values])


def norm_cdf(z):
    z = np.asarray(z, dtype=float)
    t = 1.0 / (1.0 + 0.2316419 * np.abs(z))
    poly = (((((1.330274429 * t - 1.821255978) * t + 1.781477937) * t
             - 0.356563782) * t + 0.319381530) * t)
    phi = np.exp(-0.5 * z ** 2) / np.sqrt(2 * np.pi)
    cdf = 1.0 - phi * poly
    return np.where(z >= 0, cdf, 1.0 - cdf)


def wls_infer(X, y, w):
    sw = np.sqrt(w)
    beta, *_ = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)
    resid = y - X @ beta
    sigma2 = np.sum(w * resid ** 2) / (len(y) - X.shape[1])
    cov = sigma2 * np.linalg.pinv((X * w[:, None]).T @ X)
    se = np.sqrt(np.maximum(np.diag(cov), 1e-300))
    z = beta / se
    p = 2 * (1 - norm_cdf(np.abs(z)))
    return beta[1], se[1], p[1]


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


def main():
    print(f"N={len(DF)} | 结局标准化为z分 | diff_z = cog_z - som_z（直接检验维度差异）")
    print(f"{'nutrient':10s} | {'β_som':>8s} {'p':>7s} | {'β_cog':>8s} {'p':>7s} | {'β_diff':>8s} {'p':>7s} {'q_FDR':>7s}")
    out = []
    for n in NUTS:
        X = build_X(n)
        w = DF["WTDRD1"].values.astype(float); w /= w.mean()
        keep = np.isfinite(X).all(axis=1) & np.isfinite(DF[n + "_d"])
        Xk, wk = X[keep], w[keep]
        bs, _, ps = wls_infer(Xk, DF.loc[keep, "som_z"].values, wk)
        bc, _, pc = wls_infer(Xk, DF.loc[keep, "cog_z"].values, wk)
        bd, _, pdiff = wls_infer(Xk, DF.loc[keep, "diff_z"].values, wk)
        out.append((n.replace("DR1T", ""), bs, ps, bc, pc, bd, pdiff))
    r = pd.DataFrame(out, columns=["nutrient", "beta_som", "p_som",
                                   "beta_cog", "p_cog", "beta_diff", "p_diff"])
    r["q_diff"] = bh_fdr(r["p_diff"].values)
    r["q_som"] = bh_fdr(r["p_som"].values)
    r["q_cog"] = bh_fdr(r["p_cog"].values)
    for _, row in r.iterrows():
        print(f"{row.nutrient:10s} | {row.beta_som:8.4f} {row.p_som:7.4f} | "
              f"{row.beta_cog:8.4f} {row.p_cog:7.4f} | {row.beta_diff:8.4f} "
              f"{row.p_diff:7.4f} {row.q_diff:7.4f}")
    op = os.path.join(ROOT, "results", "tables", "dimension_diff_results.csv")
    r.to_csv(op, index=False)
    print(f"\nSaved: {op}")
    print(f"\n显著差异(p_diff<0.05): {(r.p_diff<0.05).sum()} 个")
    print(f"FDR显著(q_diff<0.05): {(r.q_diff<0.05).sum()} 个")


if __name__ == "__main__":
    main()
