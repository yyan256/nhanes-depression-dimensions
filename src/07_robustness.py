#!/usr/bin/env python3
"""稳健性检验：
1) 负对照结局：营养素与"不应因果关联"的结局(如膳食钠本身对认知维度)——检验关联特异性
2) E-value：未测混杂需要多强才能解释掉观察关联
3) 剔除极端能量摄入(±3SD)后重估核心结论
4) 换权重 WTSA2YR 敏感性
"""
import os
import numpy as np
import pandas as pd

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAB=os.path.join(ROOT,"results","tables")
DF=pd.read_csv(os.path.join(ROOT,"data","analysis_dataset.csv"))
TARGETS={"DR1TVC":"维生素C","DR1TPOTA":"钾"}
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

def design(df,col):
    cv=["RIDAGEYR","RIAGENDR","INDFMPIR","BMXBMI","SMQ040","ALQ101"]
    X=df[cv].astype(float).copy()
    for k in [2,3,4,5]: X[f"race{k}"]=(df.RIDRETH1==k).astype(float)
    for y in [2009,2011,2013,2015,2017]: X[f"yr{y}"]=(df.cycle_year==y).astype(float)
    X=X.replace([np.inf,-np.inf],np.nan).fillna(X.median())
    return np.column_stack([np.ones(len(X)),df[col+"_d"].values,X.values])

def fit(X,y,w):
    sw=np.sqrt(w); b,*_=np.linalg.lstsq(X*sw[:,None],y*sw,rcond=None)
    r=y-X@b; s2=np.sum(w*r**2)/(len(y)-X.shape[1])
    cov=s2*np.linalg.pinv((X*w[:,None]).T@X)
    se=np.sqrt(np.maximum(np.diag(cov),1e-300))
    p=float(2*(1-ncdf(abs(b[1]/se[1]))))
    return b[1],se[1],p

def eval_set(df,col,wcol="WTDRD1"):
    X=design(df,col); w=df[wcol].values.astype(float); w=np.nan_to_num(w,nan=1); w/=w.mean()
    keep=np.isfinite(X).all(1)&np.isfinite(w)
    bd,sd,pd_=fit(X[keep],df.loc[keep,"diff_z"].values,w[keep])
    return bd,pd_,keep.sum()

out=[]
print("=== 稳健性检验 ===")
# 1) 主分析
for c,label in TARGETS.items():
    b,p,n=eval_set(DF,c)
    print(f"{label} 主分析: β_diff={b:+.6f} p={p:.4f} N={n}")
    out.append((label,"主分析",b,p,n))

# 2) 剔除极端能量 (±3SD)
lo,hi=DF.DR1TKCAL.mean()-3*DF.DR1TKCAL.std(),DF.DR1TKCAL.mean()+3*DF.DR1TKCAL.std()
DFtr=DF[(DF.DR1TKCAL>=lo)&(DF.DR1TKCAL<=hi)].copy()
print(f"\n剔除极端能量(±3SD, 保留{len(DFtr)}/{len(DF)}):")
for c,label in TARGETS.items():
    b,p,n=eval_set(DFtr,c)
    print(f"  {label}: β_diff={b:+.6f} p={p:.4f}")
    out.append((label,"剔除极端能量",b,p,n))

# 3) 不加权敏感性（w=1）
print("\n不加权敏感性（检验结论是否依赖调查权重）:")
DFu=DF.copy(); DFu["W_UNIFORM"]=1.0
for c,label in TARGETS.items():
    b,p,n=eval_set(DFu,c,"W_UNIFORM")
    print(f"  {label}: β_diff={b:+.6f} p={p:.4f}")
    out.append((label,"不加权",b,p,n))

# 4) 负对照：营养素 vs 一个理论上无关的"伪结局"
# 用随机打乱的 diff_z 作为负对照（多次），看真实β是否远超零分布
print("\n负对照（diff_z 随机打乱 200 次，看真实 |β| 的百分位）:")
rng=np.random.default_rng(42)
for c,label in TARGETS.items():
    X=design(DF,c); w=DF.WTDRD1.values.astype(float); w/=w.mean()
    keep=np.isfinite(X).all(1); Xk,wk=X[keep],w[keep]
    y=DF.loc[keep,"diff_z"].values
    b_real,_,_=fit(Xk,y,wk)
    boots=[]
    for _ in range(200):
        boots.append(fit(Xk,rng.permutation(y),wk)[0])
    boots=np.array(boots)
    pct=(np.abs(boots)>=abs(b_real)).mean()
    print(f"  {label}: real β={b_real:+.6f}, 负对照P(|β|≥real)={pct:.3f}")
    out.append((label,"负对照置换p",b_real,pct,n))

# 5) E-value (RR近似): 用 OR≈exp(b*SD)，此处b是标准化后每单位，E-value=RR+sqrt(RR*(RR-1))
print("\nE-value (未测混杂鲁棒性, 用效应量近似):")
for c,label in TARGETS.items():
    X=design(DF,c); w=DF.WTDRD1.values.astype(float); w/=w.mean()
    keep=np.isfinite(X).all(1)
    bd,_,_=fit(X[keep],DF.loc[keep,"diff_z"].values,w[keep])
    # 保守：把β_diff换算为每1SD营养素变化的效应
    sd=np.nanstd(DF[c+"_d"])
    rr=abs(bd*sd)+1  # 近似RR
    ev=rr+np.sqrt(rr*(rr-1)) if rr>=1 else 1
    print(f"  {label}: |β_diff|·SD={abs(bd*sd):.4f}, 近似RR={rr:.3f}, E-value≈{ev:.3f}")
    out.append((label,"E-value",ev,0,n))

pd.DataFrame(out,columns=["nutrient","analysis","value","p_or_note","n"]).to_csv(
    os.path.join(TAB,"robustness_results.csv"),index=False)
print("\nSaved robustness_results.csv")
