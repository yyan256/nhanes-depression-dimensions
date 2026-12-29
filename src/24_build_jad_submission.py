# -*- coding: utf-8 -*-
"""生成 JAD 投稿全套 docx 到 Journal of Affective Disorders 文件夹。
输出：
  01_Manuscript_JAD.docx（含标题页/摘要/正文/声明/参考文献/表/图题）
  02_Title_Page.docx  03_Highlights.docx  04_Cover_Letter.docx
  05_Declarations.docx  06_Supplementary_Material.docx（含 STROBE 清单）
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jad_manuscript_text as T
import pandas as pd
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAB = os.path.join(ROOT, "results", "tables")
OUT = r"D:\豆包资料迁移\20261225\生物模型生物制药\Journal of Affective Disorders"
os.makedirs(OUT, exist_ok=True)

FONT = "Times New Roman"


def new_doc(line_spacing=2.0):
    doc = Document()
    for s in doc.sections:
        s.top_margin = s.bottom_margin = Cm(2.54)
        s.left_margin = s.right_margin = Cm(2.54)
    st = doc.styles["Normal"]
    st.font.name = FONT
    st.font.size = Pt(12)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "SimSun")
    pf = st.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.DOUBLE if line_spacing >= 2 else WD_LINE_SPACING.SINGLE
    pf.space_after = Pt(0)
    pf.space_before = Pt(0)
    return doc


def add_line_numbers(doc):
    """Insert continuous line numbering (every line, restart continuous) into every section."""
    for sec in doc.sections:
        sectPr = sec._sectPr
        for old in sectPr.findall(qn("w:lnNumType")):
            sectPr.remove(old)
        ln = OxmlElement("w:lnNumType")
        ln.set(qn("w:countBy"), "1")
        ln.set(qn("w:restart"), "continuous")
        ln.set(qn("w:distance"), "360")
        anchor = None
        for tag in ("w:cols", "w:formProt", "w:vAlign", "w:noEndnote", "w:titlePg",
                    "w:textDirection", "w:bidi", "w:rtlGutter", "w:docGrid"):
            anchor = sectPr.find(qn(tag))
            if anchor is not None:
                break
        if anchor is not None:
            anchor.addprevious(ln)
        else:
            sectPr.append(ln)


def add_page_number(doc):
    footer = doc.sections[0].footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    for el, attr in [("w:fldChar", "begin"), ("w:instrText", "PAGE"), ("w:fldChar", "end")]:
        e = OxmlElement(el)
        if el == "w:fldChar":
            e.set(qn("w:fldCharType"), attr)
        else:
            e.set(qn("xml:space"), "preserve")
            e.text = " PAGE "
        run._r.append(e)


def para(doc, text="", bold=False, italic=False, size=12, align=None, space_after=0,
         line_spacing=None, indent_first=None, hanging=None, keep_with_next=False):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    pf = p.paragraph_format
    if line_spacing is not None:
        pf.line_spacing = line_spacing
    pf.space_after = Pt(space_after)
    if indent_first is not None:
        pf.first_line_indent = Cm(indent_first)
    if hanging is not None:
        pf.left_indent = Cm(hanging)
        pf.first_line_indent = Cm(-hanging)
    if keep_with_next:
        pf.keep_with_next = True
    if text:
        r = p.add_run(text)
        r.bold = bold
        r.italic = italic
        r.font.size = Pt(size)
        r.font.name = FONT
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "SimSun")
    return p


def lead_para(doc, lead, text, size=12):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 2.0
    r = p.add_run(lead + " ")
    r.bold = True
    r.font.size = Pt(size)
    r.font.name = FONT
    r2 = p.add_run(text)
    r2.font.size = Pt(size)
    r2.font.name = FONT
    return p


def heading(doc, text, level):
    size = {1: 13, 2: 12, 3: 12}[level]
    p = para(doc, text, bold=True, size=size, align=None, space_after=2,
             line_spacing=2.0, keep_with_next=True)
    return p


def set_three_line(table):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge, sz in [("top", 12), ("bottom", 12)]:
        el = OxmlElement("w:%s" % edge)
        el.set(qn("w:val"), "single"); el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0"); el.set(qn("w:color"), "000000")
        borders.append(el)
    for edge in ["left", "right", "insideH", "insideV"]:
        el = OxmlElement("w:%s" % edge)
        el.set(qn("w:val"), "none"); el.set(qn("w:sz"), "0")
        el.set(qn("w:space"), "0"); el.set(qn("w:color"), "auto")
        borders.append(el)
    tblPr.append(borders)


def cell_bottom_border(cell):
    tcPr = cell._tc.get_or_add_tcPr()
    b = OxmlElement("w:tcBorders")
    el = OxmlElement("w:bottom")
    el.set(qn("w:val"), "single"); el.set(qn("w:sz"), "6")
    el.set(qn("w:space"), "0"); el.set(qn("w:color"), "000000")
    b.append(el)
    tcPr.append(b)


def add_three_line_table(doc, header, rows, widths_cm, font_size=9.5, bold_last=None):
    table = doc.add_table(rows=1 + len(rows), cols=len(header))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    # header
    for j, h in enumerate(header):
        cell = table.cell(0, j)
        cell.width = Cm(widths_cm[j])
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j > 0 else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.space_before = Pt(2)
        r = p.add_run(h); r.bold = True; r.font.size = Pt(font_size); r.font.name = FONT
        cell_bottom_border(cell)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = table.cell(i + 1, j)
            cell.width = Cm(widths_cm[j])
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j > 0 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.space_before = Pt(1)
            r = p.add_run(str(val).replace("Dietary fiber", "Dietary fibre").replace("dietary fiber", "dietary fibre")); r.font.size = Pt(font_size); r.font.name = FONT
            if bold_last is not None and j == bold_last and str(val).endswith("\u00b9"):
                r.bold = True
    set_three_line(table)
    return table


def keep_body_blocks():
    blocks = []
    for kind, text in T.BODY:
        if kind == "h1" and text.strip() == "Declarations":
            break
        blocks.append((kind, text))
    return blocks


def count_words(text):
    import re
    return len(re.findall(r"[A-Za-z0-9\u2019'\-]+", text))


def build_manuscript():
    doc = new_doc(2.0)
    add_page_number(doc)
    add_line_numbers(doc)
    # --- title page (first page of manuscript) ---
    para(doc, T.TITLE, bold=True, size=15, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10,
         line_spacing=1.5)
    para(doc, "Yan Yan a,*, Wenbin Song a, Jiamin Deng a", size=12,
         align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.5, space_after=6)
    para(doc, "a School of Health Care Technology, Dalian Neusoft University of Information, "
              "No. 8 Software Park Road, Ganjingzi District, Dalian 116031, China",
         size=11, align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.5, space_after=6)
    para(doc, "* Corresponding author at: Department of Health Service and Management, School "
              "of Health Care Technology, Dalian Neusoft University of Information, No. 8 "
              "Software Park Road, Ganjingzi District, Dalian 116031, China. "
              "E-mail: yanyan@neusoft.edu.cn.. "
              "ORCID: 0009-0000-3973-9513", size=10.5,
         align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.5, space_after=2)
    doc.add_page_break()

    # --- abstract ---
    para(doc, "Abstract", bold=True, size=13, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4)
    for lab, txt in T.ABSTRACT:
        lead_para(doc, lab + ":", txt)
    para(doc, "")
    lead_para(doc, "Keywords:", "; ".join(T.KEYWORDS))
    doc.add_page_break()

    # --- body ---
    for kind, text in keep_body_blocks():
        if kind == "p":
            para(doc, text, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=2.0, indent_first=None)
        elif kind == "h1":
            heading(doc, text, 1)
        elif kind == "h2":
            heading(doc, text, 2)
        elif kind == "h3":
            heading(doc, text, 3)

    # --- declarations ---
    doc.add_page_break()
    para(doc, "Declarations", bold=True, size=13, space_after=4)
    for kind, text in T.DECLARATIONS:
        if kind == "h1":
            heading(doc, text, 2)
        else:
            para(doc, text, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=2.0)

    # --- references ---
    para(doc, "References", bold=True, size=13, space_after=4)
    for ref in T.REFERENCES:
        para(doc, ref, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=2.0, hanging=0.75)

    # --- tables ---
    doc.add_page_break()
    para(doc, "Tables", bold=True, size=13, space_after=6)
    for tbl in (T.TABLE1, T.TABLE2):
        para(doc, tbl["caption"], bold=True, size=10.5, space_after=4, line_spacing=1.15)
        add_three_line_table(doc, tbl["header"], tbl["rows"], tbl["widths"],
                             font_size=9.5 if tbl is T.TABLE1 else 8.5, bold_last=4)
        para(doc, tbl["note"], size=9, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
             line_spacing=1.0, space_after=14)

    # --- figure captions ---
    para(doc, "Figure captions", bold=True, size=13, space_after=6)
    for cap in T.FIGURE_CAPTIONS:
        para(doc, cap, size=11, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=1.5,
             space_after=10)

    path = os.path.join(OUT, "01_Manuscript_JAD.docx")
    doc.save(path)
    body_words = sum(count_words(t) for k, t in keep_body_blocks() if k == "p")
    abs_words = sum(count_words(t) for _, t in T.ABSTRACT)
    return path, body_words, abs_words


def build_title_page():
    doc = new_doc(1.5)
    para(doc, "Title page", bold=True, size=14, space_after=12)
    para(doc, "Title: " + T.TITLE, size=12, space_after=10)
    para(doc, "Running title: " + T.RUNNING_TITLE, size=12, space_after=10)
    para(doc, "Authors: Yan Yan a,*, Wenbin Song a, Jiamin Deng a", space_after=4)
    para(doc, "Affiliation: a School of Health Care Technology, Dalian Neusoft University of "
              "Information, No. 8 Software Park Road, Ganjingzi District, Dalian 116031, China",
         space_after=10)
    para(doc, "Corresponding author: Yan Yan", bold=True, space_after=2)
    para(doc, "Department of Health Service and Management, School of Health Care Technology, "
              "Dalian Neusoft University of Information, No. 8 Software Park Road, Ganjingzi "
              "District, Dalian 116031, China", space_after=2)
    para(doc, "E-mail: yanyan@neusoft.edu.cn", space_after=2)
    para(doc, "ORCID: 0009-0000-3973-9513", space_after=10)
    para(doc, "Keywords: " + "; ".join(T.KEYWORDS), space_after=10)
    para(doc, "Funding: Liaoning Provincial Education Science Research Base Special Project "
              "(JG26JDA03).", space_after=10)
    para(doc, "CRediT: Yan Yan - Conceptualization, Methodology, Software, Formal analysis, "
              "Data curation, Visualization, Writing - original draft, Funding acquisition, "
              "Supervision; Wenbin Song - Validation, Investigation, Writing - review & "
              "editing; Jiamin Deng - Validation, Writing - review & editing.",
         space_after=10)
    para(doc, "Declarations of interest: none. Acknowledgements are provided in the "
              "Declarations section of the manuscript (not on this title page).", space_after=10)
    path = os.path.join(OUT, "02_Title_Page.docx")
    doc.save(path)
    return path


HIGHLIGHTS = [
    "Dietary fibre was preferentially linked to somatic vs cognitive-affective symptoms.",
    "Fibre remained FDR-significant with two-day dietary recalls (q = 0.012).",
    "Vitamin B12 was associated with the somatic dimension only (q = 0.037).",
    "Design-based variance reduced FDR-significant nutrients from six to two.",
    "Total-score analyses may conceal dimension-specific nutritional signals.",
]


def build_highlights():
    assert len(HIGHLIGHTS) == 5 and all(len(h) <= 85 for h in HIGHLIGHTS), [len(h) for h in HIGHLIGHTS]
    doc = new_doc(1.5)
    para(doc, "Highlights", bold=True, size=14, space_after=10)
    for h in HIGHLIGHTS:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(6)
        r = p.add_run(h); r.font.size = Pt(12); r.font.name = FONT
    path = os.path.join(OUT, "03_Highlights.docx")
    doc.save(path)
    return path


COVER = """Dear Editor-in-Chief,

We are pleased to submit our original research article, "Differential associations of dietary nutrient intake with somatic versus cognitive-affective depression dimensions: a within-person dimension contrast and interpretable machine learning analysis in NHANES 2007-2018", for consideration for publication in the Journal of Affective Disorders.

Depressive symptoms are heterogeneous, and the somatic and cognitive-affective dimensions of the PHQ-9 may have partly distinct biological correlates. Yet nutritional epidemiology has almost exclusively modelled the PHQ-9 total score, which can conceal dimension-specific signals. Using six cycles of NHANES (2007-2018; N = 30,361 adults) and design-based variance estimation that accounts for the complex survey design (90 strata, 184 primary sampling units), we tested the association of 12 energy-adjusted dietary nutrients with a within-person dimension contrast between the cognitive-affective and somatic dimensions, examined directional consistency across independent survey periods, and triangulated the findings with interpretable machine learning (permutation importance and XGBoost/SHAP). With design-based inference and Benjamini-Hochberg correction, dietary fibre showed a small but robust somatic-leaning differential association (single-day q = 0.025; two-day q = 0.012 in 26,601 participants with a valid second-day recall), was directionally consistent across survey periods, and survived exclusion of extreme energy intake, unweighted estimation and permutation testing; vitamin B12 was associated with the somatic dimension only (q = 0.037) but attenuated with two-day recalls (q = 0.43), and magnesium showed a consistent but borderline gradient (single-day p = 0.051, q = 0.10; two-day p = 0.017, q = 0.10). Under model-based standard errors six nutrients would have been FDR-significant; design-based inference reduced this number to two. No nutrient was nominally significant in both independent survey periods, so we describe the findings as directionally consistent rather than externally validated.

We believe this work fits the Journal's scope because it is a methodologically rigorous study of the depressed population and has direct implications for the assessment of depressive symptom dimensions in nutritional psychiatry. The study is reported in accordance with STROBE, was not prospectively registered (secondary analysis of publicly available de-identified data; the theoretical framework and hypotheses are stated a priori), and all analyses conducted, including those not supportive of our hypotheses, are reported.

This manuscript is original, has not been published previously and is not under consideration elsewhere. All authors have read and approved the submitted version and declare no competing interests. The study used publicly available, de-identified NHANES data and was exempt from additional ethical review; NHANES was approved by the NCHS Research Ethics Review Board.

All authors declare no conflicts of interest. This work was supported by the Liaoning Provincial Education Science Research Base Special Project (JG26JDA03). The funder had no role in the design, analysis, interpretation or the decision to submit.

Thank you for considering our manuscript.

Sincerely,
Yan Yan (on behalf of all authors)
Department of Health Service and Management, School of Health Care Technology,
Dalian Neusoft University of Information, Dalian 116031, China
E-mail: yanyan@neusoft.edu.cn;
ORCID: 0009-0000-3973-9513"""


def build_cover_letter():
    doc = new_doc(1.25)
    for line in COVER.split("\n"):
        para(doc, line, size=11.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=1.25,
             space_after=6)
    path = os.path.join(OUT, "04_Cover_Letter.docx")
    doc.save(path)
    return path


def build_declarations():
    doc = new_doc(1.5)
    para(doc, "Declarations (manuscript section)", bold=True, size=14, space_after=10)
    blocks = list(T.DECLARATIONS)
    extra = [
        ("h1", "Ethics statement"),
        ("p", "NHANES protocols were approved by the National Center for Health Statistics "
              "Research Ethics Review Board and all participants provided written informed "
              "consent. This secondary analysis used de-identified public-use data only and "
              "was therefore exempt from additional ethical review."),
        ("h1", "Protocol / registration"),
        ("p", "This is a secondary analysis of publicly available, de-identified NHANES data "
              "and was not prospectively registered. The theoretical framework and hypotheses "
              "(H1-H2) were specified a priori and are stated in Section 1 (Introduction); all "
              "analyses conducted, including those not supportive of the hypotheses, are "
              "reported."),
    ]
    for kind, text in blocks + extra:
        if kind == "h1":
            heading(doc, text, 2)
        else:
            para(doc, text, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=1.5)
    path = os.path.join(OUT, "05_Declarations.docx")
    doc.save(path)
    return path


def fmt_p(p):
    try:
        p = float(p)
    except Exception:
        return str(p)
    if p < 0.001:
        return "<0.001"
    return ("%.3g" % p) if p < 0.01 else ("%.3f" % p)


def build_supplementary():
    doc = new_doc(1.5)
    para(doc, "Supplementary Material", bold=True, size=15, space_after=6)
    para(doc, T.TITLE, size=12, italic=True, space_after=12)
    para(doc, "This file contains Supplementary Tables S1-S6 and the STROBE checklist. "
              "All tables are based on the same analytic sample (NHANES 2007-2018, N = 30,361) "
              "unless stated otherwise. Primary inference is design-based (Taylor "
              "linearisation with 90 strata and 184 primary sampling units; t distribution "
              "with 94 degrees of freedom); Supplementary Table S6 contrasts design-based and "
              "model-based standard errors.", size=11, space_after=10)

    # ---- S1 baseline ----
    b = pd.read_csv(os.path.join(TAB, "table1_baseline.csv"))
    para(doc, "Supplementary Table S1. Characteristics of participants across tertiles of the "
              "somatic PHQ-9 subscore (T1-T3).", bold=True, size=11, space_after=4)
    rows = []
    for _, r in b.iterrows():
        rows.append([str(r.iloc[0]), "%.2f" % r.iloc[1], "%.2f" % r.iloc[2], "%.2f" % r.iloc[3]])
    add_three_line_table(doc, ["Characteristic", "T1 (low)", "T2 (middle)", "T3 (high)"],
                         rows, [4.5, 3.8, 3.8, 3.8], font_size=9.5)
    para(doc, "Values are unweighted means unless otherwise indicated; 'female %' is the "
              "percentage of women. T1 = somatic subscore 0; T2 = 1-2; T3 = 3-9. "
              "N = 11,603, 10,331 and 8,427, respectively.", size=9, line_spacing=1.0,
         space_after=12)

    # ---- S2 directional replication (design-based) ----
    ev = pd.read_csv(os.path.join(TAB, "jad_rev_design_variance_secondary.csv"))
    para(doc, "Supplementary Table S2. Directional consistency of the dimension-differential "
              "contrast across independent survey periods: discovery (2007-2012, n = 15,527) vs. "
              "validation (2013-2018, n = 14,834). p values are design-based.", bold=True,
         size=11, space_after=4)
    rows = []
    for _, r in ev.iterrows():
        rows.append([str(r.nutrient), "%+.3g" % r.beta_disc_design, fmt_p(r.p_disc_design),
                     "%+.3g" % r.beta_val_design, fmt_p(r.p_val_design),
                     "Yes" if bool(r.same_sign_design) else "No",
                     "Yes" if bool(r.both_sig_design) else "No"])
    add_three_line_table(doc, ["Nutrient", "beta_diff discovery", "p discovery",
                               "beta_diff validation", "p validation", "Same sign", "Both p<0.05"],
                         rows, [2.7, 2.3, 1.9, 2.3, 1.9, 1.7, 1.9], font_size=8.5)
    para(doc, "beta_diff = cognitive minus somatic standardised difference per unit nutrient "
              "density (per 1,000 kcal). p values are design-based (Taylor linearisation, 90 "
              "strata, 184 PSUs, 94 df). Same sign = beta_diff has the same sign in both "
              "periods. Both p<0.05 = nominal significance in both periods; no nutrient met "
              "this criterion.", size=9, line_spacing=1.0, space_after=12)

    # ---- S3 triangulation ----
    shap = pd.read_csv(os.path.join(TAB, "shap_importance.csv")).set_index("nutrient")
    pint = pd.read_csv(os.path.join(TAB, "permutation_importance.csv")).set_index("feature")
    dd = pd.read_csv(os.path.join(TAB, "jad_rev_design_variance.csv")).set_index("nutrient")
    name_map = {"VC": "Vitamin C", "VD": "Vitamin D", "ZINC": "Zinc", "MAGN": "Magnesium",
                "CALC": "Calcium", "IRON": "Iron", "VB12": "Vitamin B12", "VB6": "Vitamin B6",
                "FIBE": "Dietary fibre", "POTA": "Potassium", "SODI": "Sodium",
                "ATOC": "Vitamin E"}
    para(doc, "Supplementary Table S3. Triangulation of dimension-specific attribution across "
              "the weighted linear contrast (design-based q_diff), ridge permutation importance "
              "and tree-based SHAP importance.", bold=True, size=11, space_after=4)
    code_map = {"Dietary fiber": "FIBE", "Vitamin B12": "VB12", "Sodium": "SODI",
                "Potassium": "POTA", "Vitamin C": "VC", "Magnesium": "MAGN",
                "Calcium": "CALC", "Zinc": "ZINC", "Alpha-tocopherol": "ATOC",
                "Vitamin B6": "VB6", "Vitamin D": "VD", "Iron": "IRON"}
    disp_map = {"FIBE": "Dietary fibre", "ATOC": "Vitamin E"}
    rows = []
    for k in dd.index:
        code = code_map.get(k, k)
        q = dd.loc[k, "q_design"]
        pi = float(pint.loc[code, "imp_somatic"] - pint.loc[code, "imp_cognitive"])
        sd = float(shap.loc[code, "delta_som_minus_cog"])
        rows.append([disp_map.get(code, name_map[code]), "%.4f" % q,
                     "FDR<0.05" if q < 0.05 else "n.s.",
                     "%+.5f" % pi, "%+.4f" % sd,
                     "%+.3f" % float(shap.loc[code, "direction_somatic"]),
                     "%+.3f" % float(shap.loc[code, "direction_cognitive"])])
    rows.sort(key=lambda x: {"FDR<0.05": 0, "n.s.": 1}[x[2]])
    add_three_line_table(doc, ["Nutrient", "q_diff (linear, design)", "Linear contrast",
                               "Permutation diff (som-cog)", "SHAP diff (som-cog)",
                               "SHAP direction somatic", "SHAP direction cognitive"],
                         rows, [2.5, 1.9, 1.7, 2.2, 2.0, 1.9, 2.0], font_size=8.5)
    para(doc, "Positive values indicate greater attribution to the somatic dimension. "
              "q_diff = Benjamini-Hochberg q for beta_diff from the design-based test "
              "(12 nutrients). Permutation diff = permutation importance for the somatic model "
              "minus the cognitive-affective model. SHAP diff = mean |SHAP| somatic minus "
              "cognitive. SHAP direction = correlation between nutrient density and its SHAP "
              "value (negative = higher intake predicts lower symptoms). All machine-learning "
              "and permutation indices are descriptive and were not multiplicity-adjusted.", size=9,
         line_spacing=1.0, space_after=12)

    # ---- S4 subgroup ----
    sg1 = pd.read_csv(os.path.join(TAB, "jad_rev_subgroup.csv"))
    sg2 = pd.read_csv(os.path.join(TAB, "subgroup_results.csv"))
    para(doc, "Supplementary Table S4. Exploratory subgroup analyses of beta_diff by sex, age "
              "group and BMI category (no interaction tests; no multiplicity adjustment).",
         bold=True, size=11, space_after=4)
    rows = []
    for _, r in sg1.iterrows():
        rows.append([str(r.nutrient), str(r.subgroup), "%.5g" % r.beta_diff, fmt_p(r.p),
                     "{:,}".format(int(r.n))])
    zh = {"钾": "Potassium", "维生素C": "Vitamin C"}
    for _, r in sg2.iterrows():
        rows.append([zh.get(str(r.nutrient), str(r.nutrient)), str(r.subgroup).replace(" ", ""),
                     "%.5g" % r.beta_diff, fmt_p(r.p), "{:,}".format(int(r.n))])
    add_three_line_table(doc, ["Nutrient", "Subgroup", "beta_diff", "p", "n"], rows,
                         [2.6, 3.6, 2.8, 2.2, 2.0], font_size=8.5)
    para(doc, "Subgroup categories: sex (men, women), age (18-44, 45-64, >=65 years), BMI "
              "(<25, 25-30, >=30 kg/m2). Estimates are survey-weighted and are descriptive.",
         size=9, line_spacing=1.0, space_after=12)

    # ---- S5 RCS ----
    rcs = pd.read_csv(os.path.join(TAB, "rcs_summary.csv"))
    para(doc, "Supplementary Table S5. Restricted cubic spline assessment of non-linearity "
              "(4 knots).", bold=True, size=11, space_after=4)
    rows = [[str(r.nutrient), str(r.outcome), "%.4f" % r.nonlinearity_dR2] for _, r in rcs.iterrows()]
    add_three_line_table(doc, ["Nutrient", "Outcome", "Incremental R2 (non-linear term)"],
                         rows, [3.4, 3.4, 5.4], font_size=8.5)
    para(doc, "Non-linearity p-values: dietary fibre 0.244; vitamin C and potassium both "
              "incremental R2 < 0.001; magnesium p = 0.020 with incremental R2 = 0.0002. "
              "Spline models used model-based standard errors and are descriptive; not "
              "multiplicity-adjusted.", size=9, line_spacing=1.0, space_after=12)

    # ---- S6 design-based vs model-based variance ----
    dv = pd.read_csv(os.path.join(TAB, "jad_rev_design_variance.csv"))
    para(doc, "Supplementary Table S6. Comparison of model-based and design-based (Taylor "
              "linearisation) standard errors, design effects and FDR q values for the "
              "dimension-differential contrast (beta_diff) of 12 nutrients.", bold=True,
         size=11, space_after=4)
    rows = []
    for _, r in dv.iterrows():
        rows.append([str(r.nutrient), "%+.3g" % r.beta_diff,
                     "%.3g" % r.se_model, "%.3g" % r.se_design, "%.2f" % r.deff,
                     fmt_p(r.p_model), fmt_p(r.p_design),
                     "%.4f" % r.q_model + ("\u00b9" if r.q_model < 0.05 else ""),
                     "%.4f" % r.q_design + ("\u00b9" if r.q_design < 0.05 else "")])
    add_three_line_table(doc, ["Nutrient", "beta_diff", "SE model", "SE design", "DEFF",
                               "p model", "p design", "q model", "q design"],
                         rows, [2.6, 1.4, 1.4, 1.4, 1.1, 1.6, 1.6, 1.7, 1.7], font_size=8.5,
                         bold_last=8)
    para(doc, "SE model = model-based standard error from the survey-weighted linear model; "
              "SE design = design-based standard error from Taylor linearisation with 90 "
              "strata and 184 primary sampling units (t distribution, 94 df); DEFF = design "
              "effect (design-based divided by model-based variance). p and q values are "
              "two-sided test p values and Benjamini-Hochberg q values across 12 nutrients. "
              "Model-based results were the prespecified original analysis and are shown for "
              "comparison; primary inference in the manuscript is design-based. \u00b9 q < 0.05.",
         size=9, line_spacing=1.0, space_after=12)

    # ---- STROBE checklist ----
    doc.add_page_break()
    para(doc, "STROBE Checklist (cross-sectional studies)", bold=True, size=13, space_after=4)
    para(doc, "Completed checklist for the manuscript. Section numbers refer to the "
              "manuscript text.", size=10, space_after=6)
    strobe = [
        ("1a", "Indicate the study's design with a commonly used term in the title or the abstract",
         "Title; Abstract (Methods): 'cross-sectional' / 'NHANES 2007-2018'"),
        ("1b", "Provide in the abstract an informative and balanced summary",
         "Abstract (structured: Background, Methods, Results, Conclusions)"),
        ("2", "Explain the scientific background and rationale", "Section 1, paragraphs 1-2"),
        ("3", "State specific objectives, including any prespecified hypotheses",
         "Section 1, paragraph 3 (H1-H2)"),
        ("4", "Present key elements of study design early", "Section 2.1"),
        ("5", "Describe the setting, locations, and relevant dates",
         "Section 2.1 (NHANES 2007-2018; United States)"),
        ("6", "Provide the eligibility criteria, sources and methods of selection",
         "Section 2.1 (inclusion criteria; final N = 30,361)"),
        ("7", "Clearly define all outcomes, exposures, predictors, confounders and effect modifiers",
         "Sections 2.2-2.5 (PHQ-9 dimensions, 12 energy-adjusted nutrients, covariates, subgroups)"),
        ("8", "For each variable of interest, give sources of data and methods of assessment",
         "Sections 2.2-2.4 (PHQ-9; 24-hour recall DR1TOT/DR2TOT; NCHS covariates)"),
        ("9", "Describe efforts to address potential sources of bias",
         "Sections 2.5.2-2.5.5 (within-person dimension contrast, negative control, energy adjustment)"),
        ("10", "Explain how the study size was arrived at", "Section 2.1 (all eligible participants)"),
        ("11", "Explain how quantitative variables were handled; describe subgroups",
         "Sections 2.2-2.5.5 (z-scores, density per 1,000 kcal, splines, subgroups)"),
        ("12a", "Describe all statistical methods, including those used to control for confounding",
         "Sections 2.5.1-2.5.6"),
        ("12b", "Describe any methods used to examine subgroups and interactions",
         "Section 2.5.5 (exploratory, no interaction tests)"),
        ("12c", "Explain how missing data were addressed",
         "Sections 2.2, 2.4 (item-level rescaling; median imputation with indicators)"),
        ("12d", "If applicable, describe sampling strategy and weighting",
         "Sections 2.1, 2.5.1 (WTDRD1; two-day analyses WTDR2D, n = 26,601; Taylor linearisation, 90 strata, 184 PSUs, 94 df)"),
        ("12e", "Describe any sensitivity analyses", "Section 2.5.5"),
        ("13", "Report numbers of individuals at each stage of the study",
         "Section 2.1 (final analytic sample N = 30,361; 15,527 / 14,834 by period)"),
        ("14a", "Give characteristics of study participants and information on exposures",
         "Section 3.1; Supplementary Table S1"),
        ("14b", "Indicate the number of participants with missing data for each variable",
         "Section 2.4 (median imputation with missingness indicators)"),
        ("15", "Report numbers of outcome events or summary measures",
         "Section 3.1 (mean +/- SD subscores; 8.4% PHQ-9 >= 10)"),
        ("16a", "Give unadjusted estimates and, if applicable, confounder-adjusted estimates",
         "Section 3.2; Table 1 (adjusted); Table 2 (unweighted sensitivity)"),
        ("16b", "Report category boundaries", "Sections 2.5.5 (BMI, age categories)"),
        ("16c", "If relevant, consider translating estimates into meaningful measures",
         "Section 3.2 (beta_diff per SD; SD per SD units)"),
        ("17", "Report other analyses done", "Sections 3.3-3.7; Supplementary Tables S2-S6"),
        ("18", "Summarise key results with reference to study objectives", "Section 4.1"),
        ("19", "Discuss limitations of the study", "Section 4.4"),
        ("20", "Give a cautious overall interpretation", "Sections 4.2-4.3, 4.5"),
        ("21", "Discuss the generalisability (external validity)", "Section 4.4"),
        ("22", "Give the source of funding and the role of the funders",
         "Declarations (Funding); Title page"),
    ]
    add_three_line_table(doc, ["Item", "STROBE recommendation", "Reported in"],
                         [[a, b, c] for a, b, c in strobe], [1.2, 7.2, 7.4], font_size=8.5)
    path = os.path.join(OUT, "06_Supplementary_Material.docx")
    doc.save(path)
    return path


if __name__ == "__main__":
    # widths for tables (cm)
    T.TABLE1["widths"] = [3.2, 2.9, 2.9, 2.6, 1.9, 2.1]
    T.TABLE2["widths"] = [2.2, 1.4, 1.7, 1.5, 1.6, 1.3, 1.6, 1.6, 1.8]
    m, bw, aw = build_manuscript()
    tp = build_title_page()
    hl = build_highlights()
    cl = build_cover_letter()
    dc = build_declarations()
    sp = build_supplementary()
    print("manuscript:", m)
    print("body words:", bw, "| abstract words:", aw)
    for f in (m, tp, hl, cl, dc, sp):
        print(os.path.getsize(f), os.path.basename(f))