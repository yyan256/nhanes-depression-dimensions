# -*- coding: utf-8 -*-
"""Journal of Affective Disorders 投稿版正文/声明/参考文献文本（作者-年份 Harvard 制）。
所有数字均来自 results/tables 下的实际输出，未编造。
"""

TITLE = ("Differential associations of dietary nutrient intake with somatic versus "
         "cognitive-affective depression dimensions: a within-person dimension contrast and "
         "interpretable "
         "machine learning analysis in NHANES 2007\u20132018")

RUNNING_TITLE = "Nutrient intake and depression dimensions in NHANES"

KEYWORDS = ["depression", "somatic symptoms", "cognitive-affective symptoms",
            "magnesium", "dietary fibre", "PHQ-9", "NHANES"]

ABSTRACT = [
    ("Background",
     "Depression is heterogeneous, and its somatic (sleep, fatigue, appetite) and "
     "cognitive-affective (mood, anhedonia, worthlessness, concentration, psychomotor, "
     "suicidality) dimensions may have distinct correlates. Nutritional epidemiology has almost "
     "exclusively modelled the Patient Health Questionnaire-9 (PHQ-9) total score, which may "
     "obscure dimension-specific associations."),
    ("Methods",
     "We pooled 30,361 adults from six National Health and Nutrition Examination Survey "
     "(NHANES) cycles (2007\u20132018). Standardised somatic (items 3\u20135) and cognitive-affective "
     "(items 1, 2, 6\u20139) subscores were analysed. Dimension-differential associations of 12 "
     "energy-adjusted nutrients were tested with a within-person dimension contrast in survey-weighted linear "
     "regression with design-based variance estimation and Benjamini\u2013Hochberg "
     "correction, triangulated with permutation importance and XGBoost/SHAP, and examined for "
     "directional consistency across independent survey periods and robustness to two-day "
     "dietary intake."),
    ("Results",
     "Under design-based inference, two of twelve nutrients showed false discovery rate "
     "(FDR)-significant differential associations: dietary fibre (single-day q = 0.025; "
     "two-day q = 0.012) and vitamin B12 (q = 0.037; a positive association confined to the "
     "somatic dimension that attenuated with two-day intake, q = 0.43). Magnesium showed a "
     "similar but borderline association (p = 0.051, q = 0.10). The six nutrients "
     "FDR-significant under model-based standard errors were directionally "
     "consistent across survey periods but not significant in both. Associations "
     "were concentrated in women and younger adults."),
    ("Conclusions",
     "Dietary fibre intake was preferentially associated with the somatic rather than the "
     "cognitive-affective dimension of depressive symptoms, a pattern concealed by total-score "
     "analysis; vitamin B12 was associated with the somatic dimension only. Given the "
     "cross-sectional design and small effects, these findings are hypothesis-generating."),
]

# ----------------------------------------------------------------------------
# 正文 blocks: ("h1", text) / ("h2", text) / ("h3", text) / ("p", text)
# ----------------------------------------------------------------------------
BODY = [
    ("h1", "1. Introduction"),
    ("p",
     "Depression is a leading contributor to global disability, yet its clinical "
     "presentation and biological underpinnings are markedly heterogeneous (GBD 2021 "
     "Diseases and Injuries Collaborators, 2024). Factor-analytic studies of the "
     "nine-item Patient Health Questionnaire (PHQ-9) consistently recover a correlated "
     "two-factor structure: a somatic factor capturing sleep disturbance, fatigue and "
     "appetite change, and a cognitive-affective factor capturing depressed mood, "
     "anhedonia, worthlessness, concentration difficulties, psychomotor change and "
     "suicidal ideation (Bi et al., 2021; Hall et al., 2021; Shin et al., 2020). These "
     "dimensions may diverge in their associations with functioning and quality of life "
     "and may map onto partly distinct pathophysiological processes."),
    ("p",
     "In parallel, nutritional psychiatry has linked specific nutrients to depressive symptoms. "
     "A dose\u2013response meta-analysis reported 34% lower depression risk for the highest versus "
     "lowest magnesium intake and 7% lower risk per 100 mg/day (Hajhashemy et al., 2025). In "
     "NHANES, higher vitamin C intake (Zhao et al., 2024) and higher dietary fibre intake "
     "(Yang et al., 2024) have been inversely associated with depressive symptoms, magnesium "
     "depletion scores have been positively associated with depression (Zhao and Jin, 2024), "
     "and cross-national analyses have linked mineral intakes, including potassium, to "
     "depression (Chen et al., 2023; Kim et al., 2025). Almost all of these studies, however, "
     "modelled depressive symptoms as a single total score or a binary case definition. Whether "
     "specific nutrients relate preferentially to the somatic versus the cognitive-affective "
     "dimension has, to our knowledge, not been examined."),
    ("p",
     "Our analysis is grounded in a dimensional biobehavioural account of depression. Somatic "
     "symptoms (disturbed sleep, fatigue, appetite change) are closely linked to energy balance, "
     "sleep\u2013wake regulation, neuromuscular function and inflammatory signalling, whereas "
     "cognitive-affective symptoms (low mood, anhedonia, poor concentration) are more closely "
     "tied to reward and executive function and monoaminergic neurotransmission. If these "
     "domains have partly distinct biology, nutrients acting on energy metabolism, neuromuscular "
     "function, sleep regulation or gut\u2013brain signalling should be more strongly associated "
     "with the somatic than with the cognitive-affective dimension. Two nutrients are of "
     "particular interest. Magnesium is a cofactor in over 300 enzymatic reactions and is "
     "involved in neuromuscular excitability and sleep regulation; dietary fibre is fermented "
     "to short-chain fatty acids and influences gut\u2013brain signalling, sleep and low-grade "
     "inflammation. We formulated two a priori hypotheses: (H1) at least some "
     "nutrients would show dimension-differential associations with depressive symptoms; and "
     "(H2) magnesium and dietary fibre would be more strongly inversely associated with the "
     "somatic than with the cognitive-affective dimension. Because this is a secondary analysis "
     "of publicly available, de-identified data, the study was not prospectively registered; "
     "the theoretical framework and hypotheses stated here were specified a priori, and all "
     "analyses, including those not supportive of the hypotheses, are reported."),
    ("p",
     "We tested these hypotheses in NHANES 2007\u20132018 (N = 30,361) using a within-person "
     "dimension contrast for 12 energy-adjusted nutrients, cross-period replication and triangulation "
     "with ridge permutation importance and XGBoost/SHAP."),

    ("h1", "2. Methods"),
    ("h2", "2.1. Study design and participants"),
    ("p",
     "This observational study is reported in accordance with the Strengthening the Reporting of "
     "Observational Studies in Epidemiology (STROBE) statement for cross-sectional studies "
     "(von Elm et al., 2007); the completed checklist is provided in the Supplementary Material."),
    ("p",
     "We used publicly available data from NHANES, a continuous, nationally representative, "
     "multi-stage probability survey of the non-institutionalised civilian population of the "
     "United States conducted by the National Center for Health Statistics (NCHS) (National "
     "Center for Health Statistics, 2024). NHANES protocols were approved by the NCHS Research "
     "Ethics Review Board and all participants provided written informed consent. The present "
     "analysis used de-identified data only and was exempt from additional ethical "
     "review."),
    ("p",
     "We pooled six cycles: 2007\u20132008, 2009\u20132010, 2011\u20132012, 2013\u20132014, 2015\u20132016 and "
     "2017\u20132018. Participants were included if they were aged \u226518 years; had valid PHQ-9 "
     "responses (at most one missing item per symptom dimension); had a valid first-day 24-hour "
     "dietary recall with total energy intake >100 kcal; and had a non-missing day-one dietary "
     "sampling weight (WTDRD1). The final analytic sample comprised 30,361 adults "
     "(2007\u20132012: n = 15,527; 2013\u20132018: n = 14,834)."),
    ("h2", "2.2. Depression symptom dimensions"),
    ("p",
     "Depressive symptoms were assessed with the PHQ-9, which asks how often each of nine "
     "symptoms was experienced during the previous two weeks (0 = not at all, 3 = nearly every "
     "day) (Kroenke et al., 2001). Consistent with the replicated two-factor structure of the "
     "PHQ-9 (Bi et al., 2021; Hall et al., 2021; Shin et al., 2020), we formed a somatic "
     "dimension from items 3 (sleep disturbance), 4 (fatigue) and 5 (appetite change; score range "
     "0\u20139) and a cognitive-affective dimension from items 1 (anhedonia), 2 (depressed mood), 6 "
     "(worthlessness), 7 (concentration), 8 (psychomotor change) and 9 (suicidal ideation; score "
     "range 0\u201318). When one item within a dimension was missing, the mean of the answered items "
     "was rescaled to the dimension maximum; participants with two or more missing items in "
     "either dimension were excluded. Because the two subscores have different ranges, each was "
     "standardised to a z-score (mean 0, SD 1 in the analytic sample) before analysis. We use the "
     "term \u201cdimension\u201d for these symptom groupings and do not equate them with clinical "
     "diagnostic subtypes; the PHQ-9 total score is used for descriptive purposes only."),
    ("p",
     "Sex was self-reported in NHANES as male or female and is referred to as sex throughout; "
     "gender identity was not assessed. Following recommendations for sex- and gender-based "
     "reporting, we present sex-stratified estimates in the Supplementary Material and discuss "
     "their generalisability in the limitations."),
    ("h2", "2.3. Dietary nutrient intake"),
    ("p",
     "Nutrient intakes were derived from the day-one 24-hour dietary recall (DR1TOT, \u201cWhat We Eat "
     "in America\u201d), administered by trained interviewers. We examined 12 nutrients with "
     "complete coverage across the six cycles: vitamin C, vitamin D, vitamin B6, vitamin B12, "
     "zinc, magnesium, calcium, iron, dietary fibre, potassium, sodium and alpha-tocopherol "
     "(vitamin E). To control for total energy intake and to express nutrient density, each "
     "nutrient was divided by total energy intake (kcal) and rescaled to intake per 1,000 kcal "
     "(Rhee et al., 2014; Willett and Stampfer, 1986). In sensitivity analyses we used the mean of "
     "the first- and second-day recalls (DR1TOT + DR2TOT) to approximate usual intake. Nutrient "
     "estimates from 24-hour recalls cover foods and beverages and do not capture supplemental "
     "intake, and sodium is estimated with substantial within-person error; these features are "
     "considered in the limitations."),
    ("h2", "2.4. Covariates"),
    ("p",
     "Covariates were selected a priori as plausible common causes of diet and depressive "
     "symptoms: age (continuous, years), sex (male/female), race and ethnicity (Mexican "
     "American, other Hispanic, non-Hispanic White, non-Hispanic Black, other or multiracial), "
     "family income-to-poverty ratio (PIR, continuous), body mass index (BMI, kg/m\u00b2, "
     "continuous), smoking status, alcohol use, and survey cycle (categorical). Physical activity "
     "was not included because its assessment instrument changed across the six cycles, and "
     "energy intake was accounted for by the nutrient-density formulation. Missing covariates "
     "were imputed with the sample median and flagged with missingness indicators."),
    ("h2", "2.5. Statistical analysis"),
    ("h3", "2.5.1. Survey weighting and design-based variance"),
    ("p",
     "All single-day analyses used the day-one dietary weight (WTDRD1), normalised to a mean of "
     "1, with weighted least squares. Two-day analyses used the WTDR2D weight and 26,601 "
     "participants with a valid second-day recall. Primary standard errors were design-based: "
     "coefficient variances used Taylor linearisation with stratification on the NHANES "
     "stratum variable SDMVSTRA (90 strata, unique across cycles), clustering on the primary "
     "sampling unit SDMVPSU (184 PSUs), PSU-level weighted score contributions and the "
     "finite-sample correction n_h/(n_h \u2212 1) within strata; p values used a t distribution "
     "with 94 degrees of freedom (PSUs minus strata). For transparency we also report the "
     "model-based standard errors initially specified; the ratio of design-based to "
     "model-based variance (design effect) ranged from 1.38 to 2.87 (Supplementary Table S6)."),
    ("h3", "2.5.2. Dimension-differential contrast"),
    ("p",
     "For each nutrient we estimated the weighted model diff_z = \u03b2\u2080 + \u03b2_diff \u00d7 (nutrient density) + "
     "\u03a3 \u03b3\u2096 \u00d7 covariate\u2096 + \u03b5, where diff_z = cognitive_z \u2212 somatic_z. Because both subscores are "
     "standardised, the coefficients are comparable despite different raw ranges (0\u20139 vs. "
     "0\u201318); moreover, any determinant that shifts both subscales equally cancels from the "
     "difference, so \u03b2_diff isolates dimension-specific associations while the covariates allow "
     "for differential confounding. A positive \u03b2_diff indicates that the association is more "
     "negative (or less positive) for the somatic than for the cognitive-affective dimension; a "
     "negative value indicates the reverse. Because a negative sign can arise either from a "
     "stronger inverse cognitive-affective association or from a positive association confined "
     "to the somatic dimension, we also report the separate standardised associations with each "
     "dimension (som_z and cog_z). The Benjamini\u2013Hochberg procedure was applied across all 12 "
     "nutrients to the design-based p values (false discovery rate q < 0.05). To aid "
     "interpretation, \u03b2_diff was also expressed per 1-SD higher nutrient density."),
    ("h3", "2.5.3. Directional replication across survey periods"),
    ("p",
     "The pooled sample was split by survey period into a discovery set (2007\u20132012) and a "
     "validation set (2013\u20132018), and models were re-estimated independently in each period. We "
     "considered a finding to be replicated if \u03b2_diff had the same sign in both periods and "
     "p < 0.05 in both."),
    ("h3", "2.5.4. Interpretable machine learning"),
    ("p",
     "As a non-parametric complement, gradient-boosted decision trees (XGBoost) (Chen and "
     "Guestrin, 2016) with 400 trees (maximum depth 5, learning rate 0.04, subsample 0.85, "
     "column subsample 0.9) were trained on a random 70% split to predict each standardised "
     "dimension from the 12 standardised nutrient densities and six covariates (age, sex, PIR, "
     "BMI, smoking, alcohol); predictive performance was assessed in the remaining 30%. SHapley "
     "Additive exPlanations (SHAP) (Lundberg and Lee, 2017) were computed with tree SHAP for a "
     "random subset of 6,000 participants from the test set. For each nutrient, the mean absolute "
     "SHAP value indexed importance for each dimension, and the difference in importance "
     "(somatic minus cognitive) indexed relative dimension-specific attribution. Ridge regression "
     "with permutation importance served as a linear reference. A nutrient was considered to show "
     "triangulated dimension-specific attribution when the weighted linear contrast and the two "
     "machine-learning attributions pointed in the same direction."),
    ("h3", "2.5.5. Sensitivity and supplementary analyses"),
    ("p",
     "We (i) excluded participants with implausible total energy intake (>3 SD from the sample "
     "mean); (ii) repeated analyses without survey weights; (iii) performed a permutation "
     "negative control (200 shuffles of diff_z); (iv) replaced single-day nutrient densities "
     "with the two-day mean (DR1TOT + DR2TOT); (v) fitted restricted cubic splines (4 knots at "
     "the 5th, 35th, 65th and 95th percentiles) to examine non-linearity; and (vi) computed "
     "approximate E-values to quantify robustness to unmeasured confounding (VanderWeele and "
     "Ding, 2017). Subgroup analyses by sex, age group (18\u201344, 45\u201364, \u226565 years) and BMI "
     "category (<25, 25\u201330, \u226530 kg/m\u00b2) were exploratory and are reported descriptively. "
     "The two-day and cross-period models were re-estimated with design-based variance; the "
     "remaining sensitivity analyses (energy exclusion, unweighted estimation, permutation "
     "testing, subgroups and splines) are reported with model-based standard errors and are "
     "interpreted as descriptive."),
    ("h3", "2.5.6. Software and thresholds"),
    ("p",
     "Analyses were performed in Python 3 (pandas, NumPy, statsmodels, XGBoost, SHAP). Two-sided "
     "p < 0.05 and FDR q < 0.05 were considered statistically significant."),

    ("h1", "3. Results"),
    ("h2", "3.1. Sample characteristics"),
    ("p",
     "The analytic sample comprised 30,361 adults (weighted mean age 46.6 years; 51.2% women; "
     "mean BMI 29.0 kg/m\u00b2). Mean \u00b1 SD scores were 1.78 \u00b1 2.12 for the somatic dimension (range "
     "0\u20139), 1.49 \u00b1 2.65 for the cognitive-affective dimension (range 0\u201318) and 3.27 \u00b1 4.32 for "
     "the PHQ-9 total; 8.4% had a total score \u226510. Across ascending tertiles of the somatic "
     "subscore, BMI (28.4, 28.9 and 30.5 kg/m\u00b2), the proportion of women (41.9%, 52.1% and "
     "60.7%) and cognitive-affective subscores (0.29, 1.05 and 3.67) increased monotonically, "
     "whereas PIR decreased (2.59, 2.56 and 2.10) (Supplementary Table S1)."),
    ("h2", "3.2. Dimension-differential associations"),
    ("p",
     "Design effects (design-based divided by model-based variance) ranged from 1.38 to 2.87 "
     "(Supplementary Table S6). Under design-based inference with Benjamini\u2013Hochberg "
     "correction, two of 12 nutrients showed FDR-significant differential associations "
     "(Table 1, Figure 1): dietary fibre (\u03b2_diff = +0.0045, p = 0.0021, q = 0.025; +0.021 SD per "
     "SD) and vitamin B12 (\u03b2_diff = \u22120.0056, p = 0.0062, q = 0.037). Four were nominally "
     "significant without surviving correction: sodium (p = 0.018, q = 0.054), potassium "
     "(p = 0.018, q = 0.054), vitamin C (p = 0.028, q = 0.066) and magnesium (p = 0.051, "
     "q = 0.102); the remaining six showed no evidence of a differential association (all "
     "q \u2265 0.42). Under the model-based standard errors that we had initially specified, six "
     "nutrients were FDR-significant (q = 0.0006\u20130.0098; Supplementary Table S6)."),
    ("p",
     "The dimension-specific coefficients clarified the pattern (Table 1). Dietary fibre was "
     "inversely associated with both dimensions, more strongly with the somatic dimension "
     "(\u03b2 = \u22120.0115 vs. \u22120.0071; both p < 0.001). Vitamin B12 showed a positive association "
     "with the somatic dimension only (\u03b2 = +0.0063, p = 0.028 vs. \u03b2 = +0.0007, p = 0.82); its "
     "negative \u03b2_diff therefore reflects the confinement of this positive association to the "
     "somatic dimension rather than a stronger inverse cognitive-affective association. "
     "Potassium was inversely associated with both dimensions (\u03b2 = \u22120.000070, p = 0.0004 vs. "
     "\u22120.000039, p = 0.024), whereas sodium was associated with the cognitive-affective "
     "dimension only (\u03b2 = \u22120.000046, p = 0.0007 vs. \u22120.000020, p = 0.148). For magnesium "
     "(\u03b2 = \u22120.00029, p = 0.145 vs. \u22120.00005, p = 0.78) and vitamin C (\u03b2 = \u22120.00022, "
     "p = 0.22 vs. +0.00005, p = 0.79), neither dimension-specific coefficient was significant. "
     "Standardised \u03b2_diff for the six leading nutrients ranged from 0.014 to 0.021 SD per SD, "
     "indicating small individual-level effects."),
    ("h2", "3.3. Directional consistency across survey periods"),
    ("p",
     "Seven of the 12 nutrients had \u03b2_diff of the same sign in the discovery (2007\u20132012) and "
     "validation (2013\u20132018) periods, but no nutrient was nominally significant in both "
     "(Table 2; Supplementary Table S2). All six nutrients that were FDR-significant under "
     "model-based standard errors were directionally consistent: magnesium (+0.00023, "
     "p = 0.274 vs. +0.00026, p = 0.092), dietary fibre (+0.00124, p = 0.525 vs. +0.00778, "
     "p < 0.001), vitamin B12 (\u22120.00572, p = 0.014 vs. \u22120.00517, p = 0.223), vitamin C "
     "(+0.00026, p = 0.129 vs. +0.00027, p = 0.119), potassium (+0.000012, p = 0.560 vs. "
     "+0.000047, p = 0.0073) and sodium (\u22120.00005, p = 0.010 vs. \u22120.00001, p = 0.487). For "
     "fibre, potassium and sodium the signal was significant in one period only; for magnesium, "
     "vitamin B12 and vitamin C in neither. We therefore describe them as directionally consistent "
     "rather than replicated."),
    ("h2", "3.4. Triangulation with interpretable machine learning"),
    ("p",
     "Potassium, vitamin B12, vitamin C and zinc showed concordant dimension-specific attribution "
     "across the weighted contrast, permutation importance and SHAP (Supplementary Table S3). "
     "Potassium, vitamin B12 and vitamin C were attributed more to the somatic dimension by "
     "weighted regression, permutation importance (somatic minus cognitive difference +0.00016, "
     "+0.00094 and +0.00009, respectively) and SHAP (+0.0054, +0.0019 and +0.0012); zinc was "
     "attributed more to the cognitive-affective dimension (SHAP difference \u22120.0092). Dietary "
     "fibre showed somatic-leaning attribution in the weighted linear model (design-based "
     "q = 0.025) and permutation importance (+0.0034) but not in tree-based SHAP (\u22120.0012), so "
     "its attribution is method-dependent. Magnesium showed a small positive SHAP difference (+0.0005) and "
     "negative SHAP\u2013feature correlations in both dimensions (higher intake predicted lower "
     "symptoms), but SHAP did not discriminate its dimension. The XGBoost models "
     "explained little variance in the test set (R\u00b2 \u2248 0.07 for both dimensions), consistent "
     "with the small individual-level associations."),
    ("h2", "3.5. Robustness and sensitivity to two-day dietary intake"),
    ("p",
     "Table 2 summarises robustness of the six leading nutrients. In model-based sensitivity "
     "analyses, excluding participants with extreme energy intake and removing survey weights "
     "did not materially change the differential estimate for magnesium (p = 0.0020 and 0.0004) "
     "or dietary fibre (both p < 0.0001). In the permutation negative control (200 shuffles), "
     "the observed estimates were exceeded in 5.0% of shuffles for magnesium, 0% for dietary "
     "fibre and 2.5\u20136.5% for the other four nutrients. "
     "Approximate E-values ranged from 1.13 to 1.17."),
    ("p",
     "When single-day nutrient densities were replaced by the two-day mean (n = 26,601; Figure 3; "
     "Table 2), the sign of \u03b2_diff was preserved for 8 of 12 nutrients. Under design-based "
     "inference, dietary fibre remained FDR-significant (p = 0.0010, q = 0.012), whereas the "
     "other nutrients did not: magnesium (p = 0.017, q = 0.104), potassium (p = 0.055, "
     "q = 0.178), calcium (p = 0.066, q = 0.178) and sodium (p = 0.074, q = 0.178) were "
     "nominally significant only, and vitamin B12 attenuated (p = 0.286, q = 0.43). Under "
     "model-based standard errors, dietary fibre (q = 0.0051) and magnesium (q = 0.0120) were "
     "FDR-significant (Supplementary Table S6). Calcium showed a cognitive-leaning association "
     "with two-day intake (p = 0.066) that was absent with single-day intake (p = 0.245); we "
     "regard this as unconfirmed."),
    ("h2", "3.6. Exploratory subgroup analyses"),
    ("p",
     "In exploratory subgroup analyses with model-based standard errors (Supplementary Table "
     "S4), the dimension-differential associations of magnesium and dietary fibre were largely "
     "confined to women and adults aged 18\u201344 years. For magnesium, \u03b2_diff was +0.00049 "
     "(p < 0.001) in women and \u22120.00006 (p = 0.62) in men, and +0.00045 (p = 0.0002) at age "
     "18\u201344 vs. p = 0.68 at 45\u201364 and p = 0.25 at \u226565. For dietary fibre, the association was "
     "present in both sexes (women +0.0049, p = 0.002; men +0.0042, p = 0.007) and at age 18\u201344 "
     "(+0.0078, p < 0.001) but not at 45\u201364 (p = 0.32) or \u226565 (p = 0.72); by BMI it was "
     "significant only at <25 kg/m\u00b2 (+0.0073, p < 0.001; 25\u201330, p = 0.068; \u226530, p = 0.33), "
     "whereas magnesium showed similar estimates at BMI <25 (p = 0.053) and 25\u201330 (p = 0.028) "
     "and none at \u226530 (p = 0.63)."),
    ("h2", "3.7. Non-linearity"),
    ("p",
     "Restricted cubic spline models showed no departure from linearity for dietary fibre "
     "(non-linearity p = 0.244), vitamin C or potassium (both \u0394R\u00b2 < 0.001; Supplementary "
     "Table S5). For magnesium, a small non-linear component was detected (p = 0.020) but "
     "explained negligible variance (\u0394R\u00b2 = 0.0002)."),

    ("h1", "4. Discussion"),
    ("h2", "4.1. Principal findings"),
    ("p",
     "In a nationally representative sample of 30,361 adults, a within-person dimension "
     "contrast identified dietary fibre as the leading nutrient. Its somatic-leaning "
     "differential association survived design-based FDR correction (q = 0.025), "
     "remained FDR-significant with two-day mean intake (q = 0.012), was directionally "
     "consistent across survey periods, and was robust to exclusion of extreme energy "
     "intakes and to permutation testing. Vitamin B12 was associated with the somatic "
     "dimension only (q = 0.037) but attenuated with two-day intake (q = 0.43). "
     "Magnesium, sodium, potassium and vitamin C showed nominal design-based "
     "differential associations (p = 0.018–0.051) that did not survive FDR correction; "
     "magnesium's direction was nonetheless consistent across analyses (two-day p = "
     "0.017; same sign in both periods). Design-based inference reduced the number of "
     "FDR-significant nutrients from six under model-based standard errors to two. "
     "Differential associations were concentrated in women and younger adults. As a "
     "descriptive complement, machine learning supported dimension-specific attribution "
     "for potassium, vitamin B12, vitamin C and zinc, but not for dietary fibre."),
    ("h2", "4.2. Comparison with previous work and interpretation"),
    ("p",
     "Our results extend previous evidence on magnesium. The inverse association of "
     "magnesium intake with depression risk (Hajhashemy et al., 2025) and with "
     "magnesium depletion scores (Zhao and Jin, 2024) was based on total-score or "
     "diagnostic outcomes. Here the inverse association was confined to the somatic "
     "dimension (−0.017 vs. −0.003 SD per SD); however, under design-based inference "
     "the differential contrast was borderline (p = 0.051, q = 0.10) and the somatic "
     "coefficient was not significant (p = 0.145). The direction was nonetheless "
     "consistent across all analyses (two-day p = 0.017; same sign in both periods). "
     "Magnesium's roles in ATP-dependent reactions, neuromuscular excitability and "
     "sleep quality map onto sleep disturbance, fatigue and appetite change rather than "
     "low mood or anhedonia, so we regard this gradient as suggestive. Its "
     "concentration in women and younger adults echoes reports of sex- and "
     "age-dependent associations, although the subgroup analyses were exploratory."),
    ("p",
     "For dietary fibre, our results extend a prior NHANES report of an inverse "
     "association with total PHQ-9 scores (Yang et al., 2024) by showing that the "
     "association was approximately 1.6 times larger for the somatic than for the "
     "cognitive-affective dimension (−0.053 vs. −0.033 SD per SD). Dietary fibre was "
     "the only nutrient whose differential association survived design-based FDR "
     "correction, and the only one that also survived correction with two-day intake. "
     "Fibre is fermented to short-chain fatty acids that influence gut–brain "
     "signalling, low-grade inflammation and sleep, pathways plausibly connected to "
     "sleep disturbance, fatigue and appetite rather than guilt or suicidality. Its "
     "inconsistency across SHAP and subgroup analyses nevertheless cautions against a "
     "strong interpretation."),
    ("p",
     "The positive association between vitamin B12 density and the somatic dimension "
     "was unexpected. Although it survived design-based FDR correction (q = 0.037), it "
     "attenuated with two-day intake (p = 0.286) and may reflect supplement use, "
     "reverse causation, or the co-occurrence of B12-rich foods with other dietary "
     "patterns. Because 24-hour recalls exclude supplements, vitamin B12 status cannot "
     "be inferred from intake, and we do not interpret higher intake as harmful. The "
     "nominal cognitive-leaning sodium association (p = 0.018) should likewise be read "
     "in the context of the large measurement error of 24-hour sodium estimates."),
    ("p",
     "Methodologically, our findings illustrate both the value and the limits of "
     "triangulation. The weighted contrast, permutation importance and SHAP agreed for "
     "potassium, vitamin B12, vitamin C and zinc, and disagreed only for dietary fibre, "
     "the nutrient most correlated with the others; tree-based attribution therefore "
     "appears less stable than the parametric contrast for correlated nutrients. The "
     "low predictive variance of the XGBoost models (R² ≈ 0.07) confirms that "
     "individual nutrient densities are weak predictors of depressive symptoms."),
    ("h2", "4.3. Implications"),
    ("p",
     "For affective disorders research, these results suggest that nutritional studies "
     "that collapse the PHQ-9 into a total score may dilute or conceal "
     "dimension-specific signals. Future studies could prespecify dimension-resolved "
     "outcomes and test whether the somatic–cognitive gradient replicates with "
     "clinician-rated measures. For clinical practice, the effect sizes are small and "
     "the design is cross-sectional; the findings do not support any recommendation for "
     "magnesium or dietary fibre supplementation, or for dietary change, in the "
     "treatment of depression, and their relevance is hypothesis-generating. If the "
     "gradient is confirmed, patients with prominent sleep, fatigue and appetite "
     "symptoms might be an informative subgroup for mechanistic studies of diet, gut "
     "microbiota and sleep."),
    ("h2", "4.4. Strengths and limitations"),
    ("p",
     "Strengths include the large, nationally representative sample; a within-person dimension "
     "contrast comparing two symptom dimensions; an a priori, theory-driven hypothesis; "
     "design-based variance estimation accounting for the NHANES strata and primary sampling "
     "units; cross-period directional replication; triangulation across three analytic "
     "paradigms; and comprehensive sensitivity analyses."),
    ("p",
     "Several limitations should be considered. First, the design is cross-sectional, "
     "so reverse causation and residual confounding cannot be excluded; the E-values "
     "(1.13–1.17) indicate that an unmeasured confounder associated with both the "
     "nutrient and the dimension-differential outcome by a risk ratio of about 1.15 "
     "would be sufficient to explain the dietary fibre finding. Second, the effects are "
     "small (standardised β_diff 0.014–0.021 SD per SD; XGBoost R² ≈ 0.07), and their "
     "clinical relevance is limited. Third, nutrient exposure relied on a single "
     "24-hour recall with known measurement error. Although the two-day mean (n = "
     "26,601) preserved the fibre association and attenuated vitamin B12 as expected "
     "for regression dilution, two repeats do not remove this error; supplements were "
     "not captured, and sodium was especially imprecise. Fourth, although primary "
     "inference was design-based, the design effects (1.38–2.87) were substantial and "
     "reduced the number of FDR-significant findings from six to two. Four strata "
     "contained three PSUs and some secondary analyses had limited degrees of freedom, "
     "so the results for sodium and potassium (q = 0.054) and for magnesium (q = 0.10) "
     "should be regarded as tentative. Fifth, covariate missingness was handled by "
     "median imputation with missing indicators; physical activity could not be "
     "harmonised across cycles, comorbidity was not adjusted, and antidepressant use "
     "was not available, leaving possible residual confounding by activity. Sixth, the "
     "PHQ-9 is a screening instrument rather than a diagnostic interview; the dimension "
     "subscores were derived from factor-analytic groupings rather than a validated "
     "clinical scale, and measurement invariance across sex and age was not tested. "
     "Seventh, multiplicity was controlled across the 12 primary nutrients but not "
     "across exploratory secondary, subgroup or machine-learning analyses. Finally, the "
     "findings may not generalise beyond non-institutionalised US adults surveyed in "
     "2007–2018."),
    ("h2", "4.5. Conclusion"),
    ("p",
     "Dietary fibre intake showed a small but design-based FDR-robust, somatic-leaning "
     "differential association with depressive symptoms; vitamin B12 was associated "
     "with the somatic dimension only, and magnesium showed a consistent but borderline "
     "gradient. These results suggest that the association between diet and depression "
     "may be dimension-specific, and they support dimension-resolved outcome "
     "measurement in future nutritional psychiatry research."),
    ("h1", "Declarations"),
    ("p", "CRediT authorship contribution statement: see declarations file."),
]

DECLARATIONS = [
    ("h1", "CRediT authorship contribution statement"),
    ("p", "Yan Yan: Conceptualization, Methodology, Software, Formal analysis, Data curation, "
          "Visualization, Writing \u2013 original draft, Funding acquisition, Supervision. "
          "Wenbin Song: Validation, Investigation, Writing \u2013 review & editing. "
          "Jiamin Deng: Validation, Writing \u2013 review & editing."),
    ("h1", "Declaration of competing interest"),
    ("p", "The authors declare that they have no known competing financial interests or personal "
          "relationships that could have appeared to influence the work reported in this paper."),
    ("h1", "Funding"),
    ("p", "This work was supported by the Liaoning Provincial Education Science Research Base "
          "Special Project (JG26JDA03). The funder had no role in the design of the study, the "
          "analysis, interpretation of data, or the decision to submit the manuscript for "
          "publication."),
    ("h1", "Data availability"),
    ("p", "The NHANES data analysed in this study are publicly available from the National "
          "Center for Health Statistics (https://www.cdc.gov/nchs/nhanes/). The analysis code "
          "and derived result tables are publicly available at "
          "https://github.com/yyan256/nhanes-depression-dimensions"),
    ("h1", "Acknowledgements"),
    ("p", "The authors thank the National Center for Health Statistics and the NHANES "
          "participants for making these data available."),
    ("h1", "Declaration of generative AI and AI-assisted technologies in the manuscript preparation process"),
    ("p", "During the preparation of this work the authors used an AI-assisted writing tool to "
          "help draft and format sections of the manuscript and to check consistency between "
          "the text and the result tables. The authors reviewed and edited the content and take "
          "full responsibility for the content of the publication."),
]

# 参考文献（作者-年份，按第一作者姓氏字母序）
REFERENCES = [
    "Bi, Y., Wang, L., Cao, C., Fang, R., Li, G., Liu, P., Luo, S., Yang, H., Hall, "
    "B.J., 2021. The factor structure of major depressive symptoms in a sample of "
    "Chinese earthquake survivors. BMC Psychiatry 21, 59. "
    "https://doi.org/10.1186/s12888-020-02993-3",

    "Chen, S., Liu, J., Kang, X., Cui, K., Zhang, D., 2023. Association of dietary "
    "mineral mixture with depressive symptoms: a combination of Bayesian approaches. "
    "Prev. Med. 175, 107661. https://doi.org/10.1016/j.ypmed.2023.107661",

    "Chen, T., Guestrin, C., 2016. XGBoost: a scalable tree boosting system. In: "
    "Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery "
    "and Data Mining, pp. 785–794. https://doi.org/10.1145/2939672.2939785",

    "GBD 2021 Diseases and Injuries Collaborators, 2024. Global incidence, prevalence, years "
    "lived with disability (YLDs), disability-adjusted life-years (DALYs), and healthy life "
    "expectancy (HALE) for 375 diseases and injuries in 204 countries and territories, "
    "1990\u20132021: a systematic analysis for the Global Burden of Disease Study 2021. Lancet 403, "
    "2133\u20132161. https://doi.org/10.1016/S0140-6736(24)00757-8",

    "Hajhashemy, Z., Shirani, F., Askari, G., 2025. Dietary magnesium intake in "
    "relation to depression in adults: a GRADE-assessed systematic review and "
    "dose–response meta-analysis. Nutr. Rev. 83, 217–229. "
    "https://doi.org/10.1093/nutrit/nuae056",

    "Hall, B.J., Patel, A., Lao, L., Liem, A., Mayawati, E.H., Tjipto, S., 2021. Structural "
    "validation of the Patient Health Questionnaire-9 among Filipina and Indonesian female "
    "migrant domestic workers. Psychiatry Res. 295, 113575. "
    "https://doi.org/10.1016/j.psychres.2020.113575",

    "Kim, J., Kim, I., Lee, J., Jeon, K., Kang, J., Lee, D., Choi, S., Kim, H., et al., "
    "2025. Mineral intake and depression: a cross-sectional comparative study based on "
    "the National Health and Nutrition Examination Survey. Nutrients 17, 2593. "
    "https://doi.org/10.3390/nu17162593",

    "Kroenke, K., Spitzer, R.L., Williams, J.B.W., 2001. The PHQ-9: validity of a brief "
    "depression severity measure. J. Gen. Intern. Med. 16, 606–613. "
    "https://doi.org/10.1046/j.1525-1497.2001.016009606.x",

    "Lundberg, S.M., Lee, S.-I., 2017. A unified approach to interpreting model predictions. "
    "Adv. Neural Inf. Process. Syst. 30, 4765\u20134774.",

    "National Center for Health Statistics, 2024. National Health and Nutrition Examination "
    "Survey: Analytic Guidelines, 2011\u20132018. Centers for Disease Control and Prevention, "
    "Hyattsville, MD.",

    "Rhee, J.J., Cho, E., Willett, W.C., 2014. Energy adjustment of nutrient intakes is "
    "preferable to adjustment using body weight and physical activity in "
    "epidemiological analyses. Public Health Nutr. 17, 1054–1060. "
    "https://doi.org/10.1017/S1368980013001390",

    "Shin, C., Ko, Y.-H., An, H., Yoon, H.-K., Han, C., 2020. Normative data and "
    "psychometric properties of the Patient Health Questionnaire-9 in a nationally "
    "representative Korean population. BMC Psychiatry 20, 194. "
    "https://doi.org/10.1186/s12888-020-02613-0",

    "VanderWeele, T.J., Ding, P., 2017. Sensitivity analysis in observational research: "
    "introducing the E-value. Ann. Intern. Med. 167, 268–274. "
    "https://doi.org/10.7326/M16-2607",

    "von Elm, E., Altman, D.G., Egger, M., et al., 2007. The Strengthening the "
    "Reporting of Observational Studies in Epidemiology (STROBE) statement: guidelines "
    "for reporting observational studies. Lancet 370, 1453–1457. "
    "https://doi.org/10.1016/S0140-6736(07)61602-X",

    "Willett, W.C., Stampfer, M.J., 1986. Total energy intake: implications for "
    "epidemiologic analyses. Am. J. Epidemiol. 124, 17–27. "
    "https://doi.org/10.1093/oxfordjournals.aje.a114366",

    "Yang, Y., Shi, L., Zeng, S., Chen, C., 2024. Association between dietary fiber and "
    "the severity of depression symptoms. Behav. Neurol. 2024, 5510304. "
    "https://doi.org/10.1155/2024/5510304",

    "Zhao, D., Long, X., Wang, J., 2024. Association of dietary vitamin C intake with "
    "depression in adults: a cross-sectional study of NHANES from 2005 to 2020. J. "
    "Affect. Disord. 358, 113–120. https://doi.org/10.1016/j.jad.2024.05.032",

    "Zhao, W., Jin, H., 2024. Magnesium depletion score and depression: a positive "
    "correlation among US adults. Front. Public Health 12, 1486434. "
    "https://doi.org/10.3389/fpubh.2024.1486434",
]

# 表 1（主分析）：来自 jad_rev_design_variance.csv（设计方差为主）
TABLE1 = {
    "caption": "Table 1. Dimension-differential associations of 12 energy-adjusted dietary "
               "nutrients with standardised somatic and cognitive-affective PHQ-9 subscale scores "
               "(NHANES 2007\u20132018, N = 30,361).",
    "header": ["Nutrient", "\u03b2 somatic (p)", "\u03b2 cognitive-affective (p)",
               "\u03b2_diff (p)", "q_diff", "\u03b2_diff per SD"],
    "rows": [
        ["Dietary fibre", "\u22120.0115 (<0.001)", "\u22120.0071 (<0.001)", "+0.0045 (0.0021)", "0.025\u00b9", "+0.0207"],
        ["Vitamin B12", "+0.0063 (0.028)", "+0.0007 (0.82)", "\u22120.0056 (0.0062)", "0.037\u00b9", "\u22120.0192"],
        ["Sodium", "\u22120.000020 (0.148)", "\u22120.000046 (0.0007)", "\u22120.000026 (0.018)", "0.054", "\u22120.0153"],
        ["Potassium", "\u22120.000070 (0.0004)", "\u22120.000039 (0.024)", "+0.000031 (0.018)", "0.054", "+0.0150"],
        ["Vitamin C", "\u22120.00022 (0.217)", "+0.00005 (0.789)", "+0.00027 (0.028)", "0.066", "+0.0136"],
        ["Magnesium", "\u22120.00029 (0.145)", "\u22120.00005 (0.78)", "+0.00024 (0.051)", "0.102", "+0.0139"],
        ["Calcium", "+0.000019 (0.617)", "\u22120.000018 (0.647)", "\u22120.000036 (0.245)", "0.420", "\u22120.0087"],
        ["Zinc", "\u22120.00673 (0.004)", "\u22120.00858 (0.0007)", "\u22120.00185 (0.357)", "0.536", "\u22120.0055"],
        ["Vitamin E (\u03b1-tocopherol)", "\u22120.00431 (0.164)", "\u22120.00240 (0.481)", "+0.00192 (0.425)", "0.546", "+0.0050"],
        ["Vitamin B6", "\u22120.00194 (0.856)", "\u22120.00979 (0.232)", "\u22120.00785 (0.455)", "0.546", "\u22120.0059"],
        ["Vitamin D", "\u22120.00296 (0.263)", "\u22120.00177 (0.495)", "+0.00119 (0.580)", "0.632", "+0.0032"],
        ["Iron", "\u22120.00495 (0.040)", "\u22120.00569 (0.025)", "\u22120.00074 (0.686)", "0.686", "\u22120.0026"],
    ],
    "note": "Values are unstandardised regression coefficients from survey-weighted linear "
            "models of standardised subscale z-scores (somatic, cognitive-affective) or their "
            "within-person difference (cognitive minus somatic) on nutrient density (per 1,000 "
            "kcal), adjusted for age, sex, race/ethnicity, poverty income ratio, BMI, smoking, "
            "alcohol and survey cycle. p values and q values are design-based (Taylor "
            "linearisation with 90 strata and 184 primary sampling units, t distribution with 94 "
            "degrees of freedom; Benjamini\u2013Hochberg across 12 nutrients); results under "
            "model-based standard errors are given in Supplementary Table S6. Positive \u03b2_diff "
            "indicates a relatively more negative (or less positive) association for the somatic "
            "dimension. \u00b9 q < 0.05 (design-based Benjamini\u2013Hochberg, 12 tests). \u03b2_diff per SD = "
            "\u03b2_diff \u00d7 SD of nutrient density, expressing the contrast per 1-SD higher nutrient "
            "density. Nutrients are ordered by q_diff.",
}

# 表 2（稳健性汇总）
TABLE2 = {
    "caption": "Table 2. Robustness and cross-period directional consistency of the six leading "
               "dimension-differential nutrient associations (FDR-significant under model-based "
               "standard errors or nominally significant under design-based variance).",
    "header": ["Nutrient", "Primary q (design)", "p excl. extreme energy", "p unweighted",
               "Permutation p", "E-value", "Two-day p (design)", "Two-day q (design)",
               "Same sign in both periods"],
    "rows": [
        ["Dietary fibre", "0.025\u00b9", "<0.0001", "<0.0001", "0.000", "1.17", "0.0010", "0.012\u00b9", "Yes"],
        ["Vitamin B12", "0.037\u00b9", "0.0003", "0.0165", "0.025", "1.16", "0.286", "0.428", "Yes"],
        ["Sodium", "0.054", "0.0027", "0.0144", "0.060", "1.14", "0.074", "0.178", "Yes"],
        ["Potassium", "0.054", "0.0023", "0.0003", "0.045", "1.14", "0.055", "0.178", "Yes"],
        ["Vitamin C", "0.066", "0.0073", "0.086", "0.065", "1.13", "0.215", "0.375", "Yes"],
        ["Magnesium", "0.102", "0.0020", "0.0004", "0.050", "1.13", "0.017", "0.104", "Yes"],
    ],
    "note": "Primary q: design-based Benjamini\u2013Hochberg q for \u03b2_diff in the main single-day "
            "analysis (Table 1). p excl. extreme energy: exclusion of participants with total "
            "energy intake >3 SD from the mean (n = 29,991); p unweighted: survey weights "
            "removed; permutation p: proportion of 200 permutations of the outcome difference "
            "yielding an absolute \u03b2 at least as large as observed; all three, and the E-values, "
            "are model-based sensitivity analyses (Section 2.5.5). E-value: approximate E-value "
            "for the dimension-differential estimate on the risk-ratio scale (VanderWeele and "
            "Ding, 2017). Two-day p and q: design-based p and Benjamini\u2013Hochberg q for \u03b2_diff "
            "when nutrient density was the mean of the first- and second-day 24-hour recalls, "
            "using the two-day dietary weight WTDR2D (n = 26,601 with a valid second-day recall); "
            "only dietary fibre reached q < 0.05. Same sign in both "
            "periods: sign of \u03b2_diff consistent between the discovery (2007\u20132012, n = 15,527) "
            "and validation (2013\u20132018, n = 14,834) periods; no nutrient was nominally "
            "significant in both periods under either variance specification. The permutation "
            "p values, E-values and energy-exclusion/unweighted p values are model-based and "
            "descriptive, and the subgroup, spline and machine-learning analyses are not "
            "multiplicity-adjusted (Section 2.5.5). \u00b9 q < 0.05 "
            "(design-based Benjamini\u2013Hochberg, 12 tests).",
}

FIGURE_CAPTIONS = [
    ("Figure 1. Dimension-differential associations of 12 energy-adjusted dietary nutrients "
     "with the cognitive-affective minus somatic PHQ-9 difference. Circles are standardised "
     "dimension-differential coefficients (\u03b2_diff; cognitive minus somatic) per 1-SD higher "
     "nutrient density, with 95% confidence intervals based on design-based standard errors "
     "(Taylor linearisation; 90 strata, 184 primary sampling units, 94 degrees of freedom). "
     "Teal circles denote positive \u03b2_diff, i.e. an association that is relatively more "
     "negative (or less positive) for the somatic than for the cognitive-affective dimension; "
     "maroon circles denote negative \u03b2_diff, i.e. the reverse. Filled circles with an asterisk "
     "indicate design-based q < 0.05 (Benjamini\u2013Hochberg, 12 tests); open circles indicate "
     "non-significant contrasts. N = 30,361."),
    ("Figure 2. SHAP-based nutrient importance for the somatic and cognitive-affective "
     "dimensions. Bars show mean absolute SHAP values (mean |SHAP|) for 12 standardised "
     "nutrient densities in XGBoost models predicting each standardised dimension, computed in "
     "6,000 test-set participants. Nutrients are sorted by the somatic minus cognitive "
     "difference in mean |SHAP|; teal bars denote somatic importance and maroon bars denote "
     "cognitive-affective importance."),
    ("Figure 3. Sensitivity of the dimension-differential contrast to two-day dietary intake. "
     "Dimension-differential coefficients (\u03b2_diff; cognitive minus somatic) per 1-SD higher "
     "nutrient density expressed in SD units, with 95% confidence intervals based on "
     "design-based standard errors. Grey circles are estimates from the first-day 24-hour "
     "recall (single-day) and teal triangles are estimates from the mean of the first- and "
     "second-day recalls (two-day mean) in the same participants (n = 26,601 with a valid "
     "second-day recall). Filled markers "
     "denote design-based q < 0.05 (Benjamini\u2013Hochberg, 12 tests) and open markers denote "
     "non-significant contrasts; dietary fibre was FDR-significant with both single-day and "
     "two-day intake, vitamin B12 with single-day intake only, and all other two-day "
     "estimates were non-significant. Nutrients are ordered by the single-day estimate."),
]