#!/usr/bin/env python3
"""核对 submission/manuscript_JAD.docx 与 完整论文草稿.md 内容一致性。

方法：提取 docx 全部段落+表格文本，归一化（unicode 破折号/引号/空白/markdown 标记），
逐行核对 md 正文（标题/摘要/各节/表格单元格/16条参考文献）是否都能在 docx 中找到。
输出：PASS/FAIL 清单 + 不一致明细。
"""
import os, re, unicodedata
from docx import Document

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD = os.path.join(ROOT, "完整论文草稿.md")
DOCX = os.path.join(ROOT, "submission", "manuscript_JAD.docx")

def norm(s):
    s = unicodedata.normalize("NFKC", s)
    for a, b in [("−","-"),("–","-"),("—","-"),("’","'"),("‘","'"),
                 ("“",'"'),("”",'"'),("≈","~"),("×","x"),("≥",">="),("≤","<=")]:
        s = s.replace(a, b)
    s = re.sub(r"\*\*|\*|`|^#+\s*", "", s)
    s = re.sub(r"^\s*-\s+", "", s)                      # md  bullet 前缀
    s = re.sub(r"\((\d+(?:\s*[,,-]\s*\d+)*)\)", r"[\1]", s)  # (1)/(2-4) -> [1]/[2-4]
    s = re.sub(r"\s*-\s*", "-", s)                      # 破折号两侧空格
    s = re.sub(r"\s+", " ", s)
    return s.strip().lower()

doc = Document(DOCX)
parts = [p.text for p in doc.paragraphs]
for t in doc.tables:
    for row in t.rows:
        for c in row.cells:
            parts.append(c.text)
docx_text = norm(" ".join(parts))

with open(MD, encoding="utf-8") as f:
    md_lines = f.read().splitlines()

checks, fails = 0, []
in_refs = False
skip_note = False
for i, ln in enumerate(md_lines, 1):
    raw = ln.strip()
    if not raw or raw == "---":
        continue
    if raw.startswith("### Note on reference numbering"):
        skip_note = True
    if skip_note:
        continue
    if raw.startswith("*Manuscript for submission"):
        continue  # md 装配说明，非正文
    if raw.startswith("## References"):
        in_refs = True
        continue
    if raw.startswith("|"):
        cells = [c.strip() for c in raw.strip("|").split("|")]
        if all(re.fullmatch(r"[-: ]+", c) for c in cells):
            continue  # 表格分隔行
        for c in cells:
            c2 = norm(c)
            if not c2:
                continue
            checks += 1
            if c2 not in docx_text:
                fails.append((i, "TABLE CELL", c))
        continue
    txt = norm(raw)
    if not txt:
        continue
    checks += 1
    if txt not in docx_text:
        # 长段落：拆句核对，定位差异句
        sents = [s.strip() for s in re.split(r"(?<=[.!?]) ", raw) if len(s.strip()) > 25]
        bad = [s for s in sents if norm(s) not in docx_text]
        if bad:
            fails.append((i, "REF" if in_refs else "TEXT", bad[0][:160]))
        else:
            fails.append((i, "TEXT(整行未匹配但逐句通过)", raw[:100]))

print(f"checked items: {checks}")
print(f"mismatches: {len(fails)}")
for ln, kind, snippet in fails[:40]:
    print(f"  L{ln} [{kind}] {snippet}")
    probe = norm(snippet)[:40]
    pos = docx_text.find(probe)
    if pos >= 0:
        print(f"      docx上下文: ...{docx_text[max(0,pos-20):pos+180]}...")
    else:
        # 用更短探针定位
        p2 = docx_text.find(probe[:18])
        if p2 >= 0:
            print(f"      docx上下文(短探针): ...{docx_text[max(0,p2-20):p2+180]}...")
        else:
            print(f"      docx中未找到开头片段: {probe[:40]}")

# 摘要词数
abs_start = docx_text.find("background:")
abs_end = docx_text.find("keywords:")
if abs_start >= 0 and abs_end > abs_start:
    wc = len(docx_text[abs_start:abs_end].split())
    print(f"docx abstract word count (Background..before Keywords): {wc}")
print("DONE")