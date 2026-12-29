#!/usr/bin/env python3
"""加权多元线性回归（解析标准误，纯 numpy，速度快）。

模型: score ~ nutrient_density + age + sex + race(4) + PIR + BMI + smoke + alcohol + year(5)
权重: WTDRD1，归一化到均值1
推断: WLS 协方差 beta_var = sigma2 * (X'WX)^-1；大样本 t≈z，p=2*(1-Phi(|z|))
维度差异: 两回归系数差，方差按独立近似相加（保守），z 检验
Phi 用 numpy 无 scipy： Abramowitz-Stegun 近似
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
    # Abramowitz-Stegun 7.1.26, |err|<7.5e-8
    z = np.asarray(z, dtype=float)
    t = 1.0 / (1.0 + 0.2316419 * np.abs(z))
    poly = (((((1.330274429 * t - 1.821255978) * t + 1.781477937) * t
             - 0.356563782) * t + 0.319381530) * t)
    phi = np.exp(-0.5 * z ** 2) / np.sqrt(2 * np.pi)
    cdf = 1.0 - phi * poly
    return np.where(z >= 0, cdf, 1.0 - cdf)


def wls_infer(X, y, w):
    sw = np.sqrt(w)
    Xw, yw = X * sw[:, None], y * sw
    beta, *_ = np.linalg.lstsq(Xw, yw, rcond=None)
    resid = y - X @ beta
    # 加权残差平方和 / 自由度
    sigma2 = np.sum(w * resid ** 2) / (len(y) - X.shape[1])
    XtWX_inv = np.linalg.pinv((X * w[:, None]).T @ X)
    var = sigma2 * np.diag(XtWX_inv)
    se = np.sqrt(np.maximum(var, 0))
    z = beta / se
    p = 2 * (1 - norm_cdf(np.abs(z)))
    return beta, se, p


def fit(n, outcome):
    X = build_X(n)
    y = DF[outcome].values.astype(float)
    w = DF["WTDRD1"].values.astype(float)
    w = w / w.mean()
    keep = np.isfinite(y) & np.isfinite(X).all(axis=1) & np.isfinite(DF[n + "_d"])
    beta, se, p = wls_infer(X[keep], y[keep], w[keep])
    return beta[1], se[1], p[1], keep.sum()


def main():
    print(f"N={len(DF)} | score ~ nutrient/1000kcal + 年龄 性别 种族 PIR BMI 吸烟 饮酒 周期 | WTDRD1")
    print(f"{'nutrient':10s} {'β_som':>9s} {'se':>7s} {'p_som':>8s} | {'β_cog':>9s} {'se':>7s} {'p_cog':>8s} | {'Δβ':>8s} {'z':>6s} {'p_diff':>8s}")
    out = []
    for n in NUTS:
        bs, ss, ps, ns = fit(n, "somatic_score")
        bc, sc, pc, nc = fit(n, "cognitive_score")
        # 两维度系数差（近似独立）
        delta = bc - bs
        se_d = np.sqrt(ss ** 2 + sc ** 2)
        z = delta / se_d
        p_diff = 2 * (1 - norm_cdf(abs(z)))
        name = n.replace("DR1T", "")
        print(f"{name:10s} {bs:9.4f} {ss:7.4f} {ps:8.4f} | {bc:9.4f} {sc:7.4f} {pc:8.4f} | {delta:8.4f} {z:6.2f} {p_diff:8.4f}")
        out.append((name, bs, ss, ps, bc, sc, pc, delta, p_diff, ns))
    r = pd.DataFrame(out, columns=["nutrient", "beta_som", "se_som", "p_som",
                                   "beta_cog", "se_cog", "p_cog", "delta_beta",
                                   "p_diff", "n"])
    op = os.path.join(ROOT, "results", "tables", "regression_results.csv")
    r.to_csv(op, index=False)
    print(f"\nSaved: {op}")


if __name__ == "__main__":
    main()
