"""可编辑电子文本导出：TXT / Markdown / Word(.docx)。

一键预处理 + OCR 分题后，界面里的逐题文本可直接修改，再通过本模块导出为
可继续编辑的 Word 文档（含题号、题干、LaTeX 公式与原题配图）。
"""
from __future__ import annotations

import os
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

FONT_CN = "Microsoft YaHei"


def _set_cn_font(run, name: str = FONT_CN, size: float | None = None,
                 bold: bool | None = None, color: tuple[int, int, int] | None = None):
    run.font.name = name
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = rpr.makeelement(qn("w:rFonts"), {})
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color is not None:
        run.font.color.rgb = RGBColor(*color)


def block_to_text(block: dict) -> str:
    """把 {'number','text','formulas','latex_text'} 转成纯文本段落。"""
    number = str(block.get("number", "") or "").strip()
    head = f"第 {number} 题" if number else "题目"
    lines = [f"【{head}】"]
    body = str(block.get("text", "") or "").strip()
    if body:
        lines.append(body)
    formulas = block.get("formulas") or []
    if isinstance(formulas, str):
        formulas = [s for s in formulas.splitlines() if s.strip()]
    latex = str(block.get("latex_text", "") or "").strip()
    if latex and not formulas:
        formulas = [s for s in latex.splitlines() if s.strip()]
    for f in formulas:
        f = str(f).strip()
        if f:
            lines.append(f"公式：{f}")
    return "\n".join(lines)


def blocks_to_plain_text(blocks: list[dict], title: str = "") -> str:
    parts = []
    if title.strip():
        parts.append(title.strip())
        parts.append("=" * 28)
    for b in blocks:
        parts.append(block_to_text(b))
        parts.append("")
    return "\n".join(parts).rstrip() + "\n"


def blocks_to_markdown(blocks: list[dict], title: str = "") -> str:
    parts = [f"# {title.strip() or '错题整理电子文本'}", ""]
    for i, b in enumerate(blocks, 1):
        number = str(b.get("number", "") or i).strip()
        parts.append(f"## 第 {number} 题")
        body = str(b.get("text", "") or "").strip()
        if body:
            parts.append(body)
            parts.append("")
        formulas = b.get("formulas") or []
        if isinstance(formulas, str):
            formulas = [s for s in formulas.splitlines() if s.strip()]
        latex = str(b.get("latex_text", "") or "").strip()
        if latex and not formulas:
            formulas = [s for s in latex.splitlines() if s.strip()]
        for f in formulas:
            f = str(f).strip()
            if f:
                parts.append(f"> 公式：`{f}`")
                parts.append("")
    return "\n".join(parts).rstrip() + "\n"


def export_txt(blocks: list[dict], out_path: str | Path, title: str = "") -> str:
    Path(out_path).write_text(blocks_to_plain_text(blocks, title), encoding="utf-8-sig")
    return str(out_path)


def export_markdown(blocks: list[dict], out_path: str | Path, title: str = "") -> str:
    Path(out_path).write_text(blocks_to_markdown(blocks, title), encoding="utf-8")
    return str(out_path)


def export_docx(blocks: list[dict], out_path: str | Path, title: str = "错题整理电子文本",
                subtitle: str = "", include_images: bool = True) -> str:
    """导出 Word 文档。每个题目包含题号、可编辑题干、公式与清晰化配图。"""
    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = Inches(0.8)
    sec.right_margin = Inches(0.8)
    sec.top_margin = Inches(0.75)
    sec.bottom_margin = Inches(0.75)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(title or "错题整理电子文本")
    _set_cn_font(r, size=18, bold=True, color=(17, 24, 39))
    if subtitle:
        p2 = doc.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r2 = p2.add_run(subtitle)
        _set_cn_font(r2, size=9.5, color=(107, 114, 128))

    for i, b in enumerate(blocks, 1):
        number = str(b.get("number", "") or i).strip()
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(f"第 {number} 题")
        _set_cn_font(r, size=12, bold=True, color=(29, 78, 216))
        meta = " · ".join([x for x in [b.get("date", ""), b.get("source", ""),
                                       ("错因：" + b["wrong_reason"]) if b.get("wrong_reason") else ""] if x])
        if meta:
            rm = p.add_run("   " + meta)
            _set_cn_font(rm, size=8.5, color=(107, 114, 128))

        body = str(b.get("text", "") or "").strip()
        for line in (body.splitlines() if body else ["（未识别到文字）"]):
            para = doc.add_paragraph()
            para.paragraph_format.line_spacing = 1.35
            para.paragraph_format.space_after = Pt(2)
            rr = para.add_run(line.strip() or " ")
            _set_cn_font(rr, size=10.5, color=(31, 41, 55))

        formulas = b.get("formulas") or []
        if isinstance(formulas, str):
            formulas = [s for s in formulas.splitlines() if s.strip()]
        latex = str(b.get("latex_text", "") or "").strip()
        if latex and not formulas:
            formulas = [s for s in latex.splitlines() if s.strip()]
        for f in formulas:
            f = str(f).strip()
            if not f:
                continue
            para = doc.add_paragraph()
            para.paragraph_format.left_indent = Inches(0.25)
            para.paragraph_format.space_after = Pt(2)
            rr = para.add_run(f"公式：{f}")
            _set_cn_font(rr, size=10.5, color=(29, 78, 216))

        if include_images:
            paths = b.get("image_paths") or ([b["image_path"]] if b.get("image_path") else [])
            for img_path in paths:
                if img_path and os.path.exists(img_path):
                    try:
                        doc.add_picture(img_path, width=Inches(4.8))
                    except Exception:
                        pass

    out_path = str(out_path)
    doc.save(out_path)
    return out_path
