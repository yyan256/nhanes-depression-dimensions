#!/usr/bin/env python3
"""跨周期外部验证：2007-2012 发现集 / 2013-2018 验证集。

检验核心结论（VC、POTA、FIBE 的维度差异）能否在独立周期复现。
这是 Q1 期刊最看重的泛化能力证据。
"""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAB = os.path.join(ROOT, "results", "tables")
DF = pd.read_csv(os.path.join(ROOT, "data", "analysis_dataset.csv"))

TARGETS = {"DR1TVC": "维生素C", "DR1TPOTA": "钾", "DR1TFIBE": "膳食纤维"}

for col in TARGETS:
    v = DF[col]/(DF.DR1TKCAL/1000)
    DF[col+"_d"] = v.replace([np.inf,-np.inf],np.nan)

# 标准化结局（用全样本统一标准化，保证发现/验证集同一尺度）
DF["som_z"] = (DF.somatic_score-DF.somatic_score.mean())/DF.somatic_score.std()
DF["cog_z"] = (DF.cognitive_score-DF.cognitive_score.mean())/DF.cognitive_score.std()
DF["diff_z"] = DF.cog_z-DF.som_z

def norm_cdf(z):
    z=np.asarray(z,float)
    t=1/(1+0.2316419*np.abs(z))
    poly=(((((1.330274429*t-1.821255978)*t+1.781477937)*t-0.356563782)*t+0.319381530)*t)
    cdf=1-np.exp(-0.5*z**2)/np.sqrt(2*np.pi)*poly
    return np.where(z>=0,cdf,1-cdf)

def design(df, col):
    cv=["RIDAGEYR","RIAGENDR","INDFMPIR","BMXBMI","SMQ040","ALQ101"]
    X=df[cv].astype(float).copy()
    for k in [2,3,4,5]: X[f"race{k}"]=(df.RIDRETH1==k).astype(float)
    for y in [2009,2011,2013,2015,2017]: X[f"yr{y}"]=(df.cycle_year==y).astype(float)
    X=X.replace([np.inf,-np.inf],np.nan).fillna(X.median())
    return np.column_stack([np.ones(len(X)), df[col+"_d"].values, X.values])

def fit(X,y,w):
    sw=np.sqrt(w); b,*_=np.linalg.lstsq(X*sw[:,None],y*sw,rcond=None)
    r=y-X@b; s2=np.sum(w*r**2)/(len(y)-X.shape[1])
    cov=s2*np.linalg.pinv((X*w[:,None]).T@X)
    se=np.sqrt(np.maximum(np.diag(cov),1e-300))
    p=2*(1-norm_cdf(np.abs(b/se)))
    return b[1],se[1],p[1]

disc = DF[DF.cycle_year<=2011].copy()   # 2007-2012
val  = DF[DF.cycle_year>=2013].copy()   # 2013-2018
print(f"发现集 N={len(disc)} (2007-2012) | 验证集 N={len(val)} (2013-2018)")

out=[]
for col,label in TARGETS.items():
    res={}
    for setname,df in [("disc",disc),("val",val)]:
        X=design(df,col); w=df.WTDRD1.values.astype(float); w/=w.mean()
        keep=np.isfinite(X).all(1)
        bd,sd,pd_=fit(X[keep],df.loc[keep,"diff_z"].values,w[keep])
        bs,_,ps=fit(X[keep],df.loc[keep,"som_z"].values,w[keep])
        bc,_,pc=fit(X[keep],df.loc[keep,"cog_z"].values,w[keep])
        res[setname]=(bs,ps,bc,pc,bd,pd_)
    print(f"\n{label}:")
    for setname in ["disc","val"]:
        bs,ps,bc,pc,bd,pd_=res[setname]
        print(f"  {setname}: β_som={bs:+.5f}(p={ps:.3f}) β_cog={bc:+.5f}(p={pc:.3f}) "
              f"β_diff={bd:+.5f}(p={pd_:.3f})")
    same_sign = np.sign(res["disc"][4])==np.sign(res["val"][4])
    both_sig = res["disc"][5]<0.05 and res["val"][5]<0.05
    print(f"  → 方向一致: {same_sign} | 两集均显著: {both_sig}")
    out.append((label,res["disc"][4],res["disc"][5],res["val"][4],res["val"][5],same_sign,both_sig))

r=pd.DataFrame(out,columns=["nutrient","beta_diff_disc","p_disc","beta_diff_val","p_val","same_sign","both_sig"])
r.to_csv(os.path.join(TAB,"external_validation.csv"),index=False)
print("\nSaved external_validation.csv")
