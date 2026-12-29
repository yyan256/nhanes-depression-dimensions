#!/usr/bin/env python3
"""核算 Next Cancer 观测链样本量底表。

关键问题（决定观测链成败）：
1. MCQ220 (Ever told you had cancer) 在 2007-2018 六周期各有多少"是"（幸存者）？
2. 幸存者里，同时有 PHQ-9 躯体/认知完整分 + 膳食 DII + 权重的有多少？
3. CRP(2007-2010) 与 HSCRP(2015-2018) 的炎症指标覆盖了多少幸存者？
"""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")

CYCLES = [(2007, "E"), (2009, "F"), (2011, "G"),
          (2013, "H"), (2015, "I"), (2017, "J")]

def read_xpt(tab, year, sfx):
    fp = os.path.join(RAW, f"{tab}_{year}-{year+1}.xpt")
    if not os.path.exists(fp):
        return None
    return pd.read_sas(fp, format="xport")


def sas_zero_clean(s):
    s = pd.to_numeric(s, errors="coerce")
    return s.mask((s > 0) & (s < 1e-70), 0.0)


def main():
    print("=" * 78)
    print("Next Cancer 观测链 · 样本量底表核算")
    print("=" * 78)

    rows = []
    for year, sfx in CYCLES:
        mcq = read_xpt("MCQ", year, sfx)
        dpq = read_xpt("DPQ", year, sfx)
        dr1 = read_xpt("DR1TOT", year, sfx)
        demo = read_xpt("DEMO", year, sfx)
        crp = read_xpt("CRP", year, sfx)
        if crp is None:
            crp = read_xpt("HSCRP", year, sfx)

        # MCQ220 癌症史
        if mcq is None or "MCQ220" not in mcq.columns:
            print(f"[{year}-{year+1}] MCQ 缺失或无 MCQ220 列 → 跳过")
            continue
        mcq220 = sas_zero_clean(mcq["MCQ220"])
        n_mcq = mcq220.notna().sum()
        n_cancer = (mcq220 == 1).sum()
        n_no = (mcq220 == 2).sum()
        # 有效(1=yes, 2=no) 之外的 7/9 视为缺失

        # 癌症类型 MCQ230a (What kind of cancer) 与诊断年龄 MCQ240a
        has_type = ("MCQ230a" in mcq.columns)

        # 幸存者完整分析样本：癌症=1 且 成人 且 有躯体+认知分 且 膳食能量>100 且 有膳食权重
        surv_ids = set(mcq.loc[mcq220 == 1, "SEQN"].values)
        n_surv_raw = len(surv_ids)

        # 与 DPQ 躯体/认知条目交集
        som_cols = ["DPQ030", "DPQ040", "DPQ050"]
        cog_cols = ["DPQ010", "DPQ020", "DPQ060", "DPQ070", "DPQ080", "DPQ090"]
        if dpq is not None and all(c in dpq.columns for c in som_cols + cog_cols):
            dpq_s = dpq[["SEQN"] + som_cols + cog_cols].copy()
            for c in som_cols + cog_cols:
                dpq_s[c] = sas_zero_clean(dpq_s[c]).where(
                    lambda v: v.isin([0, 1, 2, 3]))
            dpq_s["som_ok"] = dpq_s[som_cols].notna().sum(axis=1) >= 2
            dpq_s["cog_ok"] = dpq_s[cog_cols].notna().sum(axis=1) >= 5
            dpq_s["phq_ok"] = dpq_s["som_ok"] & dpq_s["cog_ok"]
            phq_surv = dpq_s[dpq_s["SEQN"].isin(surv_ids)]
            n_surv_phq = phq_surv["phq_ok"].sum()
        else:
            n_surv_phq = np.nan

        # 膳食可算 DII（有 DR1TOT 且能量>100）
        if dr1 is not None and "DR1TKCAL" in dr1.columns:
            kcal = sas_zero_clean(dr1["DR1TKCAL"])
            dr1_surv = dr1[dr1["SEQN"].isin(surv_ids) & (kcal > 100)]
            n_surv_diet = len(dr1_surv)
        else:
            n_surv_diet = np.nan

        # 成人 + 权重
        if demo is not None and "RIDAGEYR" in demo.columns:
            demo_s = demo[demo["SEQN"].isin(surv_ids) &
                          (demo["RIDAGEYR"] >= 18)]
            n_surv_adult = len(demo_s)
        else:
            n_surv_adult = np.nan

        # CRP / HSCRP 覆盖的幸存者
        if crp is not None:
            crp_col = "LBXCRP" if "LBXCRP" in crp.columns else \
                      ("LBXHSCRP" if "LBXHSCRP" in crp.columns else None)
            if crp_col:
                crp_s = crp[["SEQN", crp_col]].copy()
                crp_s[crp_col] = pd.to_numeric(crp_s[crp_col], errors="coerce")
                crp_surv = crp_s[crp_s["SEQN"].isin(surv_ids) & crp_s[crp_col].notna()]
                n_surv_crp = len(crp_surv)
            else:
                n_surv_crp = np.nan
        else:
            n_surv_crp = np.nan

        rows.append({
            "cycle": f"{year}-{year+1}",
            "mcq_total": n_mcq,
            "cancer_yes": n_cancer,
            "cancer_no": n_no,
            "surv_phq_complete": n_surv_phq,
            "surv_adult": n_surv_adult,
            "surv_diet": n_surv_diet,
            "surv_crp": n_surv_crp,
            "has_cancer_type": has_type,
        })
        print(f"[{year}-{year+1}] MCQ有效={n_mcq} 癌症=1:{n_cancer} "
              f"幸存者PHQ完整≈{n_surv_phq} 成人≈{n_surv_adult} "
              f"有膳食≈{n_surv_diet} 有CRP/HSCRP≈{n_surv_crp}")

    df = pd.DataFrame(rows)
    print("\n" + "=" * 78)
    print("汇总：")
    print(df.to_string(index=False))
    print("\n合计 癌症幸存者 =", df["cancer_yes"].sum())
    print("合计 幸存者PHQ完整 ≈", df["surv_phq_complete"].sum())
    print("合计 幸存者CRP/HSCRP覆盖 ≈", df["surv_crp"].sum())

    # 关键：完整分析样本（癌症=1 且 PHQ完整 且 有膳食 且 成人）
    # 需要在主数据集构建时精确算，这里给粗估
    out = os.path.join(ROOT, "results", "tables", "sample_size_survivor.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    df.to_csv(out, index=False)
    print("\nSaved:", out)


if __name__ == "__main__":
    main()
