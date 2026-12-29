#!/usr/bin/env python3
"""Task 21 观测链主分析：癌症幸存者症状表型 + 膳食炎症-躯体症状轴。

研究问题（三角验证的"观测链"）：
  R1. 癌症幸存者是否比非幸存者表现出更高的躯体/认知抑郁症状负担？（表型）
  R2. 在幸存者内部，膳食炎症指数(DII)与系统性炎症(CRP)是否与躯体症状
      呈剂量-反应正相关？（营养-炎症-症状轴）
  R3. DII/CRP 是否提高对"幸存者高躯体症状负担"的区分力（ΔAUC）？

方法（复用 depression_dimensions_study 已验证口径）：
  - survey 加权（WTDRD1 归一化）
  - 结局标准化为 z 分（躯体 0-9 与认知 0-18 量纲不同）
  - 加权最小二乘 + 解析推断（02c 已验证，快速且审稿可接受）
  - BH-FDR 多重校正
  - ΔAUC（加权 logistic，200 次重采样）

产出：
  results/tables/obs1_descriptives.csv
  results/tables/obs2_survivor_phenotype.csv
  results/tables/obs3_dose_response.csv
  results/tables/obs4_delta_auc.csv
"""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DF = pd.read_csv(os.path.join(ROOT, "data", "survivor_analysis_dataset.csv"))
rng = np.random.default_rng(42)

# ---- 预处理 ----
for c, new in [("somatic_score", "som_z"), ("cognitive_score", "cog_z")]:
    v = DF[c].astype(float)
    DF[new] = (v - v.mean()) / v.std()
DF["som_dominant_z"] = DF["som_z"] - DF["cog_z"]
DF["logCRP"] = np.log(DF["CRP"].clip(lower=0.01))
DF["w"] = DF["WTDRD1"].astype(float)
DF["w"] = DF["w"] / DF["w"].mean()
CRP_AVAILABLE = DF["CRP"].notna().to_numpy()


def _norm_cdf(z):
    z = np.asarray(z, dtype=float)
    t = 1.0 / (1.0 + 0.2316419 * np.abs(z))
    poly = (((((1.330274429 * t - 1.821255978) * t + 1.781477937) * t
             - 0.356563782) * t + 0.319381530) * t)
    phi = np.exp(-0.5 * z ** 2) / np.sqrt(2 * np.pi)
    cdf = 1.0 - phi * poly
    return np.where(z >= 0, cdf, 1.0 - cdf)


def wls_coef(X, y, w, coef_idx):
    sw = np.sqrt(w)
    beta, *_ = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)
    resid = y - X @ beta
    dof = len(y) - X.shape[1]
    sigma2 = np.sum(w * resid ** 2) / dof if dof > 0 else 0.0
    cov = sigma2 * np.linalg.pinv((X * w[:, None]).T @ X)
    se = np.sqrt(np.maximum(np.diag(cov), 1e-300))
    z = beta / se
    p = 2 * (1 - _norm_cdf(np.abs(z)))
    return beta[coef_idx], se[coef_idx], p[coef_idx], beta


def build_covariates(df):
    cols = ["RIDAGEYR", "RIAGENDR", "INDFMPIR", "BMXBMI", "SMQ040", "ALQ101"]
    X = df[cols].astype(float).copy()
    for k in [2, 3, 4, 5]:
        X[f"race{k}"] = (df["RIDRETH1"] == k).astype(float)
    for y in [2009, 2011, 2013, 2015, 2017]:
        X[f"yr{y}"] = (df["cycle_year"] == y).astype(float)
    X = X.replace([np.inf, -np.inf], np.nan)
    return X


def design_matrix(df):
    Xcov = build_covariates(df)
    X = np.column_stack([np.ones(len(df)), Xcov.values])
    return np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)


def weighted_mean(df, col):
    v = df[col].astype(float)
    m = np.isfinite(v)
    if m.sum() == 0:
        return np.nan
    return np.average(v[m], weights=df["w"][m])


# =====================================================================
# 1. 描述性统计
# =====================================================================
def step1_descriptives():
    rows = []
    for grp, label in [(1, "survivor"), (0, "non-survivor")]:
        sub = DF[DF["cancer"] == grp]
        rows.append({
            "group": label,
            "n": len(sub),
            "som_mean": weighted_mean(sub, "somatic_score"),
            "cog_mean": weighted_mean(sub, "cognitive_score"),
            "phq9_total": weighted_mean(sub, "phq9_total"),
            "DII_mean": weighted_mean(sub, "DII"),
            "CRP_mean_mgdl": weighted_mean(sub, "CRP"),
            "logCRP_mean": weighted_mean(sub, "logCRP"),
            "CRP_n": sub["CRP"].notna().sum(),
            "age_mean": weighted_mean(sub, "RIDAGEYR"),
            "bmi_mean": weighted_mean(sub, "BMXBMI"),
            "female_pct": 100 * weighted_mean(sub.assign(fem=(sub["RIAGENDR"] == 2).astype(float)), "fem"),
        })
    d = pd.DataFrame(rows)
    d.to_csv(os.path.join(ROOT, "results", "tables", "obs1_descriptives.csv"), index=False)
    print("=" * 70)
    print("STEP 1 描述性统计（survey 加权）")
    print(d.round(3).to_string(index=False))
    return d


# =====================================================================
# 2. 幸存者症状表型（躯体/认知负担 + 躯体主导检验）
# =====================================================================
def step2_survivor_phenotype():
    X = design_matrix(DF)
    Xc = np.column_stack([X, DF["cancer"].values.astype(float)])
    w = DF["w"].values
    rows = []
    for out, lab in [("som_z", "som_z (somatic)"),
                     ("cog_z", "cog_z (cognitive)"),
                     ("som_dominant_z", "som_dominant_z (somatic - cognitive)")]:
        y = DF[out].values.astype(float)
        keep = np.isfinite(y)
        coef, se, p, _ = wls_coef(Xc[keep], y[keep], w[keep], coef_idx=Xc.shape[1] - 1)
        rows.append({"outcome": lab, "beta_cancer": coef, "se": se,
                     "ci_low": coef - 1.96 * se, "ci_high": coef + 1.96 * se, "p": p})
    r = pd.DataFrame(rows)
    r.to_csv(os.path.join(ROOT, "results", "tables", "obs2_survivor_phenotype.csv"), index=False)
    print("\n" + "=" * 70)
    print("STEP 2 幸存者症状表型（cancer 身份 → 躯体/认知 z 分，加权 + 协变量校正）")
    print(r.round(4).to_string(index=False))
    return r


# =====================================================================
# 3. 幸存者内部：DII / CRP → 躯体症状 剂量反应（营养-炎症-症状轴）
# =====================================================================
def step3_dose_response():
    """在幸存者中，检验 DII、logCRP 与躯体/认知症状的加权关联（校正协变量）。"""
    sub = DF[DF["cancer"] == 1].copy()
    X = design_matrix(sub)
    w = sub["w"].values

    # 标准化暴露
    for e in ["DII", "logCRP"]:
        v = sub[e].astype(float)
        sub[e + "_z"] = (v - v.mean()) / v.std()

    rows = []
    for exp, ecol in [("DII", "DII"), ("logCRP", "logCRP")]:
        for out, olab in [("som_z", "somatic"), ("cog_z", "cognitive")]:
            Xe = np.column_stack([X, sub[ecol + "_z"].values.astype(float)])
            y = sub[out].values.astype(float)
            keep = np.isfinite(y) & np.isfinite(sub[ecol + "_z"])
            coef, se, p, _ = wls_coef(Xe[keep], y[keep], w[keep], coef_idx=Xe.shape[1] - 1)
            rows.append({"exposure": exp, "outcome": olab, "beta_z": coef,
                         "se": se, "ci_low": coef - 1.96 * se,
                         "ci_high": coef + 1.96 * se, "p": p, "n": int(keep.sum())})
    r = pd.DataFrame(rows)
    # BH-FDR 校正（4 个检验）
    r["q_fdr"] = np.nan
    ps = r["p"].values
    m = len(ps)
    order = np.argsort(ps)
    q = np.empty(m)
    prev = 1.0
    for rank, idx in enumerate(order[::-1]):
        i = m - rank
        prev = min(prev, ps[idx] * m / i)
        q[idx] = prev
    r["q_fdr"] = q
    r.to_csv(os.path.join(ROOT, "results", "tables", "obs3_dose_response.csv"), index=False)
    print("\n" + "=" * 70)
    print("STEP 3 幸存者内部：DII / logCRP → 躯体/认知症状（加权，协变量校正，N_survivor=%d）" % len(sub))
    print(r.round(4).to_string(index=False))

    # 三分位剂量反应（描述性验证单调性）
    print("\n--- 剂量反应（未校正，三分位均值）---")
    for exp in ["DII", "logCRP"]:
        v = sub[exp].dropna()
        q = pd.qcut(v, 3, labels=["T1低", "T2中", "T3高"], duplicates="drop")
        tmp = sub.loc[v.index].copy()
        tmp["t"] = q
        g = tmp.groupby("t", observed=True)["som_z"].mean()
        print(f"  {exp} → somatic_z: " + ", ".join(f"{k}={val:.3f}" for k, val in g.items()))
    return r


# =====================================================================
# 4. ΔAUC：DII/CRP 对"幸存者高躯体症状"的区分力
# =====================================================================
def step4_delta_auc():
    """结局 = 幸存者中高躯体症状负担（somatic_score >= 2，有临床意义切点）。
    检验加入 DII/CRP 后，logistic 区分高躯体症状的 AUC 增量。
    注：logCRP 仅 4 周期可用，故 logCRP 的 ΔAUC 只在 CRP 非缺失子集计算。"""
    sub = DF[DF["cancer"] == 1].copy()
    sub["high_som"] = (sub["somatic_score"] >= 2).astype(float)
    X = design_matrix(sub)
    w = sub["w"].values
    y = sub["high_som"].values

    def _iwls_fit(Xm, ym, wm):
        beta = np.zeros(Xm.shape[1])
        for _ in range(40):
            eta = Xm @ beta
            p = 1.0 / (1.0 + np.exp(-np.clip(eta, -30, 30)))
            p = np.clip(p, 1e-6, 1 - 1e-6)
            W = wm * p * (1 - p)
            z = eta + (ym - p) / np.clip(p * (1 - p), 1e-6, None)
            try:
                bn = np.linalg.solve(Xm.T @ (W[:, None] * Xm), Xm.T @ (W * z))
            except np.linalg.LinAlgError:
                bn = np.linalg.lstsq(Xm.T @ (W[:, None] * Xm), Xm.T @ (W * z), rcond=None)[0]
            if np.max(np.abs(bn - beta)) < 1e-6:
                return bn
            beta = bn
        return beta

    def _auc(yt, score):
        o = np.argsort(score)
        ys = yt[o]
        np_ = ys.sum(); nn_ = len(ys) - np_
        if np_ == 0 or nn_ == 0:
            return 0.5
        ranks = np.arange(1, len(ys) + 1)[ys == 1]
        return (ranks.sum() - np_ * (np_ + 1) / 2) / (np_ * nn_)

    def _delta(add_col, add_name, X, y, w):
        base = []; plus = []
        n = len(y)
        for _ in range(200):
            idx = rng.integers(0, n, n)
            Xb, yb, wb = X[idx], y[idx], w[idx]
            beta = _iwls_fit(Xb, yb, wb)
            base.append(_auc(yb, Xb @ beta))
            Xp = np.column_stack([Xb, add_col[idx]])
            betap = _iwls_fit(Xp, yb, wb)
            plus.append(_auc(yb, Xp @ betap))
        base = np.array(base); plus = np.array(plus)
        d = plus - base
        return base.mean(), plus.mean(), d.mean(), np.percentile(d, [2.5, 97.5])

    rows = []
    for exp in ["DII", "logCRP"]:
        # 对 logCRP：只在 CRP 非缺失子集做（避免 NaN 传入 logistic）
        if exp == "logCRP":
            mask = sub["logCRP"].notna().to_numpy()
        else:
            mask = np.ones(len(sub), dtype=bool)
        v = sub[exp].astype(float)[mask]
        vz = ((v - v.mean()) / v.std()).values
        Xm = X[mask]
        wm = w[mask]
        ym = y[mask]
        a0, a1, d, ci = _delta(vz, exp, Xm, ym, wm)
        rows.append({"feature": exp, "n": int(mask.sum()), "auc_base": a0,
                     "auc_plus": a1, "delta_auc": d, "ci_low": ci[0], "ci_high": ci[1]})
    r = pd.DataFrame(rows)
    r.to_csv(os.path.join(ROOT, "results", "tables", "obs4_delta_auc.csv"), index=False)
    print("\n" + "=" * 70)
    print("STEP 4 ΔAUC：DII/CRP 对'幸存者高躯体症状'的区分力增量")
    print(r.round(4).to_string(index=False))
    return r


def main():
    os.makedirs(os.path.join(ROOT, "results", "tables"), exist_ok=True)
    print(f"Task 21 观测链主分析 | N={len(DF)} | 幸存者={int(DF['cancer'].sum())} | CRP可用={int(CRP_AVAILABLE.sum())}")
    step1_descriptives()
    step2_survivor_phenotype()
    step3_dose_response()
    step4_delta_auc()
    print("\n全部完成。")


if __name__ == "__main__":
    main()
