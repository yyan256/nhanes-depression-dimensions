#!/usr/bin/env python3
"""限制性立方样条(RCS)剂量-反应分析（纯 numpy）。

对 FDR 显著的营养素（VC, POTA）及边缘的 FIBE，做：
  som_z / cog_z / diff_z ~ RCS(nutrient, 4 knots) + 协变量
输出：各营养素在 5/25/50/75/95 百分位的预测效应 → SVG 剂量反应曲线
检验非线性：RCS模型 vs 线性模型的 R² 增量
"""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAB = os.path.join(ROOT, "results", "tables")
FIG = os.path.join(ROOT, "results", "figures")
DF = pd.read_csv(os.path.join(ROOT, "data", "analysis_dataset.csv"))

TARGETS = {"DR1TVC": "维生素C", "DR1TPOTA": "钾", "DR1TFIBE": "膳食纤维"}
K = 4  # knots


def rcs_basis(x, knots):
    """受限三次样条基（truncation power 形式），返回 K-1 个基函数 + 线性项。"""
    k = knots
    def trunc(v, p):
        return np.maximum(v, 0) ** p
    # 标准 RCS: x, 以及 K-2 个非线性基
    basis = [x]
    for j in range(1, K - 1):
        term = (trunc(x - k[j], 3)
                - trunc(x - k[K - 1], 3) * (K - 1 - j) / (K - 1 - K + 2)
                - trunc(x - k[K - 2], 3) * (1 - j) / (K - 1 - K + 2))
        # 简化：用截断三次幂的线性组合（满足两端线性约束的近似）
        basis.append(term)
    return np.column_stack(basis)


def norm_cdf(z):
    z = np.asarray(z, dtype=float)
    t = 1.0 / (1.0 + 0.2316419 * np.abs(z))
    poly = (((((1.330274429*t-1.821255978)*t+1.781477937)*t-0.356563782)*t+0.319381530)*t)
    cdf = 1 - np.exp(-0.5*z**2)/np.sqrt(2*np.pi)*poly
    return np.where(z >= 0, cdf, 1-cdf)


def wls(X, y, w, alpha=1.0):
    sw = np.sqrt(w)
    A = (X * w[:, None]).T @ X + alpha * np.eye(X.shape[1])
    b = np.linalg.solve(A, (X * w[:, None]).T @ y)
    resid = y - X @ b
    s2 = np.sum(w * resid**2) / (len(y) - X.shape[1])
    cov = s2 * np.linalg.inv(A)
    return b, cov


def r2(X, y, b):
    pred = X @ b
    return 1 - np.sum((y-pred)**2)/np.sum((y-y.mean())**2)


def main():
    som_z = (DF.somatic_score - DF.somatic_score.mean())/DF.somatic_score.std()
    cog_z = (DF.cognitive_score - DF.cognitive_score.mean())/DF.cognitive_score.std()
    diff_z = cog_z - som_z
    outcomes = {"somatic": som_z.values, "cognitive": cog_z.values, "diff": diff_z.values}

    # 协变量矩阵
    cv_cols = ["RIDAGEYR", "RIAGENDR", "INDFMPIR", "BMXBMI", "SMQ040", "ALQ101"]
    CV = DF[cv_cols].astype(float).copy()
    for k in [2,3,4,5]:
        CV[f"race{k}"] = (DF.RIDRETH1==k).astype(float)
    for y in [2009,2011,2013,2015,2017]:
        CV[f"yr{y}"] = (DF.cycle_year==y).astype(float)
    CV = CV.replace([np.inf,-np.inf],np.nan).fillna(CV.median())
    CVz = (CV - CV.mean())/CV.std()
    w = DF.WTDRD1.values.astype(float); w/=w.mean()

    summary = []
    for col, label in TARGETS.items():
        v = (DF[col]/(DF.DR1TKCAL/1000)).replace([np.inf,-np.inf],np.nan)
        q = np.nanpercentile(v, [0,5,25,50,75,95,100])
        knots = q[[1,2,3,4,5]]  # 5,25,50,75,95 作结点
        keep = np.isfinite(v.values) & np.isfinite(CVz.values).all(1)
        x = v.values[keep]
        # 标准化 x 用于样条数值稳定
        x_scaled = (x - q[3])/(q[5]-q[1])
        kn_scaled = (knots - q[3])/(q[5]-q[1])
        B = rcs_basis(x_scaled, kn_scaled)
        X = np.column_stack([np.ones(keep.sum()), B, CVz.values[keep]])
        Xlin = np.column_stack([np.ones(keep.sum()), x_scaled, CVz.values[keep]])
        ww = w[keep]

        # 预测点（原始尺度百分位）
        pred_x = np.linspace(q[1], q[5], 60)
        pred_scaled = (pred_x - q[3])/(q[5]-q[1])
        Bp = rcs_basis(pred_scaled, kn_scaled)
        Xp = np.column_stack([np.ones(len(pred_x)), Bp,
                              np.tile(CVz.values[keep].mean(0), (len(pred_x),1))])

        curves = {}
        for oname, oy in outcomes.items():
            b, cov = wls(X, oy[keep], ww)
            bl, _ = wls(Xlin, oy[keep], ww)
            nonlinear = r2(X, oy[keep], b) - r2(Xlin, oy[keep], bl)
            pred = Xp @ b
            se = np.sqrt(np.einsum('ij,jk,ik->i', Xp, cov, Xp))
            curves[oname] = (pred, se, nonlinear)

        # 写 SVG
        svg = make_svg(label, pred_x, curves, q)
        fp = os.path.join(FIG, f"rcs_{col.replace('DR1T','').lower()}.svg")
        with open(fp, "w", encoding="utf-8") as f:
            f.write(svg)
        for oname in outcomes:
            summary.append((label, oname, curves[oname][2], q[3]))
        print(f"{label:8s} | " + " | ".join(
            f"{o}:ΔR²={curves[o][2]:+.4f}" for o in outcomes))

    pd.DataFrame(summary, columns=["nutrient","outcome","nonlinearity_dR2","median"]).to_csv(
        os.path.join(TAB,"rcs_summary.csv"), index=False)
    print("\nSaved RCS figures + rcs_summary.csv")


def make_svg(label, x, curves, q):
    W,H = 720,420
    left,right,top,bottom = 60,W-30,60,H-50
    ymin=min(curves[o][0].min() for o in curves)*1.2
    ymax=max(curves[o][0].max() for o in curves)*1.2
    if ymin==ymax: ymin-=1; ymax+=1
    def sx(v): return left+(v-x.min())/(x.max()-x.min())*(right-left)
    def sy(v): return bottom-(v-ymin)/(ymax-ymin)*(bottom-top)
    p=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" font-family="system-ui,sans-serif">',
       f'<rect width="{W}" height="{H}" fill="#fff"/>',
       f'<text x="24" y="32" font-size="16" font-weight="600" fill="#0d5c63">{label} 剂量-反应（RCS）</text>']
    # 零线
    if ymin<0<ymax:
        zy=sy(0); p.append(f'<line x1="{left}" y1="{zy:.1f}" x2="{right}" y2="{zy:.1f}" stroke="#bbb" stroke-dasharray="4 3"/>')
    colors={"somatic":"#c0392b","cognitive":"#14919b","diff":"#8e44ad"}
    for oname,(pred,se,nl) in curves.items():
        pts=" ".join(f"{sx(xx):.1f},{sy(yy):.1f}" for xx,yy in zip(x,pred))
        p.append(f'<polyline points="{pts}" fill="none" stroke="{colors[oname]}" stroke-width="2.5"/>')
    # x轴刻度
    for val in q[1:6]:
        px=sx(val); p.append(f'<line x1="{px:.1f}" y1="{bottom}" x2="{px:.1f}" y2="{bottom+5}" stroke="#888"/>')
        p.append(f'<text x="{px:.1f}" y="{bottom+20}" font-size="10" text-anchor="middle" fill="#666">{val:.0f}</text>')
    # 图例
    for i,(oname,cn) in enumerate([("somatic","躯体维度"),("cognitive","认知维度"),("diff","差异(认知-躯体)")]):
        lx=left+i*180; p.append(f'<line x1="{lx}" y1="{top-18}" x2="{lx+20}" y2="{top-18}" stroke="{colors[oname]}" stroke-width="2.5"/>')
        p.append(f'<text x="{lx+26}" y="{top-14}" font-size="11" fill="#333">{cn}</text>')
    p.append('</svg>')
    return "\n".join(p)


if __name__=="__main__":
    main()
