#!/usr/bin/env python3
"""加权多元线性回归（纯 numpy 实现，不依赖 statsmodels/scipy）。

目的：校正混杂后，检验每个营养素(能量密度)与躯体/认知两维度子分的关联，
并检验同一营养素对两维度的回归系数差异。

模型: score ~ nutrient_density + age + sex + race + PIR + BMI + smoke + alcohol + year dummies
权重: WTDRD1（归一化）
推断: bootstrap (B=500) 得系数 95%CI 与 p 值；维度差异用 bootstrap 分布差。
"""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DF = pd.read_csv(os.path.join(ROOT, "data", "analysis_dataset.csv"))
rng = np.random.default_rng(42)
B = 200

# 营养素（能量密度，每1000kcal）
NUTS = ["DR1TVC", "DR1TVD", "DR1TZINC", "DR1TMAGN", "DR1TCALC",
        "DR1TIRON", "DR1TVB12", "DR1TVB6", "DR1TFIBE", "DR1TPOTA",
        "DR1TSODI", "DR1TATOC"]
for n in NUTS:
    DF[n + "_d"] = DF[n] / (DF["DR1TKCAL"] / 1000.0)
    DF[n + "_d"] = DF[n + "_d"].replace([np.inf, -np.inf], np.nan)

# 协变量矩阵
def build_X(df, nutrient):
    cols = [nutrient + "_d",
            "RIDAGEYR", "RIAGENDR", "INDFMPIR", "BMXBMI",
            "SMQ040", "ALQ101"]
    X = df[cols].copy().astype(float)
    # 种族 dummy (RIDRETH1: 1-5)
    for k in [2, 3, 4, 5]:
        X[f"race{k}"] = (df["RIDRETH1"] == k).astype(float)
    # 周期 dummy
    for y in [2009, 2011, 2013, 2015, 2017]:
        X[f"yr{y}"] = (df["cycle_year"] == y).astype(float)
    X = X.replace([np.inf, -np.inf], np.nan)
    X = X.fillna(X.median())
    return np.column_stack([np.ones(len(X)), X.values])


def wls(X, y, w):
    """加权最小二乘：解 (X'WX) beta = X'Wy"""
    sw = np.sqrt(w)
    Xw, yw = X * sw[:, None], y * sw
    beta, *_ = np.linalg.lstsq(Xw, yw, rcond=None)
    return beta


def fit_with_boot(df, nutrient, outcome):
    X = build_X(df, nutrient)
    y = df[outcome].values.astype(float)
    w = df["WTDRD1"].values.astype(float)
    w = w / w.mean()
    keep = np.isfinite(y) & np.isfinite(X).all(axis=1) & np.isfinite(df[nutrient + "_d"])
    X, y, w = X[keep], y[keep], w[keep]
    beta = wls(X, y, w)
    coef = beta[1]  # 营养素密度系数
    # bootstrap
    n = len(y)
    boots = np.empty(B)
    for b in range(B):
        idx = rng.integers(0, n, n)
        boots[b] = wls(X[idx], y[idx], w[idx])[1]
    se = boots.std(ddof=1)
    ci = np.percentile(boots, [2.5, 97.5])
    p = 2 * (1 - min((boots <= 0).mean(), (boots >= 0).mean()))
    return coef, se, ci, p, boots


def main():
    print(f"N total={len(DF)}, bootstrap B={B}")
    print(f"{'nutrient':10s} {'β_som':>9s} {'p_som':>8s} {'β_cog':>9s} {'p_cog':>8s} {'Δβ':>8s} {'p_diff':>8s}")
    results = []
    for n in NUTS:
        cs, ses, cis, ps, bs = fit_with_boot(DF, n, "somatic_score")
        cc, sec, cic, pc, bc = fit_with_boot(DF, n, "cognitive_score")
        diff = cc - cs
        bd = bc - bs
        pd_ = 2 * (1 - min((bd <= 0).mean(), (bd >= 0).mean()))
        name = n.replace("DR1T", "")
        print(f"{name:10s} {cs:9.4f} {ps:8.4f} {cc:9.4f} {pc:8.4f} {diff:8.4f} {pd_:8.4f}")
        results.append((name, cs, ps, cc, pc, diff, pd_))
    r = pd.DataFrame(results, columns=["nutrient", "beta_som", "p_som",
                                       "beta_cog", "p_cog", "delta_beta", "p_diff"])
    out = os.path.join(ROOT, "results", "tables", "regression_results.csv")
    r.to_csv(out, index=False)
    print(f"\nSaved: {out}")


if __name__ == "__main__":
    main()
