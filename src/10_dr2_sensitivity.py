#!/usr/bin/env python3
"""双日膳食（DR1TOT + DR2TOT 均值）敏感性分析。

目的：检验核心结论（钾/VC/VB12/FIBE/镁/钠的维度差异化效应）是否依赖"单日 24h 回顾"的
测量方式。用两日均值（更接近习惯摄入）重建暴露变量，重跑 02c 的维度差异检验，
与单日结果对比方向与显著性是否一致。

方法：与 02c_dimension_diff.py 完全一致（标准化 z 分结局 + WLS + BH-FDR），
唯一差别是暴露用 (DR1TXXX + DR2TXXX)/2 的能量密度替代 DR1TXXX 能量密度。
"""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
DF = pd.read_csv(os.path.join(ROOT, "data", "analysis_dataset.csv"))

NUTS = ["VC", "VD", "ZINC", "MAGN", "CALC", "IRON", "VB12", "VB6", "FIBE", "POTA", "SODI", "ATOC"]

# 下载/加载 DR2TOT 各周期，提取第二日营养素，按 SEQN 合并
CYCLES = [(2007, "E"), (2009, "F"), (2011, "G"), (2013, "H"), (2015, "I"), (2017, "J")]
d2_parts = []
for year, sfx in CYCLES:
    fp = os.path.join(RAW, f"DR2TOT_{year}-{year+1}.xpt")
    if not os.path.exists(fp):
        print(f"  MISSING {os.path.basename(fp)}，跳过该周期")
        continue
    d = pd.read_sas(fp, format="xport")
    need = ["SEQN", "DR2TKCAL"] + [f"DR2T{n}" for n in NUTS]
    avail = [c for c in need if c in d.columns]
    d = d[avail].copy()
    # SAS 零值清洗（与 01 脚本一致）
    for c in d.columns:
        if c.startswith("DR2"):
            d[c] = pd.to_numeric(d[c], errors="coerce")
            d[c] = d[c].mask((d[c] > 0) & (d[c] < 1e-70), 0.0)
    d2_parts.append(d)
if not d2_parts:
    raise SystemExit("No DR2TOT files loaded.")
d2 = pd.concat(d2_parts, ignore_index=True)
print(f"DR2TOT 合并：{len(d2)} 行，覆盖营养素 {[c for c in d2.columns if c.startswith('DR2T') and c!='DR2TKCAL']}")

# 合并回分析数据集（只保留有第二日的个体）
DF2 = DF.merge(d2, on="SEQN", how="inner")
print(f"合并后：{len(DF2)} 人（有第二日膳食回顾）")

# 两日均值能量密度
for n in NUTS:
    d1 = DF2[f"DR1T{n}"]
    d2v = DF2[f"DR2T{n}"]
    kcal = (DF2["DR1TKCAL"] + DF2["DR2TKCAL"]) / 2.0
    avg = (d1 + d2v) / 2.0
    DF2[f"{n}_avg_d"] = (avg / (kcal / 1000.0)).replace([np.inf, -np.inf], np.nan)

# 标准化结局（在子样本内重新标准化，保持与 02c 一致的方法）
for c, new in [("somatic_score", "som_z"), ("cognitive_score", "cog_z")]:
    v = DF2[c].astype(float)
    DF2[new] = (v - v.mean()) / v.std()
DF2["diff_z"] = DF2["cog_z"] - DF2["som_z"]


def build_X(n):
    cols = [f"{n}_avg_d", "RIDAGEYR", "RIAGENDR", "INDFMPIR", "BMXBMI", "SMQ040", "ALQ101"]
    X = DF2[cols].astype(float).copy()
    for k in [2, 3, 4, 5]:
        X[f"race{k}"] = (DF2["RIDRETH1"] == k).astype(float)
    for y in [2009, 2011, 2013, 2015, 2017]:
        X[f"yr{y}"] = (DF2["cycle_year"] == y).astype(float)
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
    print(f"\n=== 双日膳食均值敏感性分析 === N={len(DF2)}")
    print(f"{'nutrient':8s} | {'β_diff':>9s} {'p_diff':>7s} {'q_FDR':>7s} | 方向")
    out = []
    for n in NUTS:
        X = build_X(n)
        w = DF2["WTDRD1"].values.astype(float); w /= w.mean()
        keep = np.isfinite(X).all(axis=1) & np.isfinite(DF2[f"{n}_avg_d"])
        Xk, wk = X[keep], w[keep]
        bd, _, pdiff = wls_infer(Xk, DF2.loc[keep, "diff_z"].values, wk)
        out.append((n, bd, pdiff))
    r = pd.DataFrame(out, columns=["nutrient", "beta_diff", "p_diff"])
    r["q_diff"] = bh_fdr(r["p_diff"].values)
    r["direction"] = np.where(r.beta_diff > 0, "躯体偏向(+)", "认知偏向(-)")
    for _, row in r.iterrows():
        print(f"{row.nutrient:8s} | {row.beta_diff:9.6f} {row.p_diff:7.4f} {row.q_diff:7.4f} | {row.direction}")
    op = os.path.join(ROOT, "results", "tables", "sensitivity_dr2_2day.csv")
    r.to_csv(op, index=False)
    print(f"\nSaved: {op}")
    print(f"双日显著(p<0.05): {(r.p_diff<0.05).sum()}/{len(r)}")
    print(f"双日FDR显著(q<0.05): {(r.q_diff<0.05).sum()}/{len(r)}")


if __name__ == "__main__":
    main()
