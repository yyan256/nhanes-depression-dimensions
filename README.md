# Dietary nutrients and somatic vs. cognitive-affective depression dimensions (NHANES 2007–2018)

Analysis code and derived result tables for the manuscript *"Differential associations of dietary nutrient intake with somatic versus cognitive-affective depression dimensions: a within-person dimension contrast and interpretable machine learning analysis in NHANES 2007–2018"* (submitted to the *Journal of Affective Disorders*).

## Overview

We pooled 30,361 adults from six NHANES cycles (2007–2018) and examined whether 12 energy-adjusted dietary nutrients associate differently with the somatic (PHQ-9 items 3–5) versus cognitive-affective (items 1, 2, 6–9) dimensions of depressive symptoms. Dimension-differential associations were tested with a within-person dimension contrast (`diff_z = cog_z − somatic_z`) in survey-weighted linear regression using **design-based (Taylor-linearised) variance** under the NHANES stratum/PSU design (90 strata, 184 PSUs, df = 94), with Benjamini–Hochberg correction across the 12 nutrients. Findings were triangulated with permutation importance and XGBoost/SHAP, and examined for directional consistency across independent survey periods and robustness to two-day dietary intake (WTDR2D, n = 26,601).

**Key result.** Under design-based inference, two of 12 nutrients were FDR-significant: dietary fibre (single-day q = 0.025; two-day q = 0.012) and vitamin B12 (q = 0.037; a somatic-only positive association that attenuated with two-day intake). Design effects ranged from 1.38 to 2.87 and reduced the number of FDR-significant nutrients from six (model-based SEs) to two. Effect sizes are small and the cross-sectional design is hypothesis-generating.

## Repository structure

```
src/                                  Analysis scripts (numbered by execution order)
  00_download_nhanes.py               Download NHANES XPT files from NCHS
  01_build_dataset.py                 Merge cycles, clean SAS special codes, compute subscores
  02c_dimension_diff.py               Dimension-differential contrast (model-based SEs)
  09_xgboost_shap.py                  XGBoost + SHAP importance
  10_dr2_sensitivity.py               Two-day dietary sensitivity (WTDR2D)
  23_jad_revision_analyses.py         Design-based revision analyses
  24_build_jad_submission.py          Rebuild the submission docx from jad_manuscript_text.py
  25_make_jad_figures.py              Generate submission figures
  26_design_based_variance.py         PRIMARY: Taylor-linearised design variance (main contrast)
  27_design_based_secondary.py        Design-based two-day and cross-period analyses
  29_make_graphical_abstract.py       Graphical abstract
  jad_manuscript_text.py              Single source of truth for manuscript text/tables/captions
results/tables/                       All derived CSV result tables
results/figures/                      Figures (SVG)
```

`results/tables/jad_rev_design_variance.csv` and `jad_rev_design_variance_secondary.csv` are the primary design-based result tables underlying the manuscript's main and secondary findings.

## Reproducing the primary design-based results

Requires Python 3.11 with `numpy`, `pandas`, `scipy` (see `requirements.txt`).

1. Download the raw NHANES XPT files (2007–2018):
   ```
   python src/00_download_nhanes.py
   ```
2. Build the analysis dataset (`data/analysis_dataset.csv`, N = 30,361):
   ```
   python src/01_build_dataset.py
   ```
3. Model-based dimension-differential contrast (for comparison):
   ```
   python src/02c_dimension_diff.py
   ```
4. **Primary design-based analysis** (Taylor linearisation; writes `results/tables/jad_rev_design_variance.csv`):
   ```
   python src/26_design_based_variance.py
   ```
5. **Design-based two-day and cross-period analyses** (writes `jad_rev_design_variance_secondary.csv`):
   ```
   python src/27_design_based_secondary.py
   ```

Scripts resolve paths relative to their own location, so run them from any working directory once the `data/raw/` files are in place. Two-day analyses additionally require the `DR2TOT_*.xpt` files downloaded in step 1.

## Data source

Analyses use publicly available, de-identified data from the National Health and Nutrition Examination Survey (NHANES), National Center for Health Statistics, CDC (<https://www.cdc.gov/nchs/nhanes/>). Raw NHANES XPT files are **not** committed to this repository (they are downloaded by `00_download_nhanes.py`); all derived result tables are included.

## Citation / license

See the manuscript for citation details. Code is released under the MIT License (see `LICENSE`).
