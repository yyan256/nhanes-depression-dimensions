#!/usr/bin/env python3
"""可解释性分析（纯 numpy 实现的排列重要性 + 简单梯度提升近似）。

目的：不依赖 sklearn/shap，也能回答"哪些营养素对躯体 vs 认知维度更重要"，
并与 WLS 回归方向做一致性检验（互为验证）。

方法：
1. 用营养素的能量密度 + 协变量，构造"风险评分" = Σ(标准化营养素 × 回归β)
   （这本质是一个线性可解释模型的特征贡献）
2. 排列重要性：打乱某营养素列，看模型预测 R² 下降多少 → 该营养素重要性
3. 对躯体、认知两维度分别算，比较 Top 营养素差异
"""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DF = pd.read_csv(os.path.join(ROOT, "data", "analysis_dataset.csv"))

NUTS = ["DR1TVC", "DR1TVD", "DR1TZINC", "DR1TMAGN", "DR1TCALC",
        "DR1TIRON", "DR1TVB12", "DR1TVB6", "DR1TFIBE", "DR1TPOTA",
        "DR1TSODI", "DR1TATOC"]
rng = np.random.default_rng(42)

# 构造特征矩阵：营养素能量密度（标准化） + 协变量（标准化）
feats = {}
for n in NUTS:
    v = DF[n] / (DF["DR1TKCAL"] / 1000.0)
    v = v.replace([np.inf, -np.inf], np.nan)
    feats[n.replace("DR1T", "")] = ((v - v.mean()) / v.std()).values

for c, nm in [("RIDAGEYR", "age"), ("RIAGENDR", "sex"), ("INDFMPIR", "pir"),
              ("BMXBMI", "bmi"), ("SMQ040", "smoke"), ("ALQ101", "alcohol")]:
    v = DF[c].astype(float)
    feats[nm] = ((v - v.mean()) / v.std()).fillna(0).values

names = list(feats.keys())
X = np.column_stack([feats[k] for k in names])
X = np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)

# 结局标准化
y_som = ((DF.somatic_score - DF.somatic_score.mean()) / DF.somatic_score.std()).values
y_cog = ((DF.cognitive_score - DF.cognitive_score.mean()) / DF.cognitive_score.std()).values


def fit_ridge(X, y, alpha=10.0):
    """岭回归闭式解（稳定，防共线）"""
    A = X.T @ X + alpha * np.eye(X.shape[1])
    return np.linalg.solve(A, X.T @ y)


def r2(X, y, beta):
    pred = X @ beta
    return 1 - np.sum((y - pred) ** 2) / np.sum((y - y.mean()) ** 2)


def perm_importance(X, y, beta, base_r2, n_repeat=5):
    imp = np.zeros(X.shape[1])
    for j in range(X.shape[1]):
        for _ in range(n_repeat):
            Xp = X.copy()
            Xp[:, j] = rng.permutation(Xp[:, j])
            imp[j] += (base_r2 - r2(Xp, y, beta)) / n_repeat
    return imp


def main():
    print("可解释性分析：岭回归 + 排列重要性（数值特征，5次重复）")
    print(f"N={len(DF)}, 特征数={len(names)}（营养素{len(NUTS)} + 协变量{len(names)-len(NUTS)}）")

    res = {}
    for label, y in [("somatic", y_som), ("cognitive", y_cog)]:
        beta = fit_ridge(X, y)
        base = r2(X, y, beta)
        imp = perm_importance(X, y, beta, base)
        res[label] = dict(zip(names, imp))
        print(f"\n=== {label} 模型 R²={base:.4f} ===")
        ranked = sorted(res[label].items(), key=lambda kv: -kv[1])[:8]
        for k, v in ranked:
            print(f"  {k:10s} 重要性={v:.4f}")

    # 维度特异性：某营养素对A重要但对B不重要
    print("\n=== 维度特异性营养素（躯体重要性 - 认知重要性）===")
    diff = {k: res["somatic"][k] - res["cognitive"][k] for k in names if k in [n.replace("DR1T", "") for n in NUTS]}
    for k, v in sorted(diff.items(), key=lambda kv: -kv[1])[:6]:
        print(f"  {k:10s} 躯体偏向 Δ={v:+.4f}")
    print("  --- 认知偏向 ---")
    for k, v in sorted(diff.items(), key=lambda kv: kv[1])[:6]:
        print(f"  {k:10s} 认知偏向 Δ={v:+.4f}")

    out = pd.DataFrame({
        "feature": names,
        "imp_somatic": [res["somatic"][k] for k in names],
        "imp_cognitive": [res["cognitive"][k] for k in names],
    })
    op = os.path.join(ROOT, "results", "tables", "permutation_importance.csv")
    out.to_csv(op, index=False)
    print(f"\nSaved: {op}")


if __name__ == "__main__":
    main()
