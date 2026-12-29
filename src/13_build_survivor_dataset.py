#!/usr/bin/env python3
"""Task 20: 构建 Next Cancer 癌症幸存者分析数据集。

在现有 analysis_dataset.csv（30,361人，已清洗）基础上：
1. 从 DR1TOT 原始 XPT 提取完整 DII 组分（现有 CSV 只存了 14 个营养素）
2. 合并 MCQ（癌症史 MCQ220 + 癌种 MCQ230A/B/C/D）
3. 合并 CRP(2007-2010) / HSCRP(2015-2018) 炎症指标
4. 计算 DII（膳食炎症指数，NHANES 可用 22 组分；Shivappa 2014）
5. 生成癌症分组标志 + 皮肤癌排除标志

输出: data/survivor_analysis_dataset.csv
"""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
BASE_CSV = os.path.join(ROOT, "data", "analysis_dataset.csv")
OUT_CSV = os.path.join(ROOT, "data", "survivor_analysis_dataset.csv")

CYCLES = [(2007, "E"), (2009, "F"), (2011, "G"),
          (2013, "H"), (2015, "I"), (2017, "J")]


def sas_zero_clean(s):
    """SAS XPT 的 '0' 读成 ~5.4e-79，必须归零。"""
    s = pd.to_numeric(s, errors="coerce")
    return s.mask((s > 0) & (s < 1e-70), 0.0)


# ============ DII 28 组分（Shivappa 2014），带全局均值/标准差 ============
# 用于 z-score: z = (摄入 - 全局均值) / 全局标准差
# 能量调整: 组分 / 1000 kcal
# 数值取自 DII 标准参考文献（Shivappa et al. 2014, Public Health Nutrition）
# 每个组分有: (全局均值, 全局标准差, 炎症效应分)
DII_PARAMS = {
    # 抗炎组分（负分）
    "DR1TALCO": (13.98, 3.72, -0.278),   # alcohol (g)
    "DR1TFIBE": (18.8, 4.9, -0.663),      # fiber (g)
    "DR1TVB1": (1.70, 0.66, -0.098),      # thiamin (mg)
    "DR1TVB2": (1.70, 0.63, -0.068),      # riboflavin (mg)
    "DR1TNIAC": (25.90, 11.77, -0.246),   # niacin (mg)
    "DR1TVB6": (1.47, 0.74, -0.365),      # vit B6 (mg)
    "DR1TFOLA": (273.0, 70.7, -0.190),    # folate (ug)
    "DR1TVB12": (5.15, 2.70, 0.106),      # vit B12 (ug) [注意: B12 是促炎正分]
    "DR1TVC": (118.2, 43.46, -0.424),     # vit C (mg)
    "DR1TVD": (6.26, 2.21, -0.446),       # vit D (ug)
    "DR1TATOC": (8.73, 1.49, -0.419),     # alpha-tocopherol (mg)
    "DR1TMAGN": (310.1, 139.4, -0.484),   # magnesium (mg)
    "DR1TZINC": (9.84, 2.19, -0.313),     # zinc (mg)
    "DR1TSELEN": (8.6, 2.1, -0.191),      # selenium (ug) [缺，跳过]
    # 促炎组分（正分）
    "DR1TKCAL": (2056.0, 338.0, 0.180),   # energy (kcal)
    "DR1TPROT": (79.4, 13.9, 0.021),      # protein (g)
    "DR1TCARB": (272.2, 40.0, 0.097),     # carbohydrate (g)
    "DR1TTFAT": (71.4, 19.4, 0.298),      # total fat (g)
    "DR1TSFAT": (28.6, 8.0, 0.373),       # saturated fat (g)
    "DR1TMFAT": (27.0, 6.1, -0.009),      # monounsaturated (g)
    "DR1TPFAT": (13.0, 3.6, -0.337),      # polyunsaturated (g)
    "DR1TCHOL": (279.4, 51.2, 0.110),     # cholesterol (mg)
    "DR1TIRON": (13.35, 3.71, 0.032),     # iron (mg)
}


def compute_dii(df):
    """计算能量调整后的 DII。缺失组分跳过，用可用组分计算。"""
    # 逐周期读取 DR1TOT 的完整组分
    # df 已经按 cycle 合并，这里需要 DR1TOT 原始值
    # 由于 base CSV 没有这些组分，我们在此函数内重新 merge
    pass


def main():
    print("=" * 78)
    print("Task 20: 构建癌症幸存者分析数据集")
    print("=" * 78)

    base = pd.read_csv(BASE_CSV)
    print(f"基础数据集: {len(base)} 人, {len(base.columns)} 列")

    # ---- 1. 从 DR1TOT 提取完整 DII 组分 ----
    # 按 SEQN + cycle 合并。DR1TOT 的组分需要从原始 XPT 提取
    dii_cols = list(DII_PARAMS.keys())
    dr1_parts = []
    for year, sfx in CYCLES:
        fp = os.path.join(RAW, f"DR1TOT_{year}-{year+1}.xpt")
        if not os.path.exists(fp):
            continue
        d = pd.read_sas(fp, format="xport")
        keep = ["SEQN"] + [c for c in dii_cols if c in d.columns]
        d = d[keep].copy()
        for c in keep[1:]:
            d[c] = sas_zero_clean(d[c])
        dr1_parts.append(d)
    dr1 = pd.concat(dr1_parts, ignore_index=True)
    print(f"DR1TOT 完整组分: {len(dr1)} 行")

    # ---- 2. 合并 MCQ 癌症史 ----
    mcq_parts = []
    for year, sfx in CYCLES:
        fp = os.path.join(RAW, f"MCQ_{year}-{year+1}.xpt")
        if not os.path.exists(fp):
            continue
        d = pd.read_sas(fp, format="xport")
        cols = ["SEQN", "MCQ220"]
        for c in ["MCQ230A", "MCQ230B", "MCQ230C", "MCQ230D"]:
            if c in d.columns:
                cols.append(c)
        d = d[cols].copy()
        d["MCQ220"] = sas_zero_clean(d["MCQ220"])
        for c in cols[2:]:
            if c in d.columns:
                d[c] = sas_zero_clean(d[c])
        d["cycle"] = f"{year}-{year+1}"
        mcq_parts.append(d)
    mcq = pd.concat(mcq_parts, ignore_index=True)
    print(f"MCQ 癌症史: {len(mcq)} 行")

    # ---- 3. 合并 CRP / HSCRP ----
    infl_parts = []
    for year, sfx, fname, col in [
        (2007, "E", "CRP", "LBXCRP"),
        (2009, "F", "CRP", "LBXCRP"),
        (2015, "I", "HSCRP", "LBXHSCRP"),
        (2017, "J", "HSCRP", "LBXHSCRP"),
    ]:
        fp = os.path.join(RAW, f"{fname}_{year}-{year+1}.xpt")
        if not os.path.exists(fp):
            continue
        d = pd.read_sas(fp, format="xport")
        if col not in d.columns:
            continue
        d = d[["SEQN", col]].copy()
        d[col] = pd.to_numeric(d[col], errors="coerce")
        if fname == "HSCRP":
            # LBXHSCRP 单位是 mg/L，LBXCRP 是 mg/dL；统一换算为 mg/dL，避免跨周期量纲混用
            d[col] = d[col] / 10.0
        d = d.rename(columns={col: "CRP"})  # 先统一列名，避免 concat 产生 CRP.1
        d["cycle"] = f"{year}-{year+1}"
        infl_parts.append(d)
    infl = pd.concat(infl_parts, ignore_index=True) if infl_parts else pd.DataFrame(columns=["SEQN", "cycle", "CRP"])
    print(f"炎症指标: {len(infl)} 行 (CRP 2007-10 + HSCRP 2015-18)")

    # ---- 4. 合并到 base ----
    df = base.merge(dr1, on="SEQN", how="left", suffixes=("", "_dr1"))
    df = df.merge(mcq, on=["SEQN", "cycle"], how="left")
    # 炎症指标：按 SEQN+cycle 合并
    df = df.merge(infl, on=["SEQN", "cycle"], how="left")

    print(f"\n合并后: {len(df)} 行")

    # ---- 5. 癌症分组 ----
    df["cancer"] = (df["MCQ220"] == 1).astype(int)  # 1=幸存者, 0=非幸存者
    # 癌种类型编码
    # 非黑色素瘤皮肤癌 = 32, 未知皮肤癌 = 33
    skin_cols = [c for c in ["MCQ230A", "MCQ230B", "MCQ230C"] if c in df.columns]
    def is_skin_only(row):
        types = [row[c] for c in skin_cols if pd.notna(row[c])]
        if not types:
            return False
        # 所有报告的癌种都是皮肤癌（32 或 33）
        return all(t in (32.0, 33.0) for t in types)
    df["skin_only"] = df.apply(is_skin_only, axis=1)

    # 癌种分组（主要癌种，用于亚组）
    def cancer_group(row):
        t = row.get("MCQ230A", np.nan)
        mapping = {10: "urinary", 14: "breast", 15: "gynec", 16: "digestive",
                   17: "digestive", 22: "digestive", 23: "lung", 25: "melanoma",
                   28: "gynec", 29: "digestive", 30: "prostate", 31: "digestive",
                   32: "skin", 33: "skin", 35: "digestive", 38: "gynec",
                   37: "other", 39: "other"}
        if pd.isna(t):
            return np.nan
        return mapping.get(t, "other")
    df["cancer_group"] = df.apply(cancer_group, axis=1)

    # ---- 6. 计算 DII ----
    # 能量调整 + z-score
    for comp, (mean, sd, score) in DII_PARAMS.items():
        if comp not in df.columns:
            continue
        # 能量调整 (per 1000 kcal)；能量本身按总 kcal 计，不能再除以能量（否则恒为 1000）
        if comp == "DR1TKCAL":
            adj = df[comp].astype(float)
        else:
            adj = df[comp] / (df["DR1TKCAL"] / 1000.0)
        adj = adj.replace([np.inf, -np.inf], np.nan)
        # z-score
        z = (adj - mean) / sd
        df[f"{comp}_dii"] = z * score
    dii_terms = [f"{c}_dii" for c in DII_PARAMS.keys() if f"{c}_dii" in df.columns]
    df["DII"] = df[dii_terms].sum(axis=1, min_count=1)
    print(f"DII 计算完成，使用 {len(dii_terms)} 个组分")

    # ---- 7. 输出 ----
    # 只保留关键列 + 原有列，避免列爆炸
    keep_cols = [
        "SEQN", "cycle", "cycle_year",
        # 结局
        "somatic_score", "cognitive_score", "phq9_total",
        # 癌症
        "cancer", "cancer_group", "skin_only", "MCQ230A", "MCQ230B", "MCQ230C",
        # 炎症
        "CRP",
        # 暴露 DII + 营养素
        "DII",
        # 协变量
        "RIDAGEYR", "RIAGENDR", "RIDRETH1", "INDFMPIR", "BMXBMI", "SMQ040", "ALQ101",
        "SDMVPSU", "SDMVSTRA", "WTDRD1",
        # 原有营养素（保留用于后续）
        "DR1TKCAL", "DR1TVC", "DR1TVD", "DR1TZINC", "DR1TMAGN", "DR1TCALC",
        "DR1TIRON", "DR1TVB12", "DR1TVB6", "DR1TFIBE", "DR1TPOTA", "DR1TSODI",
        "DR1TATOC",
    ]
    keep_cols = [c for c in keep_cols if c in df.columns]
    out = df[keep_cols].copy()
    out.to_csv(OUT_CSV, index=False)
    print(f"\nSaved: {OUT_CSV} ({len(out)} 行, {len(out.columns)} 列)")

    # ---- 8. 汇总 ----
    print("\n" + "=" * 78)
    print("癌症幸存者分布:")
    print(out["cancer"].value_counts().to_string())
    print("\n癌种分布 (cancer_group, 幸存者):")
    print(out.loc[out["cancer"] == 1, "cancer_group"].value_counts(dropna=False).to_string())
    print("\nDII 描述:")
    print(out["DII"].describe().round(3).to_string())
    print("\nCRP 覆盖:")
    print(f"  幸存者有 CRP: {((out['cancer'] == 1) & out['CRP'].notna()).sum()}")
    print(f"  非幸存者有 CRP: {((out['cancer'] == 0) & out['CRP'].notna()).sum()}")
    print(f"  排除皮肤癌后幸存者: {((out['cancer'] == 1) & (~out['skin_only'])).sum()}")


if __name__ == "__main__":
    main()
