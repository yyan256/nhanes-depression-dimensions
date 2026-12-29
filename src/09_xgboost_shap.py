#!/usr/bin/env python3
"""XGBoost + SHAP 可解释性分析（真正的树模型，非线性/交互）。

目的：用独立于岭回归的方法，验证"营养素对躯体 vs 认知维度的差异化效应"。
若 SHAP 给出的维度偏向排序与此前排列重要性 / WLS 回归一致，则证据链成立。

设计：
- 特征：12 营养素能量密度(每1000kcal) + 6 协变量，标准化
- 结局：somatic_z / cognitive_z（标准化，量纲可比）
- 模型：XGBRegressor(hist, 300 棵, depth4)，训练/验证 7:3 随机划分
- 解释：TreeExplainer 算 SHAP；mean(|SHAP|)=重要性；SHAP~特征相关=方向
- 抽样 6000 人算 SHAP 以控制耗时，全量训练
"""
import os
import numpy as np
import pandas as pd
import xgboost as xgb
import shap
from sklearn.model_selection import train_test_split

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DF = pd.read_csv(os.path.join(ROOT, "data", "analysis_dataset.csv"))

NUTS = ["DR1TVC", "DR1TVD", "DR1TZINC", "DR1TMAGN", "DR1TCALC",
        "DR1TIRON", "DR1TVB12", "DR1TVB6", "DR1TFIBE", "DR1TPOTA",
        "DR1TSODI", "DR1TATOC"]
NUT_NAMES = [n.replace("DR1T", "") for n in NUTS]

# 特征构造（与 03_permutation_importance.py 完全一致，便于对照）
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
y_som = ((DF.somatic_score - DF.somatic_score.mean()) / DF.somatic_score.std()).values
y_cog = ((DF.cognitive_score - DF.cognitive_score.mean()) / DF.cognitive_score.std()).values

rng = np.random.default_rng(42)
idx_tr, idx_te = train_test_split(np.arange(len(X)), test_size=0.3, random_state=42)
# SHAP 抽样（从测试集抽，代表泛化）
idx_shap = rng.choice(idx_te, size=min(6000, len(idx_te)), replace=False)


def train_and_explain(y, label):
    m = xgb.XGBRegressor(n_estimators=400, max_depth=5, learning_rate=0.04,
                         subsample=0.85, colsample_bytree=0.9, min_child_weight=3,
                         reg_lambda=1.0, tree_method="hist", random_state=42,
                         n_jobs=-1, verbosity=0)
    m.fit(X[idx_tr], y[idx_tr])
    pred = m.predict(X[idx_te])
    r2 = 1 - np.sum((y[idx_te] - pred) ** 2) / np.sum((y[idx_te] - y[idx_te].mean()) ** 2)
    expl = shap.TreeExplainer(m)
    sv = expl.shap_values(X[idx_shap])
    sv = np.asarray(sv)
    imp = np.abs(sv).mean(axis=0)                    # 重要性
    # 方向：SHAP 值与该特征取值的相关（正=高摄入推高结局）
    direc = np.array([np.corrcoef(X[idx_shap, j], sv[:, j])[0, 1]
                      for j in range(X.shape[1])])
    print(f"\n=== {label} XGBoost test R2={r2:.4f} (N_train={len(idx_tr)}, N_test={len(idx_te)}) ===")
    order = np.argsort(-imp)
    for j in order[:8]:
        print(f"  {names[j]:10s} |SHAP|={imp[j]:.4f}  direction={direc[j]:+.3f}")
    return imp, direc, r2, sv


print("XGBoost + SHAP 可解释性分析")
print(f"N={len(X)}, 特征={len(names)}（营养素{len(NUTS)} + 协变量{len(names)-len(NUTS)}）, SHAP抽样={len(idx_shap)}")

imp_s, dir_s, r2_s, sv_s = train_and_explain(y_som, "somatic")
imp_c, dir_c, r2_c, sv_c = train_and_explain(y_cog, "cognitive")

# 维度偏向（仅营养素）
rows = []
for k, nm in enumerate(NUT_NAMES):
    j = names.index(nm)
    imp_som, imp_cog = imp_s[j], imp_c[j]
    rows.append({
        "nutrient": nm,
        "shap_importance_somatic": round(float(imp_som), 5),
        "shap_importance_cognitive": round(float(imp_cog), 5),
        "delta_som_minus_cog": round(float(imp_som - imp_cog), 5),
        "direction_somatic": round(float(dir_s[j]), 3),
        "direction_cognitive": round(float(dir_c[j]), 3),
    })
res = pd.DataFrame(rows).sort_values("delta_som_minus_cog", ascending=False)
op = os.path.join(ROOT, "results", "tables", "shap_importance.csv")
res.to_csv(op, index=False, encoding="utf-8-sig")
print("\n=== 维度偏向 (SHAP 重要性: 躯体 - 认知) ===")
print(res[["nutrient", "delta_som_minus_cog", "direction_somatic", "direction_cognitive"]].to_string(index=False))
print(f"\nSaved: {op}")

# ---- 图：SHAP 重要性 躯体 vs 认知 对比条形图（复用 04 的配色）----
fi = os.path.join(ROOT, "results", "figures", "fig_shap_importance.svg")
w, rowh, top, left, right = 780, 26, 74, 250, 700
h = top + len(res) * rowh + 46
mx = max(res.shap_importance_somatic.max(), res.shap_importance_cognitive.max()) * 1.15
parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" font-family="system-ui,sans-serif">']
parts.append(f'<rect width="{w}" height="{h}" fill="#ffffff"/>')
parts.append(f'<text x="22" y="32" font-size="16" font-weight="600" fill="#0d5c63">XGBoost + SHAP: nutrient importance by depression dimension</text>')
parts.append(f'<text x="22" y="52" font-size="12" fill="#666">mean(|SHAP|), standardized features; teal=somatic, red=cognitive-affective</text>')
for i, r in enumerate(res.itertuples()):
    y = top + i * rowh
    parts.append(f'<text x="{left-10}" y="{y+13}" font-size="12" text-anchor="end" fill="#222">{r.nutrient}</text>')
    for val, color, off in [(r.shap_importance_somatic, "#14919b", 0),
                            (r.shap_importance_cognitive, "#c0392b", 11)]:
        bw = val / mx * (right - left)
        parts.append(f'<rect x="{left}" y="{y+off}" width="{bw:.1f}" height="9" fill="{color}" rx="2"/>')
parts.append(f'<text x="22" y="{h-14}" font-size="11" fill="#888">Sorted by (somatic - cognitive) SHAP importance; N={len(DF):,}, SHAP n={len(idx_shap)}</text>')
parts.append('</svg>')
with open(fi, "w", encoding="utf-8") as f:
    f.write("\n".join(parts))
print(f"Saved: {fi}")
