#!/usr/bin/env python3
"""投稿图 SVG -> 300 dpi TIF（Elsevier 要求）。

- 印刷宽度按 Elsevier 双栏全宽 190 mm 设定
- 渲染 dpi=300，TIFF 元数据写入 dpi=(300,300)，LZW 无损压缩
- 生成后重新打开 TIF 实测像素尺寸与 dpi 标签，换算物理印刷尺寸核验
- 同时输出 PNG 预览（results/figures/，供肉眼检查，非投稿件）
"""
import os
from svglib.svglib import svg2rlg
from reportlab.graphics import renderPM
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUB = os.path.join(ROOT, "submission")
PREV = os.path.join(ROOT, "results", "figures")

FIGS = [
    "Figure1_dimension_differential",
    "Figure2_SHAP_importance",
    "FigureS1_sensitivity_2day",
]

WIDTH_MM = 190.0          # Elsevier full-width
DPI = 300
MM_PER_INCH = 25.4
target_pt = WIDTH_MM / MM_PER_INCH * 72.0

for name in FIGS:
    svg_path = os.path.join(SUB, name + ".svg")
    tif_path = os.path.join(SUB, name + ".tif")
    png_path = os.path.join(PREV, name + "_preview.png")

    drawing = svg2rlg(svg_path)
    if drawing is None or drawing.width <= 0:
        raise RuntimeError(f"svg2rlg failed: {svg_path}")
    s = target_pt / drawing.width
    drawing.scale(s, s)
    drawing.width *= s
    drawing.height *= s

    img = renderPM.drawToPIL(drawing, dpi=DPI, bg=0xFFFFFF)
    img = img.convert("RGB")
    img.save(tif_path, format="TIFF", dpi=(DPI, DPI), compression="tiff_lzw")
    img.save(png_path, format="PNG")

    # ---- 实测核验：重新打开 TIF 读取元数据 ----
    with Image.open(tif_path) as chk:
        w, h = chk.size
        dpi = chk.info.get("dpi")
        w_mm = w / DPI * MM_PER_INCH
        h_mm = h / DPI * MM_PER_INCH
        ok = (abs(dpi[0] - DPI) < 0.01 and abs(dpi[1] - DPI) < 0.01)
        print(f"{name}.tif  pixels={w}x{h}  dpi_tag={dpi}  "
              f"print_size={w_mm:.1f}x{h_mm:.1f}mm  "
              f"bytes={os.path.getsize(tif_path):,}  VERIFIED={ok}")
print("DONE")