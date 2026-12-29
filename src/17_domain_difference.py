#!/usr/bin/env python3
"""17_domain_difference.py — 域间差异（som-cog）设计法 SE、加权绝对均值、尺度折算常数。"""
import os
import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = open(os.path.join(ROOT, "src", "16_survey_design_triangulation.py"), encoding="utf-8").read()
NS = {"__file__": os.path.join(ROOT, "src", "16_survey_design_triangulation.py")}
exec(SRC.split("rows = []")[0], NS)
DF, design, wls_fit = NS["DF"], NS["design"], NS["wls_fit"]

D = DF.copy()
D["dom"] = D["som_z"] - D["cog_z"]
X = design(D)
Xc = np.column_stack([X, D["cancer"].values])
fit = wls_fit(Xc, D["dom"].values, D["w"].values, D["stratum"].values, D["psu"].values)
b, sm, sd = fit["beta"][-1], fit["se_model"][-1], fit["se_design"][-1]
print("cancer -> (som - cog): b=%.4f | model 95%%CI %.4f to %.4f p=%.3g | design 95%%CI %.4f to %.4f p=%.3g"
      % (b, b - 1.96 * sm, b + 1.96 * sm, 2 * (1 - norm.cdf(abs(b / sm))),
         b - 1.96 * sd, b + 1.96 * sd, 2 * (1 - norm.cdf(abs(b / sd)))))

for g in [1, 0]:
    s = D[D.cancer == g]
    print(g, "som", round(np.average(s.somatic_score, weights=s.w), 3),
          "cog", round(np.average(s.cognitive_score, weights=s.w), 3),
          "phq9", round(np.average(s.phq9_total, weights=s.w), 3),
          "n", len(s))
print("sd logCRP survivors %.4f | all %.4f | ratio to 0.9212 = %.4f"
      % (D[D.cancer == 1].logCRP.std(), D.logCRP.std(), D[D.cancer == 1].logCRP.std() / 0.9212))
