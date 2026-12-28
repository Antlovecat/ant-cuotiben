"""端到端自检 v3：合成试卷(含黑色填空手写/红笔/蓝笔/配图) → 双模型去手写+填空语义 → OCR(PP-OCRv6) 分题+配图检测 → 电子文本 DOCX/TXT → B5 题卡 PDF / 分页 PNG → 错题本。"""
import sys
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from app import db, print_export
from app.image_processing import clarity_score, preprocess_page, load_image, save_image
from app.ocr_engine import (OCREngine, FormulaRecognizer, split_questions,
                            detect_figures, detect_formulas, find_fillblank_answer_chars)
from app.print_export import PrintItem, PrintOptions, build_pdf, export_png_pages, pdf_page_count
from app.text_export import export_docx, export_txt, blocks_to_plain_text, blocks_to_markdown
from app.reflow import reflow_text, ReflowOptions

BASE = Path(__file__).resolve().parent
FONT = r"C:\Windows\Fonts\msyh.ttc"


def make_exam_page(path: Path):
    img = Image.new("RGB", (1240, 1680), "white")
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 30)
    ft = ImageFont.truetype(FONT, 36)
    d.text((400, 40), "数学单元测试卷", font=ft, fill="black")
    # 黑色手写填空：先向（东北）走，再向（邮局）走。
    y = 400
    pre1 = "3. 先向（"
    d.text((90, y), pre1, font=f, fill="black")
    x1 = 90 + d.textlength(pre1, font=f)
    d.text((x1, y), "      ", font=f, fill="black")
    post1 = "）走，再向（"
    x2 = x1 + d.textlength("      ", font=f)
    d.text((x2, y), post1, font=f, fill="black")
    x3 = x2 + d.textlength(post1, font=f)
    d.text((x3, y), "      ", font=f, fill="black")
    d.text((x3 + d.textlength("      ", font=f), y), "）走。", font=f, fill="black")
    # 用"手写体"（不同字体、略歪、粗黑墨迹）写入答案
    hf = ImageFont.truetype(r"C:\Windows\Fonts\simkai.ttf", 36)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.text((x1 + 6, y - 8), "东北", font=hf, fill=(12, 12, 12, 255))
    ld.text((x3 + 6, y - 10), "邮局", font=hf, fill=(12, 12, 12, 255))
    layer = layer.rotate(-1.2, center=(x1, y), resample=Image.BICUBIC)
    img.paste(layer, (0, 0), layer)
    d = ImageDraw.Draw(img)

    lines = [
        (120, "1. 计算：3x + 5 = 20，求 x 的值。"),
        (260, "2. 已知 a = 3, b = 4，求 a² + b² = ?"),
        (540, "4. 解方程：2(x - 1) = 6"),
        (680, "5. 如图，长方形 ABCD 中 AB = 12 cm，BC = 8 cm，求面积与周长。"),
        (1120, "6. 小明有 36 元，买了 4 本练习册，每本 6 元，还剩多少元？"),
        (1260, "7. 求不等式 2x + 3 > 11 的解集。"),
        (1400, "8. 已知圆的半径 r = 5，求圆的面积 S = πr²。"),
    ]
    for y, text in lines:
        d.text((90, y), text, font=f, fill="black")
    # 红笔批改（× 与订正字） + 蓝笔涂鸦
    d.line([(980, 130), (1040, 190)], fill=(220, 30, 30), width=7)
    d.line([(1040, 130), (980, 190)], fill=(220, 30, 30), width=7)
    d.line([(900, 270), (1000, 300), (1060, 250)], fill=(30, 60, 220), width=7)
    d.text((1060, 410), "错了!", font=ft, fill=(220, 30, 30))
    # 配图：长方形
    d.rectangle([760, 740, 1020, 900], outline=(20, 20, 20), width=4)
    d.text((770, 905), "A        B        C        D", font=f, fill="black")
    img.save(path)
    return load_image(path)


def main():
    (BASE / "data").mkdir(exist_ok=True)
    img = make_exam_page(BASE / "data" / "sample_exam.png")
    print("原图清晰度:", round(clarity_score(img), 1))

    ocr = OCREngine()
    res = preprocess_page(img, remove_hand=True, enhance=True, deskew=True, ocr_engine=ocr)
    print("预处理: rot=", res.rotation, "angle=", round(res.angle, 2),
          "perspective=", res.perspective_ok,
          "mask_px=", int((res.handwriting_mask > 0).sum() if res.handwriting_mask is not None else 0))
    save_image(res.image, str(BASE / "data" / "sample_cleaned.png"))

    print("OCR:", ocr.status)
    lines = ocr.recognize(res.image)
    print("识别行数:", len(lines))
    for l in lines[:14]:
        print("  ", l.text, round(l.score, 3), "chars=", len(l.chars))
    regions = split_questions(res.image, lines, 1)
    regions = detect_figures(res.image, regions, lines)
    print("分题/配图:", [(r.number, r.kind) for r in regions])
    for r in regions[:12]:
        print(f"  题号={r.number} kind={r.kind} rect={r.rect} text={r.text[:46]!r}")
    # 填空语义规则（在清理后图像上应无可标记；在原图上应能标出 东北/邮局）
    raw_lines = ocr.recognize(img)
    marks = find_fillblank_answer_chars(raw_lines)
    print("原图填空语义命中:", [(raw_lines[li].text, raw_lines[li].chars[ci].text, why) for li, ci, why in marks])
    rest = [r.text for r in regions if r.kind == "question"]
    joined = "".join(rest)
    print("手写残留检查(不应含 东北/邮局/错了):", any(k in joined for k in ("东北", "邮局", "错了")))

    formula = FormulaRecognizer()
    print("公式引擎:", formula.engine_name)
    if regions:
        print("公式示例:", formula.recognize(res.image, "a² + b² = ?"))

    # 识别后重新排版：断行合并 / 小问换行 / 填空括号补全
    r3 = next((r for r in regions if r.kind == "question" and r.number == "3"), None)
    if r3 is not None:
        print("重排前:", repr(r3.text))
        print("重排后:", repr(reflow_text(r3.text, "3")))
    assert reflow_text("3.先向\n）方向行\n驶到（邮局）。", "3") == "3. 先向（　　）方向行驶到（邮局）。"
    assert reflow_text("1. 题干\n（1）第一问\n（2）第二问", "1").count("\n") == 2

    # 电子文本：DOCX / TXT / Markdown
    blocks = [{"number": r.number, "text": reflow_text(r.text, r.number), "formulas": list(r.formulas),
               "date": "2026.12.26", "subject": "数学", "source": "整页拍照识别",
               "wrong_reason": "概念" if i % 2 == 0 else ""}
              for i, r in enumerate([x for x in regions if x.kind == "question"])]
    docx_p = BASE / "data" / "sample_etext.docx"
    txt_p = BASE / "data" / "sample_etext.txt"
    md_p = BASE / "data" / "sample_etext.md"
    export_docx(blocks, docx_p, title="错题整理电子文本", subtitle="数学 · 自检", include_images=False)
    export_txt(blocks, txt_p, title="错题整理电子文本")
    md_p.write_text(blocks_to_markdown(blocks, "错题整理电子文本"), encoding="utf-8")
    print("电子文本: docx=", docx_p.stat().st_size, "txt=", txt_p.stat().st_size,
          "md=", md_p.stat().st_size, "题数=", len(blocks))
    print("纯文本预览:\n" + blocks_to_plain_text(blocks[:2], "错题整理电子文本")[:300])

    # 错题本 + 附图绑定入库 + 查重
    nb = db.create_notebook("测试错题本", "数学", "初一")
    p = str(BASE / "data" / "sample_cleaned.png")
    db.add_question({"notebook_id": nb["id"], "number": "2", "title_text": "已知 a=3, b=4，求 a²+b²",
                     "latex_text": "$a^2+b^2=25$", "image_path": p, "enhanced_path": p,
                     "figure_paths": [p], "source": "整页拍照识别", "tags": "概念"})
    got = db.list_questions(nb["id"])[0]
    assert db.load_figure_paths(got) == [p], db.load_figure_paths(got)
    dups = db.find_duplicates(nb["id"], "1. 已知a=3 b=4 求a²+b²")
    assert dups and dups[0]["score"] >= 0.84, dups
    assert db.find_duplicates(nb["id"], "计算 2x + 5 = 11，求 x 的值") == []
    print("错题本数:", len(db.list_notebooks()), "题目数:", len(db.list_questions(nb["id"])),
          "附图绑定:", len(db.load_figure_paths(got)), "查重命中:", dups[0]["score"])
    # 备份导入查重：同题干、新 id 的重复题应被跳过
    bak = BASE / "data" / "sample_backup.json"
    db.export_backup(bak)
    data = json.loads(bak.read_text(encoding="utf-8"))
    dup_q = dict(data["questions"][0]); dup_q["id"] = "dup_test_001"
    data["questions"].append(dup_q)
    bak2 = BASE / "data" / "sample_backup_dup.json"
    bak2.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    n_nb, n_q, n_dup = db.import_backup(bak2)
    assert n_dup >= 1, (n_nb, n_q, n_dup)
    print("备份导入查重: 新错题本", n_nb, "新题", n_q, "跳过重复", n_dup)

    # 打印：A4 双列 / B5 题卡双列 / 单列
    items = [PrintItem(number=str(i + 1), text=f"第{i + 1}题：计算 3x + 5 = 20，求 x 的值。并说明每一步依据。",
                       latex_text="$3x+5=20 \\Rightarrow x=5$", image_path="",
                       figure_paths=[p] if i % 3 == 0 else [],
                       blank_lines=2, date="2026.12.26", subject="数学",
                       source="整页拍照识别", wrong_reason="概念 计算" if i % 2 == 0 else "")
             for i in range(10)]
    for name, opt in [
        ("a4_2col", PrintOptions(columns=2, page_size="A4", show_cards=True)),
        ("b5_2col_cards", PrintOptions(columns=2, page_size="B5", show_cards=True)),
        ("a4_1col_nocard", PrintOptions(columns=1, page_size="A4", show_cards=False, show_blank=False)),
    ]:
        out = BASE / "data" / f"sample_print_{name}.pdf"
        build_pdf(items, str(out), opt)
        print(f"PDF[{name}]: {out.name} {out.stat().st_size} bytes pages={pdf_page_count(str(out))}")
    png_dir = BASE / "data" / "sample_png"
    pngs = export_png_pages(str(BASE / "data" / "sample_print_b5_2col_cards.pdf"), str(png_dir),
                            prefix="cuoti_数学_20261226", dpi=150)
    print("分页PNG:", [Path(x).name for x in pngs], "suggested:", print_export.suggested_prefix("数学"))
    print("SMOKE V3.2 OK")


if __name__ == "__main__":
    main()
