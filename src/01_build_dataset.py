#!/usr/bin/env python3
"""合并 NHANES 六周期 XPT → 个体级分析数据集。

结局: 躯体子分(DPQ030,040,050) 0-9；认知-情感子分(DPQ010,020,060,070,080,090) 0-18
暴露: DR1TOT 营养素
混杂: DEMO/BMX/SMQ/ALQ
权重: WTDRD1 (主), WTSA2YR (敏感)
"""
import os
import sys
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
OUT = os.path.join(ROOT, "data", "analysis_dataset.csv")

CYCLES = [(2007, "E"), (2009, "F"), (2011, "G"),
          (2013, "H"), (2015, "I"), (2017, "J")]

# PHQ-9 维度: 编码 0-3 有效; 7=拒绝, 9=不知道 → NaN
PHQ_ITEMS = {
    "somatic": ["DPQ030", "DPQ040", "DPQ050"],
    "cognitive": ["DPQ010", "DPQ020", "DPQ060", "DPQ070", "DPQ080", "DPQ090"],
}

NUTRIENTS = [
    "DR1TVC", "DR1TVD", "DR1TZINC", "DR1TMAGN", "DR1TCALC", "DR1TIRON",
    "DR1TFOLATE", "DR1TVB12", "DR1TVB6", "DR1TFIBE", "DR1TPOTA", "DR1TSODI",
    "DR1TATOC", "DR1TKCAL",
]

COVARS = {
    "DEMO": ["RIDAGEYR", "RIAGENDR", "RIDRETH1", "DMEDUCAT", "INDFMPIR"],
    "BMX": ["BMXBMI"],
    "SMQ": ["SMQ040"],
    "ALQ": ["ALQ101"],
}

KEEP = {
    "DPQ": list(PHQ_ITEMS["somatic"] + PHQ_ITEMS["cognitive"]),
    "DEMO": COVARS["DEMO"] + ["WTSA2YR", "SDMVPSU", "SDMVSTRA"],
    "DR1TOT": NUTRIENTS + ["WTDRD1"],
    "BMX": COVARS["BMX"],
    "SMQ": COVARS["SMQ"],
    "ALQ": COVARS["ALQ"],
}


def clean_codes(df, cols):
    """SAS XPT 中 PHQ-9 的 '0=Not at all' 常被读成 ~5.4e-79（SAS 零值浮点表示）。
    必须将 <1e-70 的极小值归零，否则会误删大量零分个体，造成严重选择偏倚。"""
    for c in cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
            df[c] = df[c].mask((df[c] > 0) & (df[c] < 1e-70), 0.0)  # SAS 零值 → 0
            df[c] = df[c].where(df[c].isin([0, 1, 2, 3]))  # 7/8/9 等 → NaN
    return df


def load_cycle(year, sfx):
    frames = {}
    for tab, cols in KEEP.items():
        fp = os.path.join(RAW, f"{tab}_{year}-{year+1}.xpt")
        if not os.path.exists(fp):
            print(f"  MISSING {os.path.basename(fp)}")
            continue
        d = pd.read_sas(fp, format="xport")
        avail = [c for c in cols if c in d.columns]
        d = d[["SEQN"] + avail].copy()
        frames[tab] = d
        if tab == "DPQ":
            frames[tab] = clean_codes(frames[tab], avail)
        if tab == "DR1TOT":
            # SAS 零值同样污染膳食营养素列（如 DR1TMAGN/CALC/SODI 含 5.4e-79），
            # 除以能量密度后会爆炸成 1e79 级病态值 → 统一归零
            for c in avail:
                frames[tab][c] = pd.to_numeric(frames[tab][c], errors="coerce")
                frames[tab][c] = frames[tab][c].mask(
                    (frames[tab][c] > 0) & (frames[tab][c] < 1e-70), 0.0)
    if "DPQ" not in frames:
        return None
    df = frames["DPQ"]
    for tab in ["DEMO", "DR1TOT", "BMX", "SMQ", "ALQ"]:
        if tab in frames:
            df = df.merge(frames[tab], on="SEQN", how="left")
    df["cycle"] = f"{year}-{year+1}"
    df["cycle_year"] = year
    return df


def main():
    parts = []
    for year, sfx in CYCLES:
        d = load_cycle(year, sfx)
        if d is not None:
            print(f"{year}-{year+1}: {len(d)} rows, {len(d.columns)} cols")
            parts.append(d)
    if not parts:
        raise SystemExit("No data loaded. Run 00_download_nhanes.py first.")
    df = pd.concat(parts, ignore_index=True)
    print(f"\nMerged: {len(df)} rows, {len(df.columns)} cols")

    # 计算维度子分：允许最多漏答 1 个条目，按已答条目均值换算到该维度满分（减少选择偏倚）
    som_cols = [c for c in PHQ_ITEMS["somatic"] if c in df.columns]
    cog_cols = [c for c in PHQ_ITEMS["cognitive"] if c in df.columns]

    def subscore(cols, full):
        answered = df[cols].notna().sum(axis=1)
        raw = df[cols].sum(axis=1, min_count=1)
        sc = np.where(answered >= full - 1, raw / answered * full, np.nan)
        return sc

    df["somatic_score"] = subscore(som_cols, len(som_cols))
    df["cognitive_score"] = subscore(cog_cols, len(cog_cols))
    df["phq9_total"] = df["somatic_score"] + df["cognitive_score"]

    # 保留成人 + 有结局 + 有暴露 + 有权重
    before = len(df)
    df = df[(df["RIDAGEYR"] >= 18) & df["somatic_score"].notna() &
            df["cognitive_score"].notna() & (df["DR1TKCAL"] > 100) &
            df["WTDRD1"].notna()].copy()  # 能量>100kcal: 剔除无效24h回顾(含SAS零值行)
    print(f"After filters (adult + complete outcome/exposure/weight): {len(df)} (from {before})")

    # 协变量缺失处理: 中位数/众数填补并标记
    for c in ["BMXBMI", "INDFMPIR", "SMQ040", "ALQ101", "DMEDUCAT"]:
        if c in df.columns:
            df[c + "_miss"] = df[c].isna().astype(int)
            df[c] = df[c].fillna(df[c].median())

    df.to_csv(OUT, index=False)
    print(f"Saved: {OUT}")
    print("\nScore summary:")
    print(df[["somatic_score", "cognitive_score", "phq9_total"]].describe().round(2))


if __name__ == "__main__":
    main()
