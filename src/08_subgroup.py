#!/usr/bin/env python3
"""亚组分析：性别 / 年龄 / BMI 分层，检验钾与VC的维度差异效应修饰。"""
import os
import numpy as np
import pandas as pd

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAB=os.path.join(ROOT,"results","tables")
DF=pd.read_csv(os.path.join(ROOT,"data","analysis_dataset.csv"))
TARGETS={"DR1TPOTA":"钾","DR1TVC":"维生素C"}
for c in TARGETS:
    DF[c+"_d"]=(DF[c]/(DF.DR1TKCAL/1000)).replace([np.inf,-np.inf],np.nan)
DF["som_z"]=(DF.somatic_score-DF.somatic_score.mean())/DF.somatic_score.std()
DF["cog_z"]=(DF.cognitive_score-DF.cognitive_score.mean())/DF.cognitive_score.std()
DF["diff_z"]=DF.cog_z-DF.som_z

def ncdf(z):
    z=np.asarray(z,float); t=1/(1+0.2316419*np.abs(z))
    po=(((((1.330274429*t-1.821255978)*t+1.781477937)*t-0.356563782)*t+0.319381530)*t)
    c=1-np.exp(-0.5*z**2)/np.sqrt(2*np.pi)*po
    return np.where(z>=0,c,1-c)

def fit(X,y,w):
    sw=np.sqrt(w); b,*_=np.linalg.lstsq(X*sw[:,None],y*sw,rcond=None)
    r=y-X@b; s2=np.sum(w*r**2)/(len(y)-X.shape[1])
    cov=s2*np.linalg.pinv((X*w[:,None]).T@X)
    se=np.sqrt(np.maximum(np.diag(cov),1e-300))
    return b[1],float(2*(1-ncdf(abs(b[1]/se[1]))))

def design(df,col):
    cv=["RIDAGEYR","RIAGENDR","INDFMPIR","BMXBMI","SMQ040","ALQ101"]
    X=df[cv].astype(float).copy()
    for y in [2009,2011,2013,2015,2017]: X[f"yr{y}"]=(df.cycle_year==y).astype(float)
    X=X.replace([np.inf,-np.inf],np.nan).fillna(X.median())
    return np.column_stack([np.ones(len(X)),df[col+"_d"].values,X.values])

def run(col, sub, label):
    X=design(sub,col); w=sub.WTDRD1.values.astype(float); w/=w.mean()
    keep=np.isfinite(X).all(1)
    if keep.sum()<100: return None
    b,p=fit(X[keep],sub.loc[keep,"diff_z"].values,w[keep])
    return b,p,int(keep.sum())

SUBGROUPS={
 "性别: 男": DF.RIAGENDR==1, "性别: 女": DF.RIAGENDR==2,
 "年龄: 18-44": (DF.RIDAGEYR>=18)&(DF.RIDAGEYR<45),
 "年龄: 45-64": (DF.RIDAGEYR>=45)&(DF.RIDAGEYR<65),
 "年龄: ≥65": DF.RIDAGEYR>=65,
 "BMI: <25": DF.BMXBMI<25, "BMI: 25-30": (DF.BMXBMI>=25)&(DF.BMXBMI<30),
 "BMI: ≥30": DF.BMXBMI>=30,
}
out=[]
print("亚组分析：diff_z (认知−躯体) 的 β 与 p")
for c,label in TARGETS.items():
    print(f"\n=== {label} ===")
    for sg,mask in SUBGROUPS.items():
        res=run(c,DF[mask],sg)
        if res:
            b,p,n=res
            sig="***" if p<0.01 else "**" if p<0.05 else "*" if p<0.1 else ""
            print(f"  {sg:14s} n={n:6d} β_diff={b:+.6f} p={p:.4f} {sig}")
            out.append((label,sg,b,p,n))
pd.DataFrame(out,columns=["nutrient","subgroup","beta_diff","p","n"]).to_csv(
    os.path.join(TAB,"subgroup_results.csv"),index=False)
print("\nSaved subgroup_results.csv")
