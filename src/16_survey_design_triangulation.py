#!/usr/bin/env python3
"""Task 22 复核分析：设计正确方差（strata + PSU）、assay 敏感性、调整后剂量反应、
观测臂 CRP->癌史 OR（三角验证的铰链）、尺度折算。

产出（results/tables/）：
  obs5_survey_design.csv      strata-only 与 strata+PSU 两套 SE 对照
  obs6_crp_assay.csv          按周期/assay 的 CRP 分布与 assay 敏感性
  obs7_triangulation.csv      观测臂 per-SD OR（癌史为结局）
  obs8_dose_response_adj.csv  三分位/四分位调整后边际均值 + RCS 非线性检验
"""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DF = pd.read_csv(os.path.join(ROOT, "data", "survivor_analysis_dataset.csv"))

# ---------- 预处理 ----------
for c, new in [("somatic_score", "som_z"), ("cognitive_score", "cog_z")]:
    v = DF[c].astype(float)
    DF[new] = (v - v.mean()) / v.std()

DF["logCRP"] = np.log(DF["CRP"].clip(lower=0.01))
DF["w"] = DF["WTDRD1"].astype(float)
DF["w"] = DF["w"] / DF["w"].mean()

# NHANES 拒答/不知道代码（7=refused, 9=don't know）归入参照类，并记录
recoded = {}
m7 = DF["SMQ040"] == 7
m9 = DF["ALQ101"] == 9
recoded["smq040_codes_7"] = int(m7.sum())
recoded["alq101_codes_9"] = int(m9.sum())
DF.loc[m7, "SMQ040"] = 3.0
DF.loc[m9, "ALQ101"] = 2.0

DF["hs_assay"] = (DF["cycle_year"] >= 2015).astype(float)
DF["stratum"] = DF["SDMVSTRA"].astype(int)
DF["psu"] = DF["SDMVSTRA"].astype(str) + "_" + DF["SDMVPSU"].astype(int).astype(str)


# ---------- 设计矩阵 ----------
def build_cov(df, smoke_numeric=True):
    X = df[["RIDAGEYR", "RIAGENDR", "INDFMPIR", "BMXBMI"]].astype(float).copy()
    X["male"] = (df["RIAGENDR"] == 1).astype(float)
    X = X.drop(columns=["RIAGENDR"])
    if smoke_numeric:
        X["smoke"] = df["SMQ040"].astype(float)
    else:
        X["smoke_some"] = (df["SMQ040"] == 2).astype(float)
        X["smoke_daily"] = (df["SMQ040"] == 1).astype(float)
    X["alcohol"] = (df["ALQ101"] == 1).astype(float)
    for k in [2, 3, 4, 5]:
        X[f"race{k}"] = (df["RIDRETH1"] == k).astype(float)
    for y in [2009, 2011, 2013, 2015, 2017]:
        X[f"yr{y}"] = (df["cycle_year"] == y).astype(float)
    return X


def design(df, extra=None, smoke_numeric=True):
    Xc = build_cov(df, smoke_numeric)
    if extra is not None:
        for name, col in extra.items():
            Xc[name] = col
    X = np.column_stack([np.ones(len(df)), Xc.values.astype(float)])
    return np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)


# ---------- 估计器 ----------
def wls_point(X, y, w):
    sw = np.sqrt(w)
    beta, *_ = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)
    return beta


def lin_var(X, resid, w, strata, psu, bread_inv=None):
    """Taylor 线性化：按层内 PSU 汇总得分向量。"""
    u = X * (w * resid)[:, None]
    if bread_inv is None:
        bread_inv = np.linalg.pinv((X * w[:, None]).T @ X)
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
    return bread_inv @ V @ bread_inv


def wls_fit(X, y, w, strata=None, psu=None):
    beta = wls_point(X, y, w)
    resid = y - X @ beta
    dof = max(len(y) - X.shape[1], 1)
    A_inv = np.linalg.pinv((X * w[:, None]).T @ X)
    sigma2 = np.sum(w * resid ** 2) / dof
    cov_model = sigma2 * A_inv
    out = {"beta": beta, "se_model": np.sqrt(np.maximum(np.diag(cov_model), 1e-300)),
           "cov_model": cov_model}
    if strata is not None:
        cov_lin = lin_var(X, resid, w, strata, psu, A_inv)
        out["se_design"] = np.sqrt(np.maximum(np.diag(cov_lin), 1e-300))
        out["cov_design"] = cov_lin
    return out


def logit_fit(X, y, w, strata=None, psu=None, iters=60):
    beta = np.zeros(X.shape[1])
    for _ in range(iters):
        eta = np.clip(X @ beta, -30, 30)
        p = 1.0 / (1.0 + np.exp(-eta))
        W = w * p * (1 - p)
        z = eta + (y - p) / np.clip(p * (1 - p), 1e-8, None)
        bn = np.linalg.pinv(X.T @ (W[:, None] * X)) @ (X.T @ (W * z))
        if np.max(np.abs(bn - beta)) < 1e-9:
            beta = bn
            break
        beta = bn
    eta = np.clip(X @ beta, -30, 30)
    p = 1.0 / (1.0 + np.exp(-eta))
    W = w * p * (1 - p)
    A_inv = np.linalg.pinv(X.T @ (W[:, None] * X))
    cov_model = A_inv
    out = {"beta": beta, "se_model": np.sqrt(np.maximum(np.diag(cov_model), 1e-300))}
    if strata is not None:
        cov_lin = lin_var(X, y - p, w, strata, psu, A_inv)
        out["se_design"] = np.sqrt(np.maximum(np.diag(cov_lin), 1e-300))
    return out


def norm_p(z):
    from scipy.stats import norm
    return 2 * (1 - norm.cdf(abs(z)))


def summarize(name, beta, se_model, se_design, idx=-1, expo=False):
    b = beta[idx]
    sm, sd = se_model[idx], (se_design[idx] if se_design is not None else np.nan)
    row = {
        "model": name,
        "estimate": np.exp(b) if expo else b,
        "ci_low_model": np.exp(b - 1.96 * sm) if expo else b - 1.96 * sm,
        "ci_high_model": np.exp(b + 1.96 * sm) if expo else b + 1.96 * sm,
        "p_model": norm_p(b / sm),
        "ci_low_design": np.exp(b - 1.96 * sd) if expo else b - 1.96 * sd,
        "ci_high_design": np.exp(b + 1.96 * sd) if expo else b + 1.96 * sd,
        "p_design": norm_p(b / sd) if np.isfinite(sd) else np.nan,
        "se_design_over_model": sd / sm if sm > 0 else np.nan,
    }
    return row


rows = []

# =====================================================================
# 1. 主分析：strata-only（模型法）vs strata+PSU（设计法）
# =====================================================================
X = design(DF)
y = DF["som_z"].values
fit = wls_fit(np.column_stack([X, DF["cancer"].values]), y, DF["w"].values,
              DF["stratum"].values, DF["psu"].values)
rows.append(summarize("cancer -> somatic (all adults)", fit["beta"], fit["se_model"], fit["se_design"]))

fit = wls_fit(np.column_stack([X, DF["cancer"].values]), DF["cog_z"].values, DF["w"].values,
              DF["stratum"].values, DF["psu"].values)
rows.append(summarize("cancer -> cognitive (all adults)", fit["beta"], fit["se_model"], fit["se_design"]))

surv = DF[DF["cancer"] == 1].copy()
surv["logCRP_z"] = (surv["logCRP"] - surv["logCRP"].mean()) / surv["logCRP"].std()
surv["DII_z"] = (surv["DII"] - surv["DII"].mean()) / surv["DII"].std()
m = surv["logCRP_z"].notna().to_numpy()
Xs = design(surv[m], {"logCRP_z": surv.loc[m, "logCRP_z"].values})
fit = wls_fit(Xs, surv.loc[m, "som_z"].values, surv.loc[m, "w"].values,
              surv.loc[m, "stratum"].values, surv.loc[m, "psu"].values)
rows.append(summarize("survivors: logCRP per SD -> somatic", fit["beta"], fit["se_model"], fit["se_design"]))

# DII：全幸存者样本（与原稿口径一致，不限于有 CRP 者）
sa = DF[DF["cancer"] == 1].copy()
sa["DII_z"] = (sa["DII"] - sa["DII"].mean()) / sa["DII"].std()
Xd_all = design(sa, {"DII_z": sa["DII_z"].values})
fit = wls_fit(Xd_all, sa["som_z"].values, sa["w"].values, sa["stratum"].values, sa["psu"].values)
rows.append(summarize("survivors(all %d): DII per SD -> somatic" % len(sa), fit["beta"],
                      fit["se_model"], fit["se_design"]))
fit = wls_fit(Xd_all, sa["cog_z"].values, sa["w"].values, sa["stratum"].values, sa["psu"].values)
rows.append(summarize("survivors(all %d): DII per SD -> cognitive" % len(sa), fit["beta"],
                      fit["se_model"], fit["se_design"]))

fit = wls_fit(Xs, surv.loc[m, "cog_z"].values, surv.loc[m, "w"].values,
              surv.loc[m, "stratum"].values, surv.loc[m, "psu"].values)
rows.append(summarize("survivors: logCRP per SD -> cognitive", fit["beta"], fit["se_model"], fit["se_design"]))

Xb = design(surv[m], {"logCRP_z": surv.loc[m, "logCRP_z"].values, "DII_z": surv.loc[m, "DII_z"].values})
fit = wls_fit(Xb, surv.loc[m, "som_z"].values, surv.loc[m, "w"].values,
              surv.loc[m, "stratum"].values, surv.loc[m, "psu"].values)
rows.append(summarize("survivors: logCRP per SD -> somatic, +DII", fit["beta"], fit["se_model"],
                      fit["se_design"], idx=-2))

# 排除 NMSC
m2 = m & (~surv["skin_only"].astype(bool)).to_numpy()
Xs2 = design(surv[m2], {"logCRP_z": surv.loc[m2, "logCRP_z"].values})
fit = wls_fit(Xs2, surv.loc[m2, "som_z"].values, surv.loc[m2, "w"].values,
              surv.loc[m2, "stratum"].values, surv.loc[m2, "psu"].values)
rows.append(summarize("survivors excl NMSC: logCRP -> somatic (n=%d)" % int(m2.sum()),
                      fit["beta"], fit["se_model"], fit["se_design"]))

# 仅 hs-CRP 周期
m3 = m & (surv["hs_assay"] == 1).to_numpy()
Xs3 = design(surv[m3], {"logCRP_z": surv.loc[m3, "logCRP_z"].values})
fit = wls_fit(Xs3, surv.loc[m3, "som_z"].values, surv.loc[m3, "w"].values,
              surv.loc[m3, "stratum"].values, surv.loc[m3, "psu"].values)
rows.append(summarize("survivors, hs-CRP cycles only: logCRP -> somatic (n=%d)" % int(m3.sum()),
                      fit["beta"], fit["se_model"], fit["se_design"]))

# assay 指示变量 + 交互
Xa = design(surv[m], {"logCRP_z": surv.loc[m, "logCRP_z"].values,
                      "hs": surv.loc[m, "hs_assay"].values,
                      "hs_x_crp": surv.loc[m, "hs_assay"].values * surv.loc[m, "logCRP_z"].values})
fit = wls_fit(Xa, surv.loc[m, "som_z"].values, surv.loc[m, "w"].values,
              surv.loc[m, "stratum"].values, surv.loc[m, "psu"].values)
rows.append(summarize("survivors: logCRP -> somatic, CRP x assay interaction", fit["beta"],
                      fit["se_model"], fit["se_design"], idx=-1))

# 吸烟哑变量
Xsm = design(surv[m], {"logCRP_z": surv.loc[m, "logCRP_z"].values}, smoke_numeric=False)
fit = wls_fit(Xsm, surv.loc[m, "som_z"].values, surv.loc[m, "w"].values,
              surv.loc[m, "stratum"].values, surv.loc[m, "psu"].values)
rows.append(summarize("survivors: logCRP -> somatic, smoking as indicators", fit["beta"],
                      fit["se_model"], fit["se_design"]))

# 每 log 单位
surv["logCRP_raw_c"] = surv["logCRP"] - surv["logCRP"].mean()
m4 = surv["logCRP_raw_c"].notna().to_numpy()
Xr = design(surv[m4], {"logCRP_raw_c": surv.loc[m4, "logCRP_raw_c"].values})
fit = wls_fit(Xr, surv.loc[m4, "som_z"].values, surv.loc[m4, "w"].values,
              surv.loc[m4, "stratum"].values, surv.loc[m4, "psu"].values)
rows.append(summarize("survivors: logCRP per log unit -> somatic", fit["beta"], fit["se_model"],
                      fit["se_design"]))

# =====================================================================
# 2. 观测臂铰链：癌史 ~ logCRP（全体有 CRP 者）
# =====================================================================
DF["logCRP_z_all"] = (DF["logCRP"] - DF["logCRP"].mean()) / DF["logCRP"].std()
crp_all = DF["logCRP_z_all"].notna().to_numpy()
Xc = design(DF[crp_all], {"logCRP_z": DF.loc[crp_all, "logCRP_z_all"].values})
fit = logit_fit(Xc, DF.loc[crp_all, "cancer"].values.astype(float), DF.loc[crp_all, "w"].values,
                DF.loc[crp_all, "stratum"].values, DF.loc[crp_all, "psu"].values)
rows.append(summarize("cancer history ~ logCRP per SD (n=%d)" % int(crp_all.sum()),
                      fit["beta"], fit["se_model"], fit["se_design"], expo=True))
tri_obs = dict(rows[-1])

# 不含 NMSC 病例
keep = crp_all & (~DF["skin_only"].astype(bool)).to_numpy()
Xc2 = design(DF[keep], {"logCRP_z": DF.loc[keep, "logCRP_z_all"].values})
fit = logit_fit(Xc2, DF.loc[keep, "cancer"].values.astype(float), DF.loc[keep, "w"].values,
                DF.loc[keep, "stratum"].values, DF.loc[keep, "psu"].values)
rows.append(summarize("cancer history excl NMSC cases ~ logCRP per SD (n=%d)" % int(keep.sum()),
                      fit["beta"], fit["se_model"], fit["se_design"], expo=True))

# 仅 hs 周期
keep2 = crp_all & (DF["hs_assay"] == 1).to_numpy()
Xc3 = design(DF[keep2], {"logCRP_z": DF.loc[keep2, "logCRP_z_all"].values})
fit = logit_fit(Xc3, DF.loc[keep2, "cancer"].values.astype(float), DF.loc[keep2, "w"].values,
                DF.loc[keep2, "stratum"].values, DF.loc[keep2, "psu"].values)
rows.append(summarize("cancer history ~ logCRP, hs cycles only (n=%d)" % int(keep2.sum()),
                      fit["beta"], fit["se_model"], fit["se_design"], expo=True))

res = pd.DataFrame(rows)


def bh(p):
    p = np.asarray(p, float)
    m = len(p)
    o = np.argsort(p)
    q = np.empty(m)
    prev = 1.0
    for rank, idx in enumerate(o[::-1]):
        i = m - rank
        prev = min(prev, p[idx] * m / i)
        q[idx] = prev
    return q


combo = ["survivors: logCRP per SD -> somatic", "survivors: logCRP per SD -> cognitive",
         "survivors(all 2850): DII per SD -> somatic", "survivors(all 2850): DII per SD -> cognitive"]
res["q_design_4tests"] = np.nan
res["q_model_4tests"] = np.nan
mask = res["model"].isin(combo)
res.loc[mask, "q_design_4tests"] = bh(res.loc[mask, "p_design"].values)
res.loc[mask, "q_model_4tests"] = bh(res.loc[mask, "p_model"].values)
res.to_csv(os.path.join(ROOT, "results", "tables", "obs5_survey_design.csv"), index=False)
print("=" * 90)
print("obs5 设计正确方差对照（model = 原稿模型法；design = 层+PSU 线性化）")
print(res.round(4).to_string(index=False))
print("\n重编码：", recoded)

# =====================================================================
# 3. CRP 按周期/assay
# =====================================================================
def wq(v, w, qs):
    o = np.argsort(v)
    v, w = np.asarray(v)[o], np.asarray(w)[o]
    cw = np.cumsum(w) / w.sum()
    return [float(np.interp(q, cw, v)) for q in qs]


arows = []
for (cyc, assay), g in DF.groupby(["cycle", "hs_assay"]):
    v = g["CRP"].dropna()
    if len(v) == 0:
        arows.append({"cycle": cyc, "assay": "not measured", "n_crp": 0})
        continue
    w = g.loc[v.index, "w"].values
    qs = wq(v.values, w, [0.25, 0.5, 0.75])
    arows.append({"cycle": cyc,
                  "assay": "hs-CRP (mg/L / 10)" if assay == 1 else "nephelometry (mg/dL)",
                  "n_crp": int(len(v)),
                  "wmean_mgdl": float(np.average(v.values, weights=w)),
                  "wmedian_mgdl": qs[1], "wp25": qs[0], "wp75": qs[2],
                  "pct_below_0.02": float(100 * np.average((v.values <= 0.02).astype(float), weights=w))})
assay_tab = pd.DataFrame(arows)
assay_tab.to_csv(os.path.join(ROOT, "results", "tables", "obs6_crp_assay.csv"), index=False)
print("\n" + "=" * 90)
print("obs6 CRP 按周期/assay")
print(assay_tab.round(3).to_string(index=False))

# =====================================================================
# 4. 调整后剂量反应：三分位/四分位边际均值 + RCS 非线性
# =====================================================================
def margins_by_group(sub, group, y, extra_cols=None):
    """group: 分类列；返回各水平加权边际均值（协变量取全样本分布）。"""
    d = sub.copy()
    lv = sorted(d[group].dropna().unique())
    Xg = design(d, {**{c: d[c].values for c in (extra_cols or [])},
                    **{f"g{i}": (d[group] == g).astype(float) for i, g in enumerate(lv)}})
    fit = wls_fit(Xg, d[y].values, d["w"].values, d["stratum"].values, d["psu"].values)
    beta = fit["beta"]
    out = []
    for i, g in enumerate(lv):
        d2 = d.copy()
        for j, g2 in enumerate(lv):
            d2[f"g{j}"] = float(j == i)
        Xm = design(d2, {**{c: d2[c].values for c in (extra_cols or [])},
                         **{f"g{j}": d2[f"g{j}"].values for j in range(len(lv))}})
        pred = Xm @ beta
        mu = np.average(pred, weights=d2["w"].values)
        out.append({"group": str(g), "n": int((d[group] == g).sum()), "adj_mean_z": mu})
    return out


sub = surv[m].copy()
sub["tertile"] = pd.qcut(sub["logCRP"], 3, labels=["T1", "T2", "T3"])
sub["quartile"] = pd.qcut(sub["logCRP"], 4, labels=["Q1", "Q2", "Q3", "Q4"])
t_rows = []
for lab, col in [("tertile", "tertile"), ("quartile", "quartile")]:
    for r in margins_by_group(sub, col, "som_z"):
        r["grouping"] = lab
        r["median_crp"] = float(sub.loc[sub[col].astype(str) == r["group"], "CRP"].median())
        t_rows.append(r)

# 另报未调整均值（原稿口径），便于对照
for lab, col in [("tertile", "tertile"), ("quartile", "quartile")]:
    for g, gg in sub.groupby(col, observed=True):
        t_rows.append({"grouping": lab + "_crude", "group": str(g), "n": int(len(gg)),
                       "adj_mean_z": float(np.average(gg["som_z"], weights=gg["w"])),
                       "median_crp": float(gg["CRP"].median())})

# RCS（3 节点，Harrell 参数化）非线性检验
xs = sub["logCRP"].values
k1, k2, k3 = np.percentile(xs, [10, 50, 90])


def rcs_nonlin(x):
    t1 = np.maximum(x - k1, 0) ** 3
    t2 = np.maximum(x - k2, 0) ** 3
    t3 = np.maximum(x - k3, 0) ** 3
    return (t1 - (k3 - k1) / (k3 - k2) * t2 + (k2 - k1) / (k3 - k2) * t3) / (k3 - k1) ** 2


nl = rcs_nonlin(xs)
Xr2 = design(sub, {"crp_lin": xs, "crp_nl": nl})
fit = wls_fit(Xr2, sub["som_z"].values, sub["w"].values, sub["stratum"].values, sub["psu"].values)
idx_nl = Xr2.shape[1] - 1
t_rows.append({"grouping": "rcs", "group": "nonlinear_term",
               "n": int(len(sub)), "adj_mean_z": fit["beta"][idx_nl],
               "p": float(norm_p(fit["beta"][idx_nl] / fit["se_design"][idx_nl]))})
t_rows.append({"grouping": "rcs", "group": "linear_term",
               "n": int(len(sub)), "adj_mean_z": fit["beta"][Xr2.shape[1] - 2],
               "p": float(norm_p(fit["beta"][Xr2.shape[1] - 2] / fit["se_design"][Xr2.shape[1] - 2]))})

dr = pd.DataFrame(t_rows)
dr.to_csv(os.path.join(ROOT, "results", "tables", "obs8_dose_response_adj.csv"), index=False)
print("\n" + "=" * 90)
print("obs8 调整后剂量反应 + RCS")
print(dr.round(3).to_string(index=False))

pd.DataFrame([tri_obs]).to_csv(os.path.join(ROOT, "results", "tables", "obs7_triangulation.csv"), index=False)
print("\n观测臂铰链：", {k: round(v, 4) if isinstance(v, float) else v for k, v in tri_obs.items()})
print("\n完成")
