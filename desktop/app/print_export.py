"""打印版生成：A4 / B5，一页一列或一页两列，支持原题配图、题卡信息、作答留白与分页 PNG 导出。

题卡版式参考「错题成册」：题号 + 日期 + 学科 + 来源 + 错因（□概念 □计算 □方法）。
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

from .reflow import format_choices

FONT_NAME = "CuotiCJK"
PAGE_SIZES = {
    "A4": A4,
    "B5": (176 * mm, 250 * mm),   # ISO B5 176×250mm，接近小程序 B5 打印尺寸
    "A3L": (420 * mm, 297 * mm),  # A3 横版 420×297mm（试卷版式：两列 / 三列）
}
REASONS = ("概念", "计算", "方法")


def register_cjk_font() -> str:
    """注册系统中文字体（Windows 优先微软雅黑/黑体/宋体）。"""
    if FONT_NAME in pdfmetrics.getRegisteredFontNames():
        return FONT_NAME
    candidates = [
        (r"C:\Windows\Fonts\msyh.ttc", 0),
        (r"C:\Windows\Fonts\simhei.ttf", 0),
        (r"C:\Windows\Fonts\simsun.ttc", 0),
        ("/System/Library/Fonts/PingFang.ttc", 0),
        ("/usr/share/fonts/truetype/wqy/wqy-microhei.ttc", 0),
    ]
    for path, idx in candidates:
        if os.path.exists(path):
            try:
                pdfmetrics.registerFont(TTFont(FONT_NAME, path, subfontIndex=idx))
                return FONT_NAME
            except Exception:
                try:
                    pdfmetrics.registerFont(TTFont(FONT_NAME, path))
                    return FONT_NAME
                except Exception:
                    continue
    return "Helvetica"


@dataclass
class PrintItem:
    number: str = ""
    text: str = ""
    latex_text: str = ""
    image_path: str = ""
    figure_paths: list[str] = field(default_factory=list)   # 绑定到该题的附图（只打印所选附图）
    blank_lines: int = 2
    date: str = ""
    subject: str = ""
    source: str = ""
    wrong_reason: str = ""


@dataclass
class PrintOptions:
    columns: int = 2
    show_image: bool = True
    show_text: bool = True
    show_blank: bool = True
    title: str = "错题重做练习"
    subtitle: str = ""
    font_size: float = 10.0
    header: bool = True
    footer_page_no: bool = True
    page_size: str = "A4"        # A4 / B5 / A3L（A3 横版）
    show_cards: bool = True       # 题卡头：第N题 / 日期·学科·来源 / 错因勾选
    blank_ruled: bool = True      # 作答留白：True=有线（横线） False=无线（纯空白）
    figure_position: str = "below"  # 附图位置：below=题上图下（先题干后附图） above=图上题下（先附图后题干）
    time_limit: str = ""          # 可选：限时（如 40分钟）


_LAYOUT: dict = {}


def _layout(options: PrintOptions):
    key = (options.columns, options.font_size, options.page_size, options.show_cards, options.header)
    if key in _LAYOUT:
        return _LAYOUT[key]
    font = register_cjk_font()
    page_w, page_h = PAGE_SIZES.get(str(options.page_size).upper(), A4)
    b5 = page_h < 760
    margin = (28.0 if b5 else 36.0)
    gutter = 14.0 if b5 else 16.0
    cols = max(1, min(3, int(options.columns)))   # A3 横版可排 1/2/3 列
    col_w = (page_w - 2 * margin - gutter * (cols - 1)) / cols
    fs = options.font_size if not b5 else max(8.5, options.font_size - 0.5)
    body = ParagraphStyle("cuoti", fontName=font, fontSize=fs, leading=fs * 1.5,
                          textColor=colors.HexColor("#1f2937"), spaceAfter=0)
    num_style = ParagraphStyle("num", fontName=font, fontSize=fs + 0.6, leading=fs * 1.4,
                               textColor=colors.HexColor("#111827"))
    header_h = (62.0 if b5 else 68.0) if options.header else 6.0
    top_y = page_h - margin - header_h
    bottom_y = margin + 18.0
    val = {"page_w": page_w, "page_h": page_h, "margin": margin, "gutter": gutter,
           "cols": cols, "col_w": col_w, "col_h": top_y - bottom_y, "top_y": top_y,
           "bottom_y": bottom_y, "font": font, "body": body, "num": num_style,
           "fs": fs, "b5": b5, "card_h": 32.0 if options.show_cards else 0.0}
    _LAYOUT[key] = val
    return val


def _esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace("\n", "<br/>"))


def _image_size(path: str, max_w: float, max_h: float) -> tuple[float, float] | None:
    try:
        with PILImage.open(path) as im:
            w, h = im.size
        scale = min(max_w / w, max_h / h, 2.0)
        return w * scale, h * scale
    except Exception:
        return None


def _selected_reasons(item: PrintItem) -> set[str]:
    raw = (item.wrong_reason or "").replace(",", " ").replace("，", " ").replace("、", " ")
    return {r for r in REASONS if r in raw}


_LEAD_NUMBER_RE = re.compile(
    r"^\s*(?:第\s*)?\d{1,3}\s*(?:[.．、)）](?!\d)\s*|题\s*[.．、:：]?\s*)")


def _strip_leading_number(text: str) -> str:
    """去掉题面开头自带的题号（如 “3. 已知…” / “第3题 …”）。

    打印时题号由版式统一生成（普通版 “N. ” / 题卡版 “第 N 题”），
    如果重排稿或题干文字开头也带题号，就会出现 “1. 1. …” / “第 1 题 1. …” 的重复题号。
    像 “3.14 是圆周率” 这种小数点开头（点后仍是数字）不会被误删。
    """
    if not text:
        return text
    out = text.lstrip(" \t\r\n")
    m = _LEAD_NUMBER_RE.match(out)
    if not m:
        return text
    rest = out[m.end():].lstrip()
    return rest if rest else text


def _text_html(item: PrintItem, lay: dict | None = None) -> str:
    body = _strip_leading_number((item.text or "").strip())
    if body and lay is not None:
        # 按当前纸张 / 栏宽 / 字号决定：选项一行平分整行，或一选项一行
        fs = float(lay.get("fs") or 10.0)
        units = max(18, int(max(120.0, lay["col_w"] - 16.0) / (fs * 0.5)))
        body = format_choices(body, line_units=units)
    parts = []
    for ln in body.split("\n"):
        e = _esc(ln)
        if re.match(r"^\s*[A-F][.．、:：)）]\s*\S", ln):
            # ReportLab Paragraph 会折叠连续普通空格，选项行用 &nbsp; 保留均分间距
            e = re.sub(r" {2,}", lambda m: "&nbsp;" * len(m.group(0)), e)
        parts.append(e)
    disp = "<br/>".join(parts) if body else ""
    if (item.latex_text or "").strip():
        if disp:
            disp += "<br/>"
        disp += f"<font color='#1d4ed8'>{_esc(item.latex_text.strip())}</font>"
    return disp


def _existing_figures(item: PrintItem) -> list[str]:
    return [p for p in (item.figure_paths or []) if p and os.path.exists(p)]


def _figure_box(item: PrintItem, lay: dict) -> tuple[list[tuple[str, float, float]], float]:
    """计算本题各附图的绘制尺寸（按栏宽等比缩放），返回 ([(path,w,h)], 总高)。"""
    pad = 8.0
    max_w = lay["col_w"] - 2 * pad
    max_h = max(46.0, lay["col_h"] * 0.30)
    out: list[tuple[str, float, float]] = []
    total = 0.0
    for fp in _existing_figures(item):
        sz = _image_size(fp, max_w, max_h)
        if sz and sz[0] > 1 and sz[1] > 1:
            out.append((fp, sz[0], sz[1]))
            total += sz[1] + 4.0
    if out:
        total += 2.0
    return out, total


def _measure_item(item: PrintItem, options: PrintOptions, lay: dict) -> float:
    """估算一道题在栏内占用的高度，用于精确换列/换页。"""
    col_w, col_h = lay["col_w"], lay["col_h"]
    pad = 8.0
    total = 0.0
    if options.show_cards:
        total += lay["card_h"] + 5.0
    elif item.number:
        p = Paragraph(f"<b>{_esc(item.number)}. </b>", lay["num"])
        _, nh = p.wrap(col_w - 2 * pad, 1000)
        total += nh + 2.0
    figs, fig_h = _figure_box(item, lay)
    if options.show_image and figs:
        total += fig_h
    elif options.show_image and item.image_path and os.path.exists(item.image_path):
        sz = _image_size(item.image_path, col_w - 2 * pad, col_h * 0.40)
        if sz:
            total += sz[1] + 6.0
    html = _text_html(item, lay) if options.show_text else ""
    if html:
        p = Paragraph(html, lay["body"])
        _, th = p.wrap(col_w - 2 * pad, 1_000_000)
        total += th + 4.0
    if options.show_blank:
        total += max(0, min(10, int(item.blank_lines))) * 18.0 + 6.0
    return total + 10.0


def _draw_card(c: canvas.Canvas, x: float, y_top: float, item: PrintItem, lay: dict):
    font = lay["font"]
    col_w, card_h = lay["col_w"], lay["card_h"]
    c.saveState()
    c.setFillColor(colors.HexColor("#f8fafc"))
    c.setStrokeColor(colors.HexColor("#e2e8f0"))
    c.setLineWidth(0.6)
    c.roundRect(x + 2, y_top - card_h + 2, col_w - 4, card_h - 4, 4, stroke=1, fill=1)
    c.setFillColor(colors.HexColor("#2563eb"))
    c.rect(x + 2, y_top - card_h + 2, 3.2, card_h - 4, stroke=0, fill=1)
    # 第一行：第 N 题 + 日期 · 学科 · 来源
    label = f"第 {item.number or '?'} 题"
    c.setFillColor(colors.HexColor("#1d4ed8"))
    c.setFont(font, 11.5)
    c.drawString(x + 11, y_top - 14.5, label)
    label_w = pdfmetrics.stringWidth(label, font, 11.5)
    meta_parts = []
    if item.date:
        meta_parts.append(item.date[:10])
    if item.subject:
        meta_parts.append(item.subject)
    if item.source:
        src = item.source if len(item.source) <= 14 else item.source[:13] + "…"
        meta_parts.append("来源：" + src)
    if meta_parts:
        c.setFillColor(colors.HexColor("#6b7280"))
        c.setFont(font, 7.2)
        c.drawString(x + 16 + label_w, y_top - 13.8, "  ·  ".join(meta_parts))
    # 第二行：错因 □概念 □计算 □方法
    c.setFillColor(colors.HexColor("#4b5563"))
    c.setFont(font, 7.4)
    bx = x + 11
    by = y_top - 26.5
    c.drawString(bx, by, "错因：")
    bx += pdfmetrics.stringWidth("错因：", font, 7.4) + 2
    chosen = _selected_reasons(item)
    for reason in REASONS:
        c.setStrokeColor(colors.HexColor("#64748b"))
        c.setLineWidth(0.6)
        c.rect(bx, by - 0.8, 6.2, 6.2, stroke=1, fill=0)
        if reason in chosen:
            c.setStrokeColor(colors.HexColor("#dc2626"))
            c.setLineWidth(1.0)
            c.line(bx + 1.1, by + 1.8, bx + 2.6, by + 0.3)
            c.line(bx + 2.6, by + 0.3, bx + 5.2, by + 4.8)
        c.setFillColor(colors.HexColor("#374151"))
        c.setFont(font, 7.4)
        c.drawString(bx + 9, by, reason)
        bx += 9 + pdfmetrics.stringWidth(reason, font, 7.4) + 8
    c.restoreState()


def _draw_item(c: canvas.Canvas, x: float, y_top: float, item: PrintItem,
               options: PrintOptions, lay: dict) -> float:
    col_w, col_h, font = lay["col_w"], lay["col_h"], lay["font"]
    pad = 8.0
    y = y_top
    total = 0.0
    if options.show_cards:
        _draw_card(c, x, y, item, lay)
        y -= lay["card_h"] + 5.0
        total += lay["card_h"] + 5.0
        if not item.number and options.show_text:
            pass
    else:
        label = f"{item.number}. " if item.number else "• "
        p_num = Paragraph(f"<b>{_esc(label)}</b>", lay["num"])
        _, nh = p_num.wrap(col_w - 2 * pad, 1000)
        p_num.drawOn(c, x + pad, y - nh)
        y -= nh + 2.0
        total += nh + 2.0

    figs, fig_h = _figure_box(item, lay)
    fig_pos = getattr(options, "figure_position", "below") or "below"

    def _draw_figures():
        nonlocal y, total
        if options.show_image and figs:
            for fp, iw, ih in figs:
                fx = x + (col_w - iw) / 2.0
                c.drawImage(ImageReader(fp), fx, y - ih, width=iw, height=ih,
                            preserveAspectRatio=True, mask="auto")
                y -= ih + 4.0
            y -= 2.0
            total += fig_h
        elif options.show_image and item.image_path and os.path.exists(item.image_path):
            sz = _image_size(item.image_path, col_w - 2 * pad, col_h * 0.40)
            if sz:
                iw, ih = sz
                c.drawImage(ImageReader(item.image_path), x + pad, y - ih,
                            width=iw, height=ih, preserveAspectRatio=True, mask="auto")
                y -= ih + 6.0
                total += ih + 6.0

    # 附图位置：above = 图上题下（先画附图，再画题干）；below = 题上图下（先题干，再画附图）
    if fig_pos == "above":
        _draw_figures()

    html = _text_html(item, lay) if options.show_text else ""
    if html:
        p = Paragraph(html, lay["body"])
        _, th = p.wrap(col_w - 2 * pad, 1_000_000)
        p.drawOn(c, x + pad, y - th)
        y -= th + 4.0
        total += th + 4.0

    if fig_pos != "above":
        _draw_figures()

    if options.show_blank:
        lines = max(0, min(10, int(item.blank_lines)))
        line_gap = 18.0
        if getattr(options, "blank_ruled", True):
            c.setStrokeColor(colors.HexColor("#cbd5e1"))
            c.setLineWidth(0.45)
            for _ in range(lines):
                c.line(x + pad, y - 6, x + col_w - pad, y - 6)
                y -= line_gap
            y -= 6.0
        else:
            # 无线留白：不画横线，只保留同样高度的作答空白（方便学生自由书写 / 画图）
            y -= lines * line_gap + 6.0
        total += lines * line_gap + 6.0

    # 分隔虚线
    c.setStrokeColor(colors.HexColor("#e5e7eb"))
    c.setLineWidth(0.5)
    c.setDash(2, 3)
    c.line(x + 4, y - 3, x + col_w - 4, y - 3)
    c.setDash()
    return total + 10.0


def build_pdf(items: list[PrintItem], out_path: str, options: PrintOptions) -> str:
    """生成打印版 PDF，返回输出路径。自动按题卡高度换列/换页。"""
    lay = _layout(options)
    page_w, page_h = lay["page_w"], lay["page_h"]
    margin, gutter, col_w, top_y, bottom_y = (lay["margin"], lay["gutter"], lay["col_w"],
                                              lay["top_y"], lay["bottom_y"])
    cols, font = lay["cols"], lay["font"]
    total_pages_guess = max(1, len(items) // max(1, cols) + 1)
    c = canvas.Canvas(out_path, pagesize=(page_w, page_h))
    c.setTitle(options.title)
    state = {"page": 1}

    def draw_header():
        if not options.header:
            return
        c.setFillColor(colors.HexColor("#111827"))
        c.setFont(font, 14 if not lay["b5"] else 12.5)
        c.drawCentredString(page_w / 2, page_h - margin - 12, options.title)
        c.setFont(font, 8.2)
        c.setFillColor(colors.HexColor("#6b7280"))
        sub = options.subtitle or f"共 {len(items)} 题"
        c.drawCentredString(page_w / 2, page_h - margin - 26, sub)
        c.setStrokeColor(colors.HexColor("#d1d5db"))
        c.setLineWidth(0.6)
        c.line(margin, page_h - margin - 33, page_w - margin, page_h - margin - 33)
        c.setFont(font, 8.6 if not lay["b5"] else 8.0)
        c.setFillColor(colors.HexColor("#374151"))
        c.drawString(margin, page_h - margin - 46,
                     "姓名：__________   日期：__________   得分：______")
        c.setFillColor(colors.HexColor("#9ca3af"))
        c.setFont(font, 7.2)
        c.drawRightString(page_w - margin, page_h - margin - 46, "打印请选择「实际大小 / 100%」")

    def draw_footer():
        if not options.footer_page_no:
            return
        c.setFont(font, 7.6)
        c.setFillColor(colors.HexColor("#9ca3af"))
        c.drawCentredString(page_w / 2, margin - 2, f"第 {state['page']} 页")

    col_idx = 0
    y_cur = top_y
    draw_header()

    def new_page():
        nonlocal col_idx, y_cur
        draw_footer()
        c.showPage()
        state["page"] += 1
        col_idx = 0
        y_cur = top_y
        draw_header()

    for item in items:
        need = _measure_item(item, options, lay)
        # 单题高于整栏时也要放置（可能压缩图片/留白后在栏内继续）
        if y_cur - need < bottom_y and y_cur < top_y - 1:
            col_idx += 1
            if col_idx >= cols:
                new_page()
            else:
                y_cur = top_y
        x = margin + col_idx * (col_w + gutter)
        used = _draw_item(c, x, y_cur, item, options, lay)
        y_cur -= used

    draw_footer()
    c.save()
    return out_path


def pdf_page_count(pdf_path: str) -> int:
    try:
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(pdf_path)
        n = len(pdf)
        pdf.close()
        return n
    except Exception:
        return 0


def export_png_pages(pdf_path: str, out_dir: str, prefix: str = "cuoti", dpi: int = 200) -> list[str]:
    """把打印版 PDF 逐页渲染为 PNG（文件名 prefix_1.png ...），返回 PNG 路径列表。"""
    import pypdfium2 as pdfium
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    pdf = pdfium.PdfDocument(pdf_path)
    paths: list[str] = []
    try:
        for i in range(len(pdf)):
            page = pdf[i]
            bitmap = page.render(scale=dpi / 72.0)
            pil = bitmap.to_pil()
            p = out / f"{prefix}_{i + 1}.png"
            pil.save(p)
            paths.append(str(p))
    finally:
        pdf.close()
    return paths


def suggested_prefix(subject: str = "错题", when: datetime | None = None) -> str:
    when = when or datetime.now()
    subj = "".join(ch for ch in (subject or "错题").strip() if ch.isalnum() or "\u4e00" <= ch <= "\u9fff") or "错题"
    return f"cuoti_{subj}_{when.strftime('%Y.%m.%d')}"


def default_printer_name() -> str:
    """查询系统默认打印机名称（查不到返回空字符串）。"""
    try:
        if os.name == "nt":
            import subprocess
            out = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "(Get-CimInstance Win32_Printer | Where-Object {$_.Default -eq $true} | "
                 "Select-Object -First 1).Name"],
                capture_output=True, text=True, timeout=8,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return (out.stdout or "").strip().splitlines()[0].strip() if (out.stdout or "").strip() else ""
        import shutil
        import subprocess
        if shutil.which("lpstat"):
            out = subprocess.run(["lpstat", "-d"], capture_output=True, text=True, timeout=5)
            s = (out.stdout or "").strip()
            return s.split(":", 1)[-1].strip() if ":" in s else ""
    except Exception:
        pass
    return ""


def print_pdf(path: str, printer: str = "") -> bool:
    """直接调用电脑打印机打印 PDF。

    - Windows：交给系统默认打印机（PDF 关联程序 verb=print）；失败时返回 False 由界面提示手动打印；
    - macOS / Linux：优先 `lp`（可用 `-d printer` 指定打印机），其次 `lpr`。
    """
    try:
        if os.name == "nt":
            os.startfile(path, "print")  # type: ignore[attr-defined]
            return True
        import shutil
        import subprocess
        if shutil.which("lp"):
            cmd = ["lp", "-d", printer, path] if printer else ["lp", path]
            subprocess.Popen(cmd)
            return True
        if shutil.which("lpr"):
            subprocess.Popen(["lpr", path])
            return True
    except Exception:
        pass
    return False

