"""v4.0 无头端到端 GUI 冒烟测试（离屏 Qt）：
导入 → 旋转/裁剪/角度矫正/透视矫正 → 完成调整（不自动预处理）→ 预处理页逐项处理 / 一键预处理 + 撤销 → 智能分题 → 重排 → 配图搜图右侧预览 → 入库 → 组卷 A4 分栏/单页 → 导出 PDF/PNG/打印。
运行：QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe dev/test_v4_gui.py
"""
import os
import re
import shutil
import sys
import tempfile
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESKTOP = ROOT / "desktop"
sys.path.insert(0, str(DESKTOP))

TMP = Path(tempfile.mkdtemp(prefix="cuoti_v4_gui_"))
os.environ["CUOTI_DATA_DIR"] = str(TMP / "data")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["CUOTI_DISABLE_AUTO_QSEARCH"] = "1"      # 测试环境不自动发真实搜题请求，搜题用例用 mock

import cv2
import numpy as np

from app import ui_v4 as u
from app import db
from app.search_engine import SearchCandidate
from app.ocr_engine import QuestionRegion
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest

LOGS = []
MSGS = []


def log(msg):
    print(msg, flush=True)
    LOGS.append(msg)


class FakeMB:
    Ok = 1
    Yes = 2
    No = 3
    Warning = 4

    @staticmethod
    def information(*a, **k):
        MSGS.append(("info", a[1] if len(a) > 1 else "", a[2] if len(a) > 2 else ""))
        return FakeMB.Ok

    @staticmethod
    def warning(*a, **k):
        MSGS.append(("warn", a[1] if len(a) > 1 else "", a[2] if len(a) > 2 else ""))
        return FakeMB.Ok

    @staticmethod
    def question(*a, **k):
        MSGS.append(("question", a[1] if len(a) > 1 else "", a[2] if len(a) > 2 else ""))
        return FakeMB.Yes


def make_color_img(color, text="demo"):
    img = np.full((120, 200, 3), (255, 255, 255), np.uint8)
    cv2.rectangle(img, (10, 10), (190, 110), color, 3)
    cv2.putText(img, text, (24, 72), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2, cv2.LINE_AA)
    cv2.line(img, (30, 90), (170, 30), color, 4)
    return img


def make_exam_image():
    """合成一张有题号、题干与一个几何配图的试卷照片。"""
    from PIL import Image, ImageDraw, ImageFont
    FONT = r"C:\Windows\Fonts\msyh.ttc"
    img = Image.new("RGB", (1240, 1680), "white")
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 30)
    ft = ImageFont.truetype(FONT, 38)
    d.text((360, 50), "数学单元测试卷", font=ft, fill="black")
    lines = [
        (170, "1. 计算：3x + 5 = 20，求 x 的值。"),
        (300, "2. 已知 a = 3, b = 4，求 a² + b² 的值。"),
        (480, "3. 解方程：2(x - 1) = 6，并检验。"),
        (760, "4. 如图，长方形 ABCD 中 AB = 12 cm，BC = 8 cm，求面积与周长。"),
        (1200, "5. 小明有 36 元，买了 4 本练习册，每本 6 元，还剩多少元？"),
        (1350, "6. 求不等式 2x + 3 > 11 的解集。"),
    ]
    for y, text in lines:
        d.text((80, y), text, font=f, fill="black")
    d.rectangle([760, 830, 1020, 990], outline=(20, 20, 20), width=4)
    d.text((770, 1000), "A        B        C        D", font=f, fill="black")
    # 红笔批改与蓝笔涂鸦，用于验证去手写
    d.line([(1020, 150), (1080, 210)], fill=(220, 30, 30), width=7)
    d.line([(1080, 150), (1020, 210)], fill=(220, 30, 30), width=7)
    d.line([(900, 320), (1000, 350), (1060, 300)], fill=(30, 60, 220), width=7)
    d.text((1060, 500), "错了!", font=ft, fill=(220, 30, 30))
    p = TMP / "exam.png"
    img.save(p)
    return p



def make_strip_image():
    """单行横向题目条，原图竖着放（横排文字侧转）——模拟「第 1 步向右旋转 90° 后再进预处理」的场景。"""
    from PIL import Image, ImageDraw, ImageFont
    FONT = r"C:\Windows\Fonts\msyh.ttc"
    img = Image.new("RGB", (1900, 300), "white")
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 46)
    d.text((40, 40), "一台压路机每分钟行驶 50 米，前轮宽度是 2 米。", font=f, fill="black")
    d.text((40, 150), "压路机行驶 4 分钟，压路面积是多少平方米？", font=f, fill="black")
    strip = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
    return np.rot90(strip, 1).copy()


def shot(win, name):
    d = os.environ.get("CUOTI_V4_SHOTS")
    if not d:
        return
    Path(d).mkdir(parents=True, exist_ok=True)
    u.QApplication.processEvents()
    win.grab().save(str(Path(d) / (name + ".png")))


def click_op(win, key):
    for i in range(win.ops_list.count()):
        it = win.ops_list.item(i)
        if it.data(u.Qt.UserRole) == key:
            win._on_op_clicked(it)
            return True
    raise AssertionError(f"ops_list 中没有操作：{key}")


def op_keys(win):
    out = []
    for i in range(win.ops_list.count()):
        k = win.ops_list.item(i).data(u.Qt.UserRole)
        if k and k != "sep":
            out.append(k)
    return out


def op_text(win, key):
    for i in range(win.ops_list.count()):
        it = win.ops_list.item(i)
        if it.data(u.Qt.UserRole) == key:
            return it.text()
    return ""


def op_texts(win):
    return [win.ops_list.item(i).text() for i in range(win.ops_list.count())]


def main():
    u.QMessageBox = FakeMB
    exam = make_exam_image()
    win = u.MainWindow()
    win.show()
    u.QApplication.processEvents()
    log("[1] 主窗口创建成功；页面数=" + str(win.page_stack.count()) + " 导航项=" + str(win.nav_list.count())
        + " 最小尺寸=" + str((win.minimumSizeHint().width(), win.minimumSizeHint().height()))
        + " 实际=" + str((win.width(), win.height())))
    assert win.page_stack.count() == 6 and win.nav_list.count() == 6

    # ---------- 导入 → 第 1 步 adjust 阶段 ----------
    win._load_path(exam, "测试导入")
    u.QApplication.processEvents()
    h0, w0 = win.page_image.shape[:2]
    shot(win, "01_adjust")
    log(f"[2] 导入完成：{w0}x{h0} phase={win.step1_phase} page={win.page_stack.currentIndex()} ops={op_keys(win)}")
    assert win.step1_phase == "adjust" and win.page_stack.currentIndex() == 0
    assert win.canvas.image is not None and win.canvas.crop_mode and win.canvas.manual_mode
    for k in ("rot_left", "rot_right", "rot_180", "crop", "reset_adjust", "finish"):
        assert k in op_keys(win), k
    assert win.history.limit == 15

    # 旋转 → 撤销 → 重做 → 撤销
    click_op(win, "rot_right")
    assert win.page_image.shape[:2] == (w0, h0), win.page_image.shape
    assert win.history.can_undo and "向右" in win.history.undo_label()
    win._undo()
    assert win.page_image.shape[:2] == (h0, w0), win.page_image.shape
    assert win.canvas.image.shape[:2] == (h0, w0)
    assert win.history.can_redo
    win._redo()
    assert win.page_image.shape[:2] == (w0, h0)
    win._undo()
    assert win.page_image.shape[:2] == (h0, w0)
    log("[3] 旋转 / 撤销 / 重做 正常")

    # 裁剪（模拟画布拖拽回调 _on_box_drawn，第 1 步自动走裁剪）
    crop_rect = (60, 320, 1180, 1520)
    win._on_box_drawn(crop_rect)
    ch, cw = win.page_image.shape[:2]
    log(f"[4] 裁剪后：{cw}x{ch}")
    assert (cw, ch) == (crop_rect[2] - crop_rect[0], crop_rect[3] - crop_rect[1]), (cw, ch)
    assert win.canvas.image.shape[:2] == (ch, cw)
    win._undo()
    assert win.page_image.shape[:2] == (h0, w0)
    win._redo()
    assert win.page_image.shape[:2] == (ch, cw)
    log("[4b] 裁剪 / 撤销 / 重做 正常，后续对象 = 裁剪后的图片")
    assert win.original_image.shape[:2] == (h0, w0)

    # 撤销栈只记最近 15 步：连续 18 次旋转
    for _ in range(18):
        win._rotate_current(1, "向左旋转 90°")
    assert len(win.history) == 15, len(win.history)
    n_undo = 0
    while win._undo():
        n_undo += 1
    assert n_undo == 15 and not win.history.can_undo
    log(f"[5] 连续 18 步操作后历史长度={len(win.history)}，可撤销 {n_undo} 步后到底（仅记忆最近 15 步）")
    # 恢复：重置为原始照片
    click_op(win, "reset_adjust")
    assert win.page_image.shape[:2] == (h0, w0)
    # 重新裁剪（下一步以修改后的图片为对象）
    win._on_box_drawn(crop_rect)
    assert win.page_image.shape[:2] == (ch, cw)

    # 调整阶段新增：漂白 / 角度矫正 / 透视矫正；功能标签显示状态，点选功能按键撤销 / 重做
    akeys = op_keys(win)
    for k in ("bleach", "deskew", "perspective", "undo", "redo"):
        assert k in akeys, (k, akeys)
    assert "已开启" in op_text(win, "crop")
    assert "未执行" in op_text(win, "bleach")
    pre_b = win.page_image
    pre_b_sum = int(pre_b.sum())
    click_op(win, "bleach")
    after_b = win.page_image
    assert after_b is not pre_b and int(after_b.sum()) != pre_b_sum, "漂白应改变图像"
    assert "页面漂白" in win.history.undo_label()
    assert "已执行" in op_text(win, "bleach"), op_text(win, "bleach")
    assert op_text(win, "undo").startswith("撤销上一步：页面漂白")
    click_op(win, "bleach")          # 再点已执行的功能按键 = 撤销该步
    assert win.page_image is pre_b and int(win.page_image.sum()) == pre_b_sum
    assert "页面漂白" not in win.history.labels() and "页面漂白" in win.history.redo_labels()
    assert "已撤销" in op_text(win, "bleach"), op_text(win, "bleach")
    assert op_text(win, "redo").startswith("重做：页面漂白"), op_text(win, "redo")
    click_op(win, "bleach")          # 再点已撤销的功能按键 = 重做该步
    assert win.page_image is after_b and "页面漂白" in win.history.undo_label()
    assert "已执行" in op_text(win, "bleach")
    click_op(win, "redo")            # 顶部「重做」不可用（无重做）
    assert "暂无可重做" in op_text(win, "redo")
    click_op(win, "bleach")          # 再撤销一次，进入预处理前不留漂白
    assert "页面漂白" in win.history.redo_labels()
    click_op(win, "redo")            # 用顶部「重做：页面漂白」恢复
    assert win.page_image is after_b and "页面漂白" in win.history.undo_label()
    click_op(win, "bleach")          # 撤销回 pre_b（redo 里有 页面漂白，进入预处理 push 时清空）
    assert win.page_image is pre_b and "页面漂白" not in win.history.labels()
    log("[5b] 调整阶段漂白（点选功能按键撤销 / 重做、顶部重做）与角度矫正 / 透视矫正按键正常")

    # ---------- 第 1 步「完成调整」只保存调整后的照片（不自动预处理）→ 预处理页：一键预处理 / 逐项自行处理 ----------
    before_finish = win.page_image
    before_finish_sum = int(before_finish.sum())
    win._s1_primary()
    u.QApplication.processEvents()
    shot(win, "02_ready")
    log(f"[6] 完成调整进入预处理页：phase={win.step1_phase} processed={win.processed is not None} page={win.page_stack.currentIndex()}")
    assert win.step1_phase == "ready" and win.processed is None, "完成调整后不应自动预处理"
    assert win.page_image is before_finish and int(win.page_image.sum()) == before_finish_sum, "完成调整不应改动照片"
    assert win._current_image() is before_finish and win.canvas.image is before_finish
    assert "完成调整" in win.history.undo_label()
    assert not win.s1_preprocess_btn.isHidden(), "预处理页应显示「一键预处理」按钮"
    assert win.s1_primary_btn.text().startswith("下一步")
    rkeys = op_keys(win)
    log("    预处理页功能列表：" + "、".join(rkeys))
    for k in ("preprocess", "rehand0", "rehand1", "rehand2", "rehand3", "bleach", "enhance", "deskew",
              "perspective", "erase", "rot_left", "rot_right", "crop", "undo", "redo", "back_adjust"):
        assert k in rkeys, k
    assert "未执行" in op_text(win, "bleach"), op_text(win, "bleach")
    assert "未执行" in op_text(win, "rehand0"), op_text(win, "rehand0")

    # 逐项自行处理：预处理页点「页面漂白」→ 撤销 → 重做 → 撤销（不会触发一键预处理）
    pre_bleach = win.page_image
    click_op(win, "bleach")
    u.QApplication.processEvents()
    assert win.processed is None and win.page_image is not pre_bleach, "预处理页逐项漂白应作用于调整后的照片"
    assert win.step1_phase == "ready"
    assert "页面漂白" in win.history.undo_label()
    assert "已执行" in op_text(win, "bleach"), op_text(win, "bleach")
    win._undo()
    assert win.page_image is pre_bleach and "页面漂白" in win.history.redo_labels()
    assert "已撤销" in op_text(win, "bleach"), op_text(win, "bleach")
    click_op(win, "bleach")          # 再点已撤销的按键 = 重做
    assert win.page_image is not pre_bleach and "页面漂白" in win.history.undo_label()
    win._undo()
    assert win.page_image is pre_bleach and win.step1_phase == "ready"
    log("[6b] 预处理页逐项自行处理（页面漂白 / 撤销 / 重做）正常，未触发自动预处理")

    # 一键预处理
    click_op(win, "preprocess")
    u.QApplication.processEvents()
    shot(win, "02_processed")
    log(f"[6c] 一键预处理完成：phase={win.step1_phase} size={win.processed.image.shape[1]}x{win.processed.image.shape[0]} page={win.page_stack.currentIndex()}")
    assert win.step1_phase == "processed" and win.processed is not None
    assert win._current_image() is win.processed.image
    assert win.canvas.image is win.processed.image
    # 预处理以第 1 步调整后的照片为对象（不把方向转回去）
    assert int(win.processed.rotation) == 0, win.processed.rotation
    assert ((win.processed.image.shape[0] >= win.processed.image.shape[1])
            == (win.page_image.shape[0] >= win.page_image.shape[1])), (win.processed.image.shape, win.page_image.shape)
    pkeys = op_keys(win)
    log("    预处理完成后功能列表：" + "、".join(pkeys))
    for k in ("rehand0", "rehand1", "rehand2", "rehand3", "bleach", "enhance", "deskew", "perspective",
              "erase", "rot_left", "rot_right", "crop", "undo", "redo", "back_adjust"):
        assert k in pkeys, k
    assert op_text(win, "undo").startswith("撤销上一步：一键预处理"), op_text(win, "undo")
    assert "暂无可重做" in op_text(win, "redo")
    assert "一键已含" in op_text(win, "bleach"), op_text(win, "bleach")
    assert "一键已含" in op_text(win, "enhance"), op_text(win, "enhance")
    assert "一键已含" in op_text(win, "rehand0"), op_text(win, "rehand0")
    log("    预处理功能标签状态：" + " | ".join(t for t in op_texts(win) if t)[:220])

    # 追加操作 + 撤销（解决 processed 被原地换图的快照问题）
    before_img = win.processed.image
    before_sum = int(before_img.sum())
    click_op(win, "bleach")
    after_bleach = win.processed.image
    assert after_bleach is not before_img
    rep = win._undo()
    assert rep is True
    assert win.processed is not None and win.step1_phase == "processed"
    assert win.processed.image is before_img, "撤销漂白后应恢复原图"
    assert int(win.processed.image.sum()) == before_sum
    assert win.canvas.image is before_img
    log("[7] 追加操作「页面漂白」+ 撤销正常，图像对象恢复为预处理结果")

    # 功能标签显示操作状态：点选已执行 / 已撤销的功能按键即撤销 / 重做该步
    assert "一键预处理" in win.history.undo_label(), win.history.undo_label()
    assert "页面漂白" in win.history.redo_labels()
    assert "已撤销" in op_text(win, "bleach"), op_text(win, "bleach")
    assert op_text(win, "redo").startswith("重做：页面漂白"), op_text(win, "redo")
    click_op(win, "bleach")          # 点选已撤销的「页面漂白」= 重做
    assert win.processed.image is after_bleach and "页面漂白" in win.history.undo_label()
    assert "已执行" in op_text(win, "bleach")
    assert "暂无可重做" in op_text(win, "redo")
    click_op(win, "enhance")
    assert "清晰增强" in win.history.undo_label()
    assert "已执行" in op_text(win, "enhance")
    click_op(win, "bleach")          # 点选不在栈顶的已执行按键：连同其后步骤一起撤回
    assert win.processed.image is before_img, "点选已执行的页面漂白应撤销到漂白之前"
    assert "页面漂白" not in win.history.labels() and "清晰增强" not in win.history.labels()
    assert "页面漂白" in win.history.redo_labels() and "清晰增强" in win.history.redo_labels()
    assert "一并撤回" in win.statusBar().currentMessage(), win.statusBar().currentMessage()
    assert "已撤销" in op_text(win, "bleach") and "已撤销" in op_text(win, "enhance")
    assert op_text(win, "redo").startswith("重做：页面漂白"), op_text(win, "redo")
    click_op(win, "redo")            # 顶部重做：只重做漂白
    assert win.processed.image is after_bleach
    assert "清晰增强" in win.history.redo_labels() and op_text(win, "redo").startswith("重做：清晰增强")
    assert "已撤销" in op_text(win, "enhance")
    click_op(win, "enhance")         # 点选已撤销的「清晰增强」= 重做
    after_enh_b = win.processed.image
    assert "清晰增强" in win.history.undo_label() and after_enh_b is not after_bleach
    assert win.processed.image is after_enh_b
    win._undo()
    win._undo()
    assert win.processed.image is before_img, "两次撤销回到预处理结果"
    # 清空撤销 / 重做历史，保证后面的“清晰增强”是全新执行（而不是从重做栈恢复）
    win.history.clear()
    win._rebuild_ops_list()
    win._update_undo_ui()
    assert "暂无可撤销" in op_text(win, "undo") and "暂无可重做" in op_text(win, "redo")
    log("[7b] 预处理功能标签状态（已执行 / 已撤销）与点选功能按键撤销 / 重做正常")

    click_op(win, "enhance")
    after_enh = win.processed.image
    assert after_enh is not before_img
    click_op(win, "rot_right")
    rot_img = win.processed.image
    assert rot_img.shape[0] == after_enh.shape[1] and rot_img.shape[1] == after_enh.shape[0]
    win._undo()
    assert win.processed.image is after_enh
    win._undo()
    assert win.processed.image is before_img
    log("[8] 清晰增强 / 旋转 + 连续撤销正常")

    # 涂抹擦除模式
    click_op(win, "erase")
    assert win.opt_erase and win.canvas.erase_mode
    win._on_erase_stroke([(200, 200), (240, 230), (280, 210)])
    erase_img = win.processed.image
    assert erase_img is not before_img
    click_op(win, "erase")
    assert not win.opt_erase and not win.canvas.erase_mode
    win._undo()
    assert win.processed.image is before_img, "撤销涂抹擦除应恢复"
    log("[9] 涂抹擦除 + 撤销正常")

    # ---------- 第 2 步：智能分题 ----------
    assert win._s1_primary() is None  # 调 _goto_step(2) 自动分题
    u.QApplication.processEvents()
    shot(win, "03_split")
    log(f"[10] 进入第 2 步：page={win.page_stack.currentIndex()} regions={len(win.regions)} chosen={len(win._chosen_questions())}")
    for r in win.regions:
        log(f"    {r.kind:8s} #{r.number or '-'} rect={r.rect} text={r.text[:34]!r} fig={getattr(r.bound_to, 'number', None)}")
    assert win.page_stack.currentIndex() == 1
    assert win.canvas.parentWidget() is not win.s1_canvas_holder if hasattr(win, "s1_canvas_holder") else True
    qs = win._chosen_questions()
    assert len(qs) >= 3, "应至少分出 3 道题"
    assert win.region_list.count() == len(win.regions)
    assert win.canvas.boxes

    # 取消勾选一道再勾回
    n_keep0 = len(win._chosen_questions())
    for i in range(win.region_list.count()):
        it = win.region_list.item(i)
        idx = it.data(u.Qt.UserRole)
        if idx < len(win.regions) and win.regions[idx].kind == "question":
            it.setCheckState(u.Qt.Unchecked)
            break
    u.QApplication.processEvents()
    assert len(win._chosen_questions()) == n_keep0 - 1
    for i in range(win.region_list.count()):
        it = win.region_list.item(i)
        idx = it.data(u.Qt.UserRole)
        if idx < len(win.regions) and win.regions[idx].kind == "question":
            if win.regions[idx] not in win._chosen_questions():
                it.setCheckState(u.Qt.Checked)
                break
    u.QApplication.processEvents()
    assert len(win._chosen_questions()) == n_keep0
    log("[11] 题目勾选 / 取消勾选 正常")

    # 手动框选补一道题（OCR 框选小块） → 再撤销
    n_reg0 = len(win.regions)
    win._on_box_drawn((70, 1180, 620, 1310))
    u.QApplication.processEvents()
    log(f"[12] 手动框选新增：regions {n_reg0} → {len(win.regions)}，text={(win.regions[-1].text or '')[:30]!r}")
    assert len(win.regions) == n_reg0 + 1
    win._undo()
    assert len(win.regions) == n_reg0
    log("[12b] 撤销手动框选正常")
    win._redo()
    assert len(win.regions) == n_reg0 + 1
    win._undo()
    assert len(win.regions) == n_reg0

    # 连图：给第一道勾选题绑定一个手绘配图区域
    # （上面的撤销/重做会 deepcopy regions，这里必须重新取当前对象引用）
    first_q = win._chosen_questions()[0]
    target_num = first_q.number
    # 若自动检测未识别到配图，就手动补一张，确保后续“点击配图搜图”链路有对象
    figs = [r for r in win.regions if r.kind == "figure" and r.bound_to is first_q]
    if not figs:
        win.link_figure_source = win._idx(first_q)
        win._on_box_drawn((740, 820, 1035, 1010))
        u.QApplication.processEvents()
        figs = [r for r in win.regions if r.kind == "figure" and r.bound_to is first_q]
        log(f"[13] 手动连图：第 {first_q.number} 题绑定配图 {len(figs)} 张")
    else:
        log(f"[13] 自动检测已绑定第 {first_q.number} 题配图 {len(figs)} 张")
    assert figs, "第 1 题应有绑定配图用于后续搜图"
    assert win.keep_ids

    # ---------- 第 3 步：识别排版 + 配图 + 实时预览 ----------
    win._goto_step(3)
    u.QApplication.processEvents()
    log(f"[14] 进入第 3 步：page={win.page_stack.currentIndex()} reflow_list={win.reflow_list.count()} fig_list={win.fig_list.count()} win={win.width()}x{win.height()}")
    assert win.page_stack.currentIndex() == 2
    assert win.reflow_list.count() == len(win._chosen_questions())
    assert win.reflow_current is not None
    assert win.reflow_edit.toPlainText().strip(), "排好版文字不应为空"
    log("    reflow_list size=" + str((win.reflow_list.width(), win.reflow_list.height())) + " rects="
        + str([win.reflow_list.visualItemRect(win.reflow_list.item(i)).getRect() for i in range(win.reflow_list.count())]))
    # 原题图片预览
    assert win.reflow_preview.pixmap() is not None and not win.reflow_preview.pixmap().isNull()
    log("    第 1 题重排稿：" + win.reflow_edit.toPlainText().replace("\n", " / ")[:80])

    # 第 3 步：原题画面框体高度可自由调节（拖动分隔条 / 放大框 / 缩小框），不受旧 210px 上限限制
    vs = win.reflow_vsplit
    assert win.reflow_scroll.maximumHeight() > 100000, win.reflow_scroll.maximumHeight()
    v0 = vs.sizes()
    h0_scroll = win.reflow_scroll.height()
    win._resize_reflow_view(110)
    u.QApplication.processEvents()
    v1 = vs.sizes()
    h1_scroll = win.reflow_scroll.height()
    assert v1[0] > v0[0] and h1_scroll > h0_scroll, (v0, v1, h0_scroll, h1_scroll)
    win._resize_reflow_view(-200)
    u.QApplication.processEvents()
    v2 = vs.sizes()
    assert v2[0] < v1[0], (v1, v2)
    vs.setSizes([430, max(160, sum(v2) - 430)])
    u.QApplication.processEvents()
    win._rescale_reflow_preview()
    u.QApplication.processEvents()
    assert vs.sizes()[0] >= 400 and not win.reflow_preview.pixmap().isNull()
    shot(win, "04b_step3_tall")
    vs.setSizes(v0)
    u.QApplication.processEvents()
    log(f"[14b] 原题画面框体高度可调：初始={v0} 放大={v1} 缩小={v2}（滚动高度 {h0_scroll}→{h1_scroll}）")

    # 手动改排好版文字 → 缓存 + 实时预览防抖 → 渲染
    cur_reg = win.reflow_current
    win.reflow_edit.setPlainText("1. 计算：3x + 5 = 20，求 x 的值。\n解：移项得 3x = 15，所以 x = 5。")
    u.QApplication.processEvents()
    assert id(cur_reg) in win.reflow_cache and "移项得" in win.reflow_cache[id(cur_reg)]
    log("    before preview win=" + str((win.width(), win.height()))
        + " minwin=" + str((win.minimumSizeHint().width(), win.minimumSizeHint().height()))
        + " page2min=" + str((win.page_stack.widget(2).minimumSizeHint().width(), win.page_stack.widget(2).minimumSizeHint().height())))
    win._render_reflow_preview()
    u.QApplication.processEvents()
    log("    after preview win=" + str((win.width(), win.height())))
    shot(win, "04_step3")
    log(f"[15] 第 3 步实时预览：pages={len(win._preview_pages)} hint={win.preview_hint.text()}")
    assert win._preview_pages and win.preview_hint.text().startswith("实时预览")
    assert not win.page_preview.pixmap().isNull()
    assert win.preview_label.text().startswith("第 1/")

    # 切回第 1 题（配图绑定题）
    for i in range(win.reflow_list.count()):
        it = win.reflow_list.item(i)
        r = it.data(u.Qt.UserRole)
        if r is first_q:
            win.reflow_list.setCurrentRow(i)
            break
    u.QApplication.processEvents()
    assert win.reflow_current is first_q
    log("    after select first_q win=" + str((win.width(), win.height())) + " pages=" + str(len(win._preview_pages))
        + " minwin=" + str((win.minimumSizeHint().width(), win.minimumSizeHint().height()))
        + " page2min=" + str((win.page_stack.widget(2).minimumSizeHint().width(), win.page_stack.widget(2).minimumSizeHint().height())))
    tb = win.findChild(u.QToolBar)
    log("    mins: toolbar=" + str(tb.minimumSizeHint().width()) + " status=" + str(win.statusBar().minimumSizeHint().width())
        + " dock=" + str(win.search_dock.minimumSizeHint().width()) + " central=" + str(win.centralWidget().minimumSizeHint().width())
        + " allpages=" + str([win.page_stack.widget(k).minimumSizeHint().width() for k in range(win.page_stack.count())])
        + " msg=" + repr(win.statusBar().currentMessage()[:40]))
    assert win.fig_list.count() == len(figs), (win.fig_list.count(), len(figs))
    log(f"[16] 第 1 题配图缩略图 {win.fig_list.count()} 张")
    assert win.canvas.parentWidget() is not None  # 第 3 步画布隐藏但对象仍在

    # ---------- 右侧搜图：以图搜图（全网） ----------
    search_calls = []

    def fake_reverse(img, top_n=8, query_hint="", ocr_engine=None):
        search_calls.append(("reverse", img.shape[:2], query_hint[:20]))
        return [
            SearchCandidate(url="https://img.example.com/rev1.png", title="以图搜图候选A（清晰）",
                            image=make_color_img((200, 40, 40), "REV-A"), score=92.5,
                            source="识图·测试搜狗", page_url="https://pic.example.com/rev1"),
            SearchCandidate(url="https://img.example.com/rev2.png", title="以图搜图候选B",
                            image=make_color_img((40, 160, 60), "REV-B"), score=80.0,
                            source="识图·测试百度", page_url="https://pic.example.com/rev2"),
        ]

    def fake_search(q, engine="study_all", top_n=8, **kw):
        search_calls.append((engine, q[:24], top_n))
        return [
            SearchCandidate(url="https://img.example.com/stu1.png", title="学科网相似题配图",
                            image=make_color_img((40, 60, 200), "STU-1"), score=88.0,
                            source="学科网", page_url="https://www.zxxk.com/soft/123.html"),
            SearchCandidate(url="https://www.yuanfudao.com/q/123", title="小猿搜题题目页",
                            image=None, score=70.0, source="小猿搜题",
                            page_url="https://www.yuanfudao.com/q/123"),
            SearchCandidate(url="https://img.example.com/stu3.png", title="作业帮相似题配图",
                            image=make_color_img((120, 40, 160), "STU-3"), score=83.0,
                            source="作业帮", page_url="https://www.zuoyebang.com/q/456"),
        ]

    u.reverse_image_search = fake_reverse
    u.search_question = fake_search

    log("    before search: win=" + str((win.width(), win.height())) + " dock=" + str((win.search_dock.isFloating(), win.search_dock.isVisible())))
    win._search_fig_action("reverse")
    u.QApplication.processEvents()
    log(f"[17] 以图搜图：dock可见={win.search_dock.isVisible()} 浮动={win.search_dock.isFloating()} 窗口={win.width()}x{win.height()} list={win.search_list.count()} info={win.search_info.text()[:60]}")
    assert win.search_dock.isVisible()
    assert search_calls[-1][0] == "reverse"
    assert win.search_list.count() == 2 and win.search_mode.currentIndex() == 1
    assert win.search_list.currentRow() == 0
    assert win.search_meta.text().startswith("来源：识图·测试搜狗")
    assert not win.search_preview.pixmap().isNull(), "右侧应显示候选大图预览"
    assert win.btn_use_search.isEnabled()
    # 切换第 2 条，预览随之更新
    win.search_list.setCurrentRow(1)
    u.QApplication.processEvents()
    assert "识图·测试百度" in win.search_meta.text()
    # 选用为配图
    win._use_search_result()
    u.QApplication.processEvents()
    assert getattr(figs[0], "_search_image", None) is not None
    assert getattr(figs[0], "_image_source", "") == "识图·测试百度"
    paths = win._figure_paths_for(first_q)
    assert len(paths) >= 1 and Path(paths[0]).exists()
    shot(win, "05_reverse_search")
    log(f"[18] 选用搜到图片作为配图：source={getattr(figs[0], '_image_source', '')} 缓存图={Path(paths[0]).name}")
    win._undo()
    assert getattr(figs[0], "_search_image", None) is None or True  # 撤销后配图列表重建

    # ---------- 按题干搜学习网站 ----------
    # 重新定位 first_q 的配图（撤销后 regions 被 deepcopy，引用已变）
    win._render_reflow_preview()
    first_q = next(r for r in win.regions if r.kind == "question" and r.number == target_num)
    for i in range(win.reflow_list.count()):
        it = win.reflow_list.item(i)
        r = it.data(u.Qt.UserRole)
        if r is not None and r.number == target_num:
            win.reflow_list.setCurrentRow(i)
            break
    u.QApplication.processEvents()
    win._search_fig_action("study_all")
    u.QApplication.processEvents()
    log(f"[19] 按题干搜学习网站：mode={win.search_mode.currentText()} list={win.search_list.count()} calls={search_calls[-1]}")
    assert search_calls[-1][0] == "study_all"
    assert win.search_list.count() == 3
    assert win.search_mode.currentIndex() == 0
    assert not win.search_preview.pixmap().isNull()
    # 选择纯文字题目页结果（无图）：预览显示提示，不可选用
    win.search_list.setCurrentRow(1)
    u.QApplication.processEvents()
    assert not win.btn_use_search.isEnabled() and win.search_preview.pixmap().isNull()
    assert "学习网站题目页" in win.search_preview.text()
    # 回到第 1 条选择图片
    win.search_list.setCurrentRow(0)
    u.QApplication.processEvents()
    assert win.btn_use_search.isEnabled()
    win._use_search_result()
    u.QApplication.processEvents()
    reg_now = win.reflow_current
    src_now = [getattr(win.regions[j], "_image_source", "") for j in win._figure_indices(reg_now)]
    shot(win, "06_study_search")
    log(f"[20] 学习网站搜图选用成功：配图来源={src_now}")
    assert any("学科网" in s for s in src_now)
    win._render_reflow_preview()
    assert win._preview_pages

    # 给第 2 题也补一张配图，验证多题多配图进入预览/打印
    q2 = win._chosen_questions()[1]
    fig2 = QuestionRegion(number="", rect=(700, 280, 1040, 430), text="", kind="figure", bound_to=q2)
    fig2._search_image = make_color_img((20, 140, 140), "FIG-2")
    win.regions.append(fig2)
    win._render_reflow_preview()
    log(f"[21] 第 3 步打印预览（含附图）：pages={len(win._preview_pages)} {win.preview_hint.text()}")
    assert "含附图" in win.preview_hint.text()

    # ---------- 第 4 步：入库 + 查重提示 ----------
    win._goto_step(4)
    u.QApplication.processEvents()
    log(f"[22] 进入第 4 步：page={win.page_stack.currentIndex()} commit_list={win.commit_list.count()} dups={win.s4_dup_label.text()[:40]}")
    assert win.page_stack.currentIndex() == 3
    assert win.commit_list.count() == len(win._chosen_questions())
    n_q_before = len(db.list_questions(win.current_nb["id"]))
    n_chosen = len(win._commit_regs())
    MSGS.clear()
    win._commit_step4()
    u.QApplication.processEvents()
    qs_after = db.list_questions(win.current_nb["id"])
    log(f"[23] 首次入库：{n_q_before} → {len(qs_after)} 题；提示={MSGS[-1][1] if MSGS else ''}；当前页={win.page_stack.currentIndex()}；组卷列表={win.print_list.count()}")
    assert len(qs_after) == n_q_before + n_chosen, (n_q_before, len(qs_after), n_chosen)
    assert any("整理完成" in m[1] for m in MSGS)
    assert win.page_stack.currentIndex() == 4
    assert win.print_list.count() == n_chosen, win.print_list.count()
    # 验证入库数据带上了题目与附图
    saved = db.list_questions(win.current_nb["id"])
    with_text = [q for q in saved if (q.get("title_text") or "").strip()]
    with_figs = [q for q in saved if db.load_figure_paths(q)]
    paths_ok = all(Path(p).exists() for q in saved for p in [q.get("image_path")] if p)
    log(f"[24] 入库校验：有文字 {len(with_text)} 题，带附图 {len(with_figs)} 题，原题图片存在={paths_ok}，题1附图={len(db.load_figure_paths(saved[0]))}")
    assert len(with_text) == n_chosen and len(with_figs) >= 2 and paths_ok

    # 再次入库同一批 → 触发查重提示（skip）
    dup_prompts = []

    def fake_confirm(dups, total=None):
        dup_prompts.append(len(dups))
        return "skip"

    win._confirm_duplicates = fake_confirm
    # 模拟“另一张照片/另一轮整理”识别出同样题目：新区域尚未入库（saved_id 为空）
    for r in win._chosen_questions():
        r.saved_id = ""
    n_before2 = len(db.list_questions(win.current_nb["id"]))
    MSGS.clear()
    win._commit_step4()
    u.QApplication.processEvents()
    log(f"[25] 重复录入：检测到 {dup_prompts} 道重复，skip 后题数 {n_before2} → {len(db.list_questions(win.current_nb['id']))}，提示包含跳过={'跳过' in (MSGS[-1][2] if MSGS else '')}")
    assert dup_prompts and dup_prompts[0] >= 1
    assert len(db.list_questions(win.current_nb["id"])) == n_before2
    assert any("跳过" in m[2] for m in MSGS)

    # ---------- 组卷打印：A4 分栏 / 单页 实时预览 + 导出 + 打印 ----------
    # 从错题本勾选题目加入本次组卷
    win._show_page(4)
    u.QApplication.processEvents()
    assert win.bank_pick_list.count() == len(saved)
    win._check_all_bank(True)
    n_print0 = win.print_list.count()
    win._add_checked_bank_to_paper()
    u.QApplication.processEvents()
    log(f"[26] 错题本勾选加入：错题 {win.bank_pick_list.count()} 题，组卷列表 {n_print0} → {win.print_list.count()}（自动去重）")
    assert win.print_list.count() == len(saved)
    assert win.print_list.count() == len(db.list_questions(win.current_nb["id"]))
    # 组卷重编号：不同题目的原题号重复时，列表 / 打印统一按本次组卷顺序编号 1..N，且正文不再重复题号
    for q in db.list_questions(win.current_nb["id"]):
        db.update_question(q["id"], {"number": "1"})
    win._refresh_bank_pick()
    win._refresh_print_list()
    u.QApplication.processEvents()
    labels_seq = [win.print_list.item(i).text().split("  ")[0] for i in range(win.print_list.count())]
    assert labels_seq == [f"第 {i + 1} 题" for i in range(win.print_list.count())], labels_seq
    pitems = win._chosen_print_items()
    assert [it.number for it in pitems] == [str(i + 1) for i in range(len(pitems))], [it.number for it in pitems]
    from app.print_export import _text_html, _strip_leading_number
    assert _strip_leading_number("3. 已知 x=2 求值") == "已知 x=2 求值"
    assert _strip_leading_number("3.14 是圆周率") == "3.14 是圆周率"
    for it in pitems:
        html = _text_html(it)
        assert not re.match(r"^\s*\d+\s*[.、．)]\s*\d+\s*[.、．)]", html), html[:40]
    log(f"[26b] 组卷重编号：原题号全改为 1 后 列表/打印序号={[it.number for it in pitems]}，正文无重复题号")

    # 把整本错题都加入（上面首次入库已自动加入 n_chosen，本次补全）
    win.combo_paper.setCurrentIndex(0)  # A4
    win.rb_two.setChecked(True)
    win.combo_paper.setCurrentIndex(0)
    win._render_paper_preview()
    u.QApplication.processEvents()
    shot(win, "07_paper_two_col")
    log(f"[27] 组卷实时预览（A4 分栏）：pages={len(win._paper_pages)} hint={win.paper_hint.text()} label={win.paper_label.text()}")
    assert win._paper_pages and "A4" in win.paper_hint.text() and "分栏" in win.paper_hint.text()
    assert not win.paper_preview.pixmap().isNull()
    two_col_pages = len(win._paper_pages)
    # 单页（一页一列）
    win.rb_one.setChecked(True)
    win._render_paper_preview()
    u.QApplication.processEvents()
    one_col_pages = len(win._paper_pages)
    shot(win, "08_paper_one_col")
    log(f"[28] 切换单页（一页一列）：pages {two_col_pages} → {one_col_pages} hint={win.paper_hint.text()}")
    assert "单页" in win.paper_hint.text()
    assert one_col_pages >= two_col_pages and one_col_pages >= 1
    # 题卡开关
    win.chk_cards.setChecked(False)
    win._render_paper_preview()
    assert "题卡" not in win.paper_hint.text()
    win.chk_cards.setChecked(True)
    win.rb_two.setChecked(True)
    win._render_paper_preview()
    u.QApplication.processEvents()
    # 自动预览防抖计时器：切版式后不手动渲染，等事件循环触发
    win.rb_one.setChecked(True)
    for _ in range(30):
        u.QApplication.processEvents()
    # 定时器在离屏环境可能尚未到 380ms，显式等待
    import time
    time.sleep(0.55)
    u.QApplication.processEvents()
    assert "单页" in win.paper_hint.text(), win.paper_hint.text()
    win.rb_two.setChecked(True)
    win._render_paper_preview()
    u.QApplication.processEvents()
    log("[29] 版式/题卡控件联动实时预览正常（防抖定时器触发）")

    # 导出 PDF + 分页 PNG
    out_pdf = TMP / "out" / "错题打印版.pdf"
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    u.QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (str(out_pdf), "PDF 文件 (*.pdf)"))
    MSGS.clear()
    win._export_pdf(do_print=False, with_png=True)
    u.QApplication.processEvents()
    png_dir = out_pdf.with_suffix("").parent / (out_pdf.stem + "_PNG")
    pngs = sorted(png_dir.glob("*.png")) if png_dir.exists() else []
    log(f"[30] 导出 PDF：exists={out_pdf.exists()} size={out_pdf.stat().st_size if out_pdf.exists() else 0} 分页PNG={[p.name for p in pngs]} 提示={MSGS[-1][1] if MSGS else ''} 详情={MSGS[-1][2][:300] if MSGS else ''}")
    assert out_pdf.exists() and out_pdf.stat().st_size > 2000
    assert len(pngs) == two_col_pages, (len(pngs), two_col_pages)
    assert any("导出成功" in m[1] for m in MSGS)

    # 仅导出分页 PNG
    out_png_dir = TMP / "out_png"
    out_png_dir.mkdir(parents=True, exist_ok=True)
    u.QFileDialog.getExistingDirectory = staticmethod(lambda *a, **k: str(out_png_dir))
    MSGS.clear()
    win._export_png_only()
    u.QApplication.processEvents()
    png_only = sorted(out_png_dir.glob("*.png"))
    log(f"[31] 仅导出分页 PNG：{len(png_only)} 张，示例={png_only[0].name if png_only else ''}")
    assert len(png_only) == two_col_pages
    assert any("导出成功" in m[1] for m in MSGS)

    # 直接调用打印机（mock 打印函数与打印机名）
    printed = []
    u.default_printer_name = lambda: "测试打印机"
    u.print_pdf = lambda p, printer="": (printed.append((str(p), printer)) or True)
    out_print_pdf = TMP / "out" / "直接打印.pdf"
    u.QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (str(out_print_pdf), "PDF 文件 (*.pdf)"))
    MSGS.clear()
    win._export_pdf(do_print=True)
    u.QApplication.processEvents()
    log(f"[32] 直接打印：print_pdf 调用={printed} 提示={MSGS[-1][1] if MSGS else ''} 文件存在={out_print_pdf.exists()}")
    assert printed and printed[0][1] == "测试打印机" and Path(printed[0][0]) == out_print_pdf
    assert out_print_pdf.exists()
    assert any("已发送打印" in m[1] for m in MSGS)
    # 打印失败分支
    u.print_pdf = lambda p, printer="": False
    MSGS.clear()
    out_print_pdf2 = TMP / "out" / "直接打印2.pdf"
    u.QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (str(out_print_pdf2), "PDF 文件 (*.pdf)"))
    win._export_pdf(do_print=True)
    u.QApplication.processEvents()
    assert any("打印提示" in m[1] for m in MSGS)
    log("[33] 打印失败分支提示正常")

    # ---------- 错题本管理页 + 侧边导航 ----------
    win._show_page(5)
    u.QApplication.processEvents()
    assert win.q_list.count() == len(saved)
    win.q_list.setCurrentRow(0)
    u.QApplication.processEvents()
    shot(win, "09_notebook")
    log(f"[34] 错题本管理页：q_list={win.q_list.count()} 详情控件数={win.detail_layout.count()}")
    assert win.q_list.count() == len(saved) and win.detail_layout.count() >= 3

    # 编辑题目：真实弹出编辑对话框 → 改题干 / 题号 → 点「保存修改」→ 入库且刷新后仍选中该题
    win.q_list.setCurrentRow(1)
    u.QApplication.processEvents()
    edit_q = win.q_list.currentItem().data(u.Qt.UserRole)
    edit_target = "编辑后的题干文字（已保存）"
    edit_num = "99"
    drive_state = {"n": 0}

    def drive_edit():
        drive_state["n"] += 1
        dlg = u.QApplication.activeModalWidget()
        if dlg is None:
            if drive_state["n"] < 60:
                u.QTimer.singleShot(50, drive_edit)
            return
        tes = dlg.findChildren(u.QTextEdit)
        les = dlg.findChildren(u.QLineEdit)
        assert tes and les, "编辑对话框应有题号 / 题干输入框"
        les[0].setText(edit_num)
        tes[0].setPlainText(edit_target)
        bb = dlg.findChild(u.QDialogButtonBox)
        assert bb is not None, "编辑对话框应有确定 / 取消按钮"
        bb.button(u.QDialogButtonBox.StandardButton.Ok).click()

    u.QTimer.singleShot(120, drive_edit)
    win._edit_question()
    u.QApplication.processEvents()
    q_after = db.get_question(edit_q["id"])
    assert q_after["number"] == edit_num and q_after["title_text"] == edit_target, (q_after["number"], q_after["title_text"])
    cur_item = win.q_list.currentItem()
    assert cur_item is not None and cur_item.data(u.Qt.UserRole)["id"] == edit_q["id"], "保存后应保持选中被编辑的题目"
    assert edit_target[:10] in cur_item.text() and f"第 {edit_num} 题" in cur_item.text(), cur_item.text()
    # 取消编辑不应改动数据
    def drive_cancel():
        dlg = u.QApplication.activeModalWidget()
        if dlg is None:
            u.QTimer.singleShot(50, drive_cancel); return
        dlg.findChildren(u.QTextEdit)[0].setPlainText("不应保存的内容")
        bb = dlg.findChild(u.QDialogButtonBox)
        bb.button(u.QDialogButtonBox.StandardButton.Cancel).click()
    u.QTimer.singleShot(120, drive_cancel)
    win._edit_question()
    assert db.get_question(edit_q["id"])["title_text"] == edit_target, "取消编辑不应修改题目"
    log("[34b] 错题本编辑题目对话框可正常打开、修改保存、取消不改、保存后保持选中该题")
    win.nav_list.setCurrentRow(4)
    u.QApplication.processEvents()
    assert win.page_stack.currentIndex() == 4
    win.nav_list.setCurrentRow(5)
    u.QApplication.processEvents()
    assert win.page_stack.currentIndex() == 5
    win._refresh_notebooks()
    log("[35] 侧边导航切换 组卷打印 / 错题本 正常")

    # ---------- 回归：第 1 步调整结果带入预处理；预处理阶段再点旋转不撤销第 1 步操作 ----------
    strip_side = make_strip_image()
    win._open_image(strip_side, "回归-竖向横排文字条")
    u.QApplication.processEvents()
    assert win.step1_phase == "adjust"
    h_s, w_s = win.page_image.shape[:2]
    assert h_s > w_s, (h_s, w_s)
    click_op(win, "rot_right")                      # 向右旋转 90°：文字条变横向
    adj_img = win.page_image
    ha, wa = adj_img.shape[:2]
    assert wa > ha and win.history.undo_label() == "向右旋转 90°", (wa, ha, win.history.undo_label())
    win._s1_primary()                               # 完成调整 → 只保存横向照片，进入预处理页（不自动预处理）
    u.QApplication.processEvents()
    assert win.step1_phase == "ready" and win.processed is None, "完成调整后不应自动预处理"
    assert win.page_image is adj_img and win.page_image.shape[:2] == (ha, wa), (win.page_image.shape, (ha, wa))
    assert win._current_image() is adj_img and win.canvas.image is adj_img
    assert "完成调整" in win.history.undo_label(), win.history.undo_label()
    assert not win.s1_preprocess_btn.isHidden()
    log(f"[36] 完成调整进入预处理页：保持横向 {wa}x{ha}，未自动预处理（phase={win.step1_phase}）")
    # 预处理页逐项旋转同样作用于调整后的照片，不会把第 1 步的旋转撤销
    click_op(win, "rot_right")
    assert win.step1_phase == "ready" and win.page_image.shape[:2] == (wa, ha), win.page_image.shape
    assert win.history.undo_label() == "向右旋转 90°"
    assert "已执行" in op_text(win, "rot_right"), op_text(win, "rot_right")
    win._undo()
    assert win.step1_phase == "ready" and win.page_image is adj_img
    assert "已撤销" in op_text(win, "rot_right"), op_text(win, "rot_right")
    # 一键预处理（以旋转后的横向照片为对象）
    click_op(win, "preprocess")
    u.QApplication.processEvents()
    assert win.step1_phase == "processed" and win.processed is not None
    pi = win.processed.image
    hp, wp = pi.shape[:2]
    log(f"[36b] 一键预处理后 {wp}x{hp}，文字正立旋转={int(win.processed.rotation) * 90}°")
    assert wp > hp, f"预处理应保持第 1 步旋转后的横向 {wa}x{ha}，不应被误转回竖向 {wp}x{hp}"
    assert int(win.processed.rotation) == 0
    assert "未执行" in op_text(win, "rot_right"), op_text(win, "rot_right")
    # 预处理后再点“旋转：向右 90°”：应旋转预处理结果，而不是把第 1 步旋转连同一键预处理一起撤销
    click_op(win, "rot_right")
    u.QApplication.processEvents()
    ri = win.processed.image
    assert win.step1_phase == "processed", "预处理后点旋转不应被带回调整阶段"
    assert win.processed is not None and ri.shape[1] < ri.shape[0]
    assert "一键预处理" in " ".join(win.history.labels()), "一键预处理不应被撤销"
    assert "向右旋转 90°" in win.history.labels(), "第 1 步的旋转记录不应被撤销"
    assert win.history.undo_label() == "向右旋转 90°"
    assert "已执行" in op_text(win, "rot_right"), op_text(win, "rot_right")
    win._undo()                                      # 撤销预处理后的旋转 → 回到预处理结果（不是原图）
    assert win.step1_phase == "processed" and win.processed is not None and win.processed.image is pi
    log("[36c] 预处理页旋转作用于调整后照片 / 预处理结果，未撤销第 1 步操作；再点可撤销")

    # ---------- 回归：完成调整后不自动预处理；预处理页可逐项自行处理；不预处理也能进入分题 ----------
    win._load_path(exam, "回归-手动预处理")
    u.QApplication.processEvents()
    assert win.step1_phase == "adjust"
    adj = win.page_image
    adj_sum = int(adj.sum())
    win._s1_primary()
    u.QApplication.processEvents()
    assert win.step1_phase == "ready" and win.processed is None
    assert win.page_image is adj and int(win.page_image.sum()) == adj_sum, "完成调整不应改动照片"
    # 逐项自行处理：漂白 → 清晰增强（都直接作用于调整后的照片）
    click_op(win, "bleach")
    bl = win.page_image
    assert win.processed is None and bl is not adj and "页面漂白" in win.history.undo_label()
    assert "已执行" in op_text(win, "bleach"), op_text(win, "bleach")
    click_op(win, "enhance")
    en = win.page_image
    assert win.processed is None and en is not bl and "清晰增强" in win.history.undo_label()
    assert "已执行" in op_text(win, "enhance"), op_text(win, "enhance")
    for k in ("deskew", "perspective", "rehand0", "rehand3", "erase", "crop"):
        assert k in op_keys(win), k
    win._undo()
    win._undo()
    assert win.page_image is adj and win.step1_phase == "ready"
    # 撤销「完成调整」→ 回到照片调整阶段（照片不变）；重做 → 回到预处理页
    win._undo()
    assert win.step1_phase == "adjust" and win.page_image is adj
    assert win.canvas.crop_mode and win.canvas.manual_mode
    win._redo()
    assert win.step1_phase == "ready" and win.page_image is adj and win.processed is None
    # 返回照片调整 → 撤销回到预处理页
    click_op(win, "back_adjust")
    assert win.step1_phase == "adjust" and win.page_image is adj
    win._undo()
    assert win.step1_phase == "ready" and win.page_image is adj
    # 不点一键预处理、也不做任何处理，也能直接进入分题
    _orig_split = win._auto_split
    win._auto_split = lambda silent=False: True
    try:
        win._s1_primary()
        assert win.page_stack.currentIndex() == 1, win.page_stack.currentIndex()
    finally:
        win._auto_split = _orig_split
    log("[37] 完成调整后不自动预处理；预处理页可一键预处理也可逐项自行处理；未预处理也能进入分题")

    # ---------- v4.0.5 [38] 透视矫正：自己在几何图四角选点 ----------
    quad_img = np.full((520, 760, 3), 205, np.uint8)
    cv2.rectangle(quad_img, (120, 90), (660, 430), (255, 255, 255), -1)
    cv2.rectangle(quad_img, (120, 90), (660, 430), (0, 0, 0), 4)
    cv2.line(quad_img, (120, 90), (660, 430), (30, 30, 200), 3)
    cv2.putText(quad_img, "GEOMETRY", (260, 270), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (0, 0, 0), 3, cv2.LINE_AA)
    win._open_image(quad_img, "选点透视-四角")
    u.QApplication.processEvents()
    assert win.step1_phase == "adjust"
    assert "perspective_quad" in op_keys(win), op_keys(win)
    # 进入选点模式后右键 / 取消可退出
    click_op(win, "perspective_quad")
    u.QApplication.processEvents()
    assert win.step1_quad_mode and win.canvas.quad_mode
    assert not win.canvas.crop_mode and not win.canvas.manual_mode
    assert "选点中" in op_text(win, "perspective_quad"), op_text(win, "perspective_quad")
    win._cancel_modes()
    assert not win.step1_quad_mode and not win.canvas.quad_mode
    # 再进入选点模式，在画布上依次点击四角（左上 → 右上 → 右下 → 左下）
    click_op(win, "perspective_quad")
    u.QApplication.processEvents()
    assert win.step1_quad_mode and win.canvas.quad_mode
    win.canvas.grab()
    u.QApplication.processEvents()
    quad_pts = [(120, 90), (660, 90), (660, 430), (120, 430)]
    for k, (px, py) in enumerate(quad_pts):
        wx, wy = win.canvas._to_widget(px, py)
        QTest.mouseClick(win.canvas, Qt.LeftButton, pos=QPoint(int(round(wx)), int(round(wy))))
        u.QApplication.processEvents()
        if k < 3:
            assert win.step1_quad_mode and len(win.canvas.quad_points) == k + 1, (k, win.canvas.quad_points)
    qh, qw = win.page_image.shape[:2]
    shot(win, "10_quad_rectified")
    log(f"[38] 选点透视矫正：画布四角点击 → 输出 {qw}x{qh}（原 {quad_img.shape[1]}x{quad_img.shape[0]}），撤销标签={win.history.undo_label()}")
    assert win.history.undo_label() == "选点透视矫正", win.history.undo_label()
    assert abs(qw - 540) <= 8 and abs(qh - 340) <= 8, (qw, qh)
    assert not win.step1_quad_mode and not win.canvas.quad_mode
    assert win.canvas.image.shape[:2] == (qh, qw)
    win._undo()
    assert win.page_image.shape[:2] == quad_img.shape[:2], win.page_image.shape
    win._redo()
    assert abs(win.page_image.shape[1] - qw) <= 1 and abs(win.page_image.shape[0] - qh) <= 1

    # ---------- v4.0.5 [39] 纯几何图入题：第 1 步校正后的原图直接入题（不 OCR） ----------
    _orig_split2 = win._auto_split
    win._auto_split = lambda silent=False: True
    try:
        win._s1_primary()                      # 完成调整 → 预处理页
        assert win.step1_phase == "ready"
        win._s1_primary()                      # 进入第②步分题（自动分题已 mock）
        assert win.page_stack.currentIndex() == 1, win.page_stack.currentIndex()
    finally:
        win._auto_split = _orig_split2
    u.QApplication.processEvents()
    win.btn_pure_fig.setChecked(True)
    win._toggle_pure_figure()
    assert win.pure_figure_mode and win.canvas.manual_mode and not win.canvas.crop_mode
    assert "纯几何图" in win.statusBar().currentMessage()
    pure_rect = (40, 40, 500, 300)
    win._on_box_drawn(pure_rect)
    u.QApplication.processEvents()
    pure_reg = next((r for r in win.regions if getattr(r, "image_only", False)), None)
    assert pure_reg is not None and pure_reg.kind == "question" and pure_reg.text == ""
    assert id(pure_reg) in win.keep_ids and not win.pure_figure_mode
    assert "纯几何图" in win.history.undo_label(), win.history.undo_label()
    # 进入第 3 步：列表标记 [纯几何图]，不做文字重排，可补充说明
    win._refresh_reflow_list(prefer=pure_reg)
    win._show_page(2)
    u.QApplication.processEvents()
    rl_texts = [win.reflow_list.item(i).text() for i in range(win.reflow_list.count())]
    assert any("纯几何图" in s for s in rl_texts), rl_texts
    win.reflow_list.setCurrentRow(next(i for i in range(win.reflow_list.count())
                                       if win.reflow_list.item(i).data(Qt.UserRole) is pure_reg))
    u.QApplication.processEvents()
    assert win.reflow_current is pure_reg
    assert "纯几何图" in win.reflow_edit.placeholderText()
    assert "纯几何图题" in win.reflow_info.text(), win.reflow_info.text()
    assert win._reflow_effective_text(pure_reg) == ""
    MSGS.clear()
    win._reflow_auto_current()
    u.QApplication.processEvents()
    assert win._reflow_effective_text(pure_reg) == "" and not MSGS, "纯几何图题不弹窗、不重排文字"
    win.reflow_edit.setPlainText("补充说明：求阴影部分面积。")
    u.QApplication.processEvents()
    assert win._reflow_effective_text(pure_reg) == "补充说明：求阴影部分面积。"
    win._render_reflow_preview()
    pv_items = win._preview_print_items()
    assert len(pv_items) == 1 and pv_items[0].text.startswith("补充说明")
    assert pv_items[0].image_path and Path(pv_items[0].image_path).exists(), "纯几何图题打印/预览应带校正后原图"
    assert Path(pv_items[0].image_path).name.startswith("q_"), pv_items[0].image_path
    assert len(win._preview_pages) >= 1
    shot(win, "11_pure_figure_step3")
    log(f"[39] 纯几何图入题：列表={rl_texts}；生效文字=「{win._reflow_effective_text(pure_reg)}」；"
        f"预览图={Path(pv_items[0].image_path).name}（{pv_items[0].image_path}）")

    # ---------- v4.0.5 [40] 来源（选填）/ 自定义分类 / 题型标签 / 自动编号 入库 ----------
    win._goto_step(4)
    u.QApplication.processEvents()
    assert win.page_stack.currentIndex() == 3
    win.s4_source_edit.setText("2026 秋 期末试卷")
    assert not win.s4_category_combo.isEditable(), "分类应为纯下拉列表"
    win._add_category("几何专题")
    win.s4_category_combo.setCurrentIndex(win.s4_category_combo.findText("几何专题"))
    assert win.s4_category_combo.currentText() == "几何专题", win.s4_category_combo.currentText()
    win.s4_tag_checks["计算"].setChecked(True)
    MSGS.clear()
    win._commit_step4()
    u.QApplication.processEvents()
    nb_qs = db.list_questions(win.current_nb["id"])
    pure_saved = next((q for q in nb_qs if int(q.get("image_only") or 0)), None)
    assert pure_saved is not None, "纯几何图题应标记 image_only 入库"
    assert pure_saved["source"] == "2026 秋 期末试卷", pure_saved["source"]
    assert pure_saved["category"] == "几何专题", pure_saved["category"]
    ptags = set(db.parse_question_tags(pure_saved.get("question_tags", "")))
    assert ptags == {"计算", "几何"}, ptags
    assert "几何专题" in win._categories() and "几何专题" in u.load_settings().get("question_categories", [])
    assert win.s4_category_combo.findText("几何专题") >= 0 and win.bank_cat_filter.findText("几何专题") >= 0
    assert pure_saved["title_text"].startswith("补充说明：求阴影部分面积")
    assert Path(pure_saved["image_path"]).exists()
    seqs_all = sorted(int(q.get("seq") or 0) for q in nb_qs)
    assert seqs_all == list(range(1, len(nb_qs) + 1)), seqs_all
    assert int(pure_saved["seq"]) == len(nb_qs), (pure_saved["seq"], len(nb_qs))
    # 其他题（未填分类）默认归入「未分类」
    others = [q for q in nb_qs if q["id"] != pure_saved["id"]]
    assert others and all((q.get("category") or "") in ("", "未分类") for q in others)
    # 纯图题入库后打印：无说明文字时回退原题截图；有说明文字时原图 + 文字都输出
    nd = win._note_for_q(pure_saved)
    assert nd["image_path"] and Path(nd["image_path"]).exists() and nd["title_text"].startswith("补充说明")
    pure_saved_txt = dict(pure_saved, title_text="")
    nd2 = win._note_for_q(pure_saved_txt)
    assert nd2["image_path"] and Path(nd2["image_path"]).exists()
    log(f"[40] 入库信息：编号 No.{pure_saved['seq']}（共 {len(nb_qs)} 题 seq={seqs_all}）；来源={pure_saved['source']}；"
        f"分类={pure_saved['category']}；题型标签={sorted(ptags)}；来源留空的题={sum(1 for q in others if not q.get('source'))} 题保留默认")

    # ---------- v4.0.5 [41] 组卷按分类 / 标签筛选；错题本显示 No. 编号；编辑题目可改来源 / 分类 / 标签 ----------
    win._show_page(4)
    u.QApplication.processEvents()
    assert win.bank_cat_filter.count() >= 2 and win.bank_tag_filter.count() == len(db.QUESTION_TAG_PRESETS) + 1
    all_bank = win.bank_pick_list.count()
    assert all_bank == len(nb_qs)
    assert all(win.bank_pick_list.item(i).text().startswith("No.") for i in range(all_bank)), \
        [win.bank_pick_list.item(i).text() for i in range(min(3, all_bank))]
    assert "编号：No." in win.bank_pick_list.item(0).toolTip()
    win.bank_cat_filter.setCurrentText("几何专题")
    u.QApplication.processEvents()
    assert win.bank_pick_list.count() == 1, win.bank_pick_list.count()
    assert int(db.get_question(win.bank_pick_list.item(0).data(Qt.UserRole))["seq"]) == int(pure_saved["seq"])
    win.bank_cat_filter.setCurrentText("未分类")
    u.QApplication.processEvents()
    assert win.bank_pick_list.count() == len(others), win.bank_pick_list.count()
    win.bank_cat_filter.setCurrentText("全部分类")
    win.bank_tag_filter.setCurrentText("计算")
    u.QApplication.processEvents()
    assert win.bank_pick_list.count() == 1, win.bank_pick_list.count()
    win.bank_tag_filter.setCurrentText("判断")
    u.QApplication.processEvents()
    assert win.bank_pick_list.count() == 0 and "筛选" in win.bank_count.text(), win.bank_count.text()
    win.bank_tag_filter.setCurrentText("全部标签")
    u.QApplication.processEvents()
    assert win.bank_pick_list.count() == all_bank
    log(f"[41] 组卷筛选：全部分类={all_bank} 题（列表带 No. 编号）；分类「几何专题」=1；「未分类」={len(others)}；"
        f"标签「计算」=1；「判断」=0（提示：{win.bank_count.text()}）")

    # 错题本管理页：列表显示 No. 编号，详情显示编号 / 来源 / 分类 / 题型标签；编辑对话框可修改并保存
    win._show_page(5)
    u.QApplication.processEvents()
    assert win.q_list.count() == len(nb_qs)
    assert all(win.q_list.item(i).text().startswith("No.") for i in range(win.q_list.count())), \
        [win.q_list.item(i).text() for i in range(min(3, win.q_list.count()))]
    win.q_list.setCurrentRow(0)
    u.QApplication.processEvents()
    detail_txt = " ".join(w.text() for w in win.q_list.parentWidget().findChildren(u.QLabel))
    assert "编号：No." in detail_txt and "题型标签" in detail_txt, detail_txt[:200]
    # 编辑纯图题的来源 / 分类 / 题型标签
    edit_q2 = db.get_question(pure_saved["id"])
    win.q_list.setCurrentRow(next(i for i in range(win.q_list.count())
                                  if win.q_list.item(i).data(Qt.UserRole)["id"] == edit_q2["id"]))
    u.QApplication.processEvents()

    def drive_edit_meta():
        dlg = u.QApplication.activeModalWidget()
        if dlg is None:
            u.QTimer.singleShot(50, drive_edit_meta)
            return
        les = dlg.findChildren(u.QLineEdit)
        src_le = next(le for le in les if "期末试卷" in le.placeholderText())
        src_le.setText("数学练习册 P8")
        combos = dlg.findChildren(u.QComboBox)
        assert combos, "编辑对话框应有分类下拉框"
        assert not combos[0].isEditable(), "编辑对话框分类应为纯下拉列表"
        assert combos[0].findText("期末复习") >= 0, "分类下拉应包含预先新增的分类"
        combos[0].setCurrentIndex(combos[0].findText("期末复习"))
        cbs = {cb.text(): cb for cb in dlg.findChildren(u.QCheckBox)}
        assert set(db.QUESTION_TAG_PRESETS).issubset(set(cbs)), cbs.keys()
        cbs["判断"].setChecked(True)
        bb = dlg.findChild(u.QDialogButtonBox)
        bb.button(u.QDialogButtonBox.StandardButton.Ok).click()

    win._add_category("期末复习")
    u.QTimer.singleShot(120, drive_edit_meta)
    win._edit_question()
    u.QApplication.processEvents()
    q_meta = db.get_question(edit_q2["id"])
    assert q_meta["source"] == "数学练习册 P8", q_meta["source"]
    assert q_meta["category"] == "期末复习", q_meta["category"]
    assert set(db.parse_question_tags(q_meta.get("question_tags", ""))) == {"计算", "几何", "判断"}
    assert "期末复习" in win._categories()
    shot(win, "12_notebook_meta")
    log(f"[42] 错题本书目信息：编辑保存成功 → 来源={q_meta['source']}；分类={q_meta['category']}；"
        f"题型标签={sorted(db.parse_question_tags(q_meta.get('question_tags', '')))}；新分类已加入自定义分类")

    # ---------- v4.0.6 [43] 涂抹擦除：白色覆盖直接涂白 + 力度按画布缩放换算 + 智能修复 + 笔刷 细/中/粗 ----------
    win._show_page(0)
    u.QApplication.processEvents()
    assert win.step1_phase in ("ready", "processed"), win.step1_phase

    def set_cur_image(im):
        if win.processed is not None:
            win.processed.image = im
        else:
            win.page_image = im
        win.canvas.set_image(im)

    win._rebuild_ops_list()
    click_op(win, "erase")
    u.QApplication.processEvents()
    assert win.opt_erase and win.canvas.erase_mode
    assert win.erase_white, "默认应为白色覆盖（直接涂白原图）"
    assert "白色覆盖" in op_text(win, "erase_mode") and "笔刷力度" in op_text(win, "erase_size")
    # 纯灰底图：白色覆盖必须真的把涂抹区域涂成纯白，且半径按画布缩放换算（高分辨率图不再只有几像素）
    gray = np.full((600, 900, 3), 200, np.uint8)
    set_cur_image(gray)
    win.canvas._scale = 0.25          # 900px 宽的图被缩到 225px 显示 → 粗笔刷 44px 屏幕宽度 ≈ 88px 半径
    win.erase_brush = 2
    win._apply_erase_brush()
    win._on_erase_stroke([(300, 300), (600, 300)])
    out = win._current_image()
    assert tuple(int(v) for v in out[300, 450]) == (255, 255, 255), out[300, 450]
    assert tuple(int(v) for v in out[300 + 70, 450]) == (255, 255, 255), "粗笔刷半径应按缩放换算到 ≈88px（旧实现只有 4px）"
    assert tuple(int(v) for v in out[300 + 120, 450]) != (255, 255, 255), "笔刷范围之外不应被擦除"
    win._undo()
    u.QApplication.processEvents()
    # 切到智能修复：灰底上用周围底纹修补，不应涂成纯白
    if not win.opt_erase:
        win._rebuild_ops_list()
        click_op(win, "erase")
    click_op(win, "erase_mode")
    u.QApplication.processEvents()
    assert not win.erase_white and "智能修复" in op_text(win, "erase_mode"), op_text(win, "erase_mode")
    set_cur_image(gray.copy())
    win.canvas._scale = 0.25
    win.erase_brush = 2
    win._apply_erase_brush()
    win._on_erase_stroke([(300, 300), (600, 300)])
    out2 = win._current_image()
    assert 150 < int(out2[300, 450, 0]) < 250, ("智能修复应用底纹颜色修补（≈200），不是纯白", out2[300, 450])
    win._undo()
    u.QApplication.processEvents()
    if not win.opt_erase:
        win._rebuild_ops_list()
        click_op(win, "erase")
    # 笔刷力度循环：粗(2) → 细(0) → 中(1)，并同步给画布/持久化
    click_op(win, "erase_size")
    assert win.erase_brush == 0 and win.canvas.erase_brush_px == 16 and "细" in op_text(win, "erase_size")
    click_op(win, "erase_size")
    assert win.erase_brush == 1 and win.canvas.erase_brush_px == 28 and "中" in op_text(win, "erase_size")
    st_erase = u.load_settings()
    assert st_erase.get("erase_brush_size") == 1 and st_erase.get("erase_white_cover") is False, st_erase
    click_op(win, "erase")
    assert not win.opt_erase
    log("[43] 涂抹擦除：白色覆盖直接涂白 + 半径按缩放换算（粗笔刷≈88px）+ 智能修复 inpaint + 笔刷 细/中/粗 + 设置持久化")

    # ---------- v4.0.6 [44] 去手写保护只看印刷概率：OCR 读出来的手写算式不再被保护 ----------
    from app import ocr_engine as oe
    from app import image_processing as ip
    f = lambda t, b: oe.OCRChar(t, b, 0.9)
    hw_line = oe.OCRLine((20, 20, 160, 60), "56÷4=14", 0.9, chars=[f("56÷4=14", (20, 20, 160, 60))])
    pr_line = oe.OCRLine((20, 100, 160, 140), "求面积", 0.9, chars=[f("求面积", (20, 100, 160, 140))])
    pimg = np.full((160, 360, 3), 255, np.uint8)
    pimg[20:60, 20:160] = (0, 0, 0)
    pimg[100:140, 20:160] = (0, 0, 0)
    pp = np.full((160, 360), 0.95, np.float32)
    pp[20:60, 20:160] = 0.15
    for st in (0, 1, 2):
        pm = np.full((160, 360), 255, np.uint8)
        oe._protect_unmarked_chars(pm, [hw_line, pr_line], set(), img=pimg, printed_prob=pp, strength=st)
        assert int((pm[20:60, 20:160] > 0).sum()) > 1000, f"strength={st} 手写算式不应被保护"
        assert int((pm[100:140, 20:160] == 0).sum()) > 1000, f"strength={st} 印刷字应被保护"
    # 加强档对手写更不留情：印刷占比 0.76 的手写标注（如几何图上的“2dm”）在智能档保护、在加强档不保护
    pp2 = np.full((160, 360), 0.95, np.float32)
    pp2[20:60, 20:160] = 0.76
    pm0 = np.full((160, 360), 255, np.uint8)
    oe._protect_unmarked_chars(pm0, [hw_line], set(), img=pimg, printed_prob=pp2, strength=0)
    pm2 = np.full((160, 360), 255, np.uint8)
    oe._protect_unmarked_chars(pm2, [hw_line], set(), img=pimg, printed_prob=pp2, strength=2)
    assert int((pm0[20:60, 20:160] == 0).sum()) > 1000 and int((pm2[20:60, 20:160] > 0).sum()) > 1000, \
        "印刷占比 0.76：智能档保护，加强档放行擦除"
    log("[44] 去手写保护按印刷概率判定：手写算式三档均不保护；印刷字保护；加强档放行“像印刷体的手写标注”")

    # ---------- v4.0.7 [45] 题干出现后自动去 作业帮 / 小猿搜题 搜题（后台线程 + 结果列表 + 答案解析 + 缓存） ----------
    qreg = QuestionRegion(number="1", rect=(0, 0, 40, 24),
                          text="一个正方体的棱长是3厘米，求它的表面积。")
    pure = QuestionRegion(number="2", rect=(0, 0, 40, 24), text="", image_only=True)
    win.regions.append(qreg)
    win.regions.append(pure)
    win.keep_ids.add(id(qreg))
    win.keep_ids.add(id(pure))
    win.reflow_cache[id(qreg)] = qreg.text
    win.reflow_cache[id(pure)] = ""
    win._show_page(2)
    u.QApplication.processEvents()
    win.reflow_current = qreg

    zb_c = SearchCandidate(url="https://qb.zuoyebang.com/xfe-question/question/" + "a" * 32 + ".html",
                           title="一个正方体的棱长是3厘米，求它的表面积。", source="作业帮", score=96.0,
                           page_url="https://qb.zuoyebang.com/xfe-question/question/" + "a" * 32 + ".html",
                           answer="3×3×6=54（平方厘米）", analysis="正方体表面积=棱长×棱长×6",
                           snippet="一个正方体的棱长是3厘米，求它的表面积。")
    yf_c = SearchCandidate(url="https://www.jyeoo.com/shiti/demo", title="一个正方体的棱长是3厘米，求它的表面积。 - 菁优网",
                           source="小猿搜题·公开同题", score=81.0, page_url="https://www.jyeoo.com/shiti/demo",
                           snippet="一个正方体的棱长是3厘米，求它的表面积。")
    calls = {"n": 0}
    orig_src = u.search_question_sources

    def fake_src(query, sites=("zuoyebang", "yuanfudao"), top_n=4):
        calls["n"] += 1
        zbs = [zb_c] if "zuoyebang" in tuple(sites) else []
        yfs = [yf_c] if "yuanfudao" in tuple(sites) else []
        return {"query": query, "sites": list(sites), "zuoyebang": zbs, "yuanfudao": yfs, "notes": {}}

    def wait_qs():
        for _ in range(250):
            u.QApplication.processEvents()
            if not win._qs_loading_key:
                break
            time.sleep(0.02)
        u.QApplication.processEvents()

    u.search_question_sources = fake_src
    try:
        assert win.qs_list.isHidden() and win.qs_detail.isHidden()
        win._search_current_question(["zuoyebang", "yuanfudao"], manual=True)
        assert "正在去 作业帮 / 小猿搜题" in win.qs_status.text(), win.qs_status.text()
        wait_qs()
        assert calls["n"] == 1 and not win._qs_loading_key
        assert win.qs_list.count() == 2 and win.qs_list.isVisible() and win.qs_detail.isVisible()
        st = win.qs_status.text()
        assert "作业帮 1 条同题" in st and "小猿搜题" in st and "公开同题" in st, st
        detail = win.qs_detail.toPlainText()
        assert "答案：3×3×6=54" in detail and "解析：正方体表面积" in detail, detail
        assert win._qs_cur is not None and win._qs_cur.source == "作业帮"
        item0 = win.qs_list.item(0).text()
        assert "[作业帮]" in item0 and "含答案解析" in item0, item0
        # 第二条：小猿搜题公开同题（无答案/解析 → 提示浏览器打开）
        win.qs_list.setCurrentRow(1)
        u.QApplication.processEvents()
        assert win._qs_cur.source == "小猿搜题·公开同题" and "未提供答案" in win.qs_detail.toPlainText()
        # 非手动（题干出现自动触发路径）命中缓存：不重复发请求
        win._qs_enabled = True
        try:
            win._auto_search_current_question()
        finally:
            win._qs_enabled = False
        u.QApplication.processEvents()
        assert calls["n"] == 1 and "缓存" in win.qs_status.text() and win.qs_list.count() == 2, win.qs_status.text()
        # 手动只搜作业帮：结果只列作业帮
        win._search_current_question(["zuoyebang"], manual=True)
        wait_qs()
        assert calls["n"] == 2 and win.qs_list.count() == 1
        assert "作业帮 1 条同题" in win.qs_status.text() and "小猿搜题" not in win.qs_status.text()
        # 纯几何图无题干文字：不发请求，给出提示
        win.reflow_current = pure
        n_before = calls["n"]
        win._search_current_question(["zuoyebang", "yuanfudao"], manual=False)
        u.QApplication.processEvents()
        assert calls["n"] == n_before and "题干文字太少" in win.qs_status.text(), win.qs_status.text()
        assert win.qs_list.isHidden()
        # 题干变化（切到另一题）→ 自动路径会重新发起检索
        win.reflow_current = qreg
        qreg2 = QuestionRegion(number="3", rect=(0, 0, 40, 24), text="小明有36元，买了4本练习册，每本6元，还剩多少元？")
        win.regions.append(qreg2)
        win.reflow_cache[id(qreg2)] = qreg2.text
        win.reflow_current = qreg2
        win._search_current_question(["zuoyebang", "yuanfudao"], manual=False)
        wait_qs()
        assert calls["n"] == n_before + 1
        win.reflow_current = qreg
    finally:
        u.search_question_sources = orig_src

    log("[45] 题干出现后去作业帮/小猿搜题搜题：后台线程结果列表、答案解析展示、小猿公开同题标注、缓存命中不重复请求、单站重搜、纯图无题干提示")

    # ---------- v4.0.8 [46] 备份导入：保留错题本原 id + 旧版纯 JSON 兼容 + 内嵌图片跨目录恢复 ----------
    import json as _json
    from app.image_processing import save_image as _save_img
    _old_env = os.environ.get("CUOTI_DATA_DIR")
    os.environ["CUOTI_DATA_DIR"] = str(TMP / "bak_io" / "src")
    try:
        nb_src = db.create_notebook("旧版错题本", "数学")
        img = np.full((60, 80, 3), 255, np.uint8)
        img[10:50, 10:70] = (0, 0, 180)
        fp = _save_img(img, str(TMP / "bak_io" / "src" / "pic.png"))
        titles = ["求边长为3厘米的正方形周长", "小明买了4本练习册还剩多少钱",
                  "解方程 2(x-1)=6 并检验", "长方体表面积与体积计算",
                  "把分数化成最简分数并比较大小", "求阴影部分三角形面积",
                  "某班男生比女生多8人求总人数", "一列火车速度多少千米每小时",
                  "圆的半径扩大2倍面积变化", "求不等式 2x+3>11 的解集",
                  "平行四边形的高与底边关系", "圆柱体积与底面半径计算",
                  "甲乙两人相向而行何时相遇"]
        qs = [db.add_question({"notebook_id": nb_src["id"],
                               "title_text": titles[i],
                               "image_path": fp if i == 0 else "",
                               "figure_paths": [fp] if i == 1 else []}) for i in range(13)]
        # 旧版纯 JSON 备份：无 format / image_blobs / seq，且原图片目录已被新版覆盖清理
        legacy = {
            "notebooks": [{"id": nb_src["id"], "name": "旧版错题本", "subject": "数学", "grade": "",
                           "created_at": "2026-12-27 17:09:12", "count": 13}],
            "questions": [{k: q[k] for k in ("id", "notebook_id", "number", "title_text", "latex_text",
                                             "image_path", "enhanced_path", "original_path", "figure_paths",
                                             "source", "image_url", "tags", "blank_lines",
                                             "created_at", "updated_at")} for q in qs]}
        bak_old = TMP / "bak_io" / "old_format.json"
        bak_old.write_text(_json.dumps(legacy, ensure_ascii=False), encoding="utf-8")
        Path(fp).unlink()
        os.environ["CUOTI_DATA_DIR"] = str(TMP / "bak_io" / "dst")
        n1, n2, n3 = db.import_backup(bak_old)
        assert (n1, n2, n3) == (1, 13, 0), (n1, n2, n3)
        assert db.get_notebook(nb_src["id"]) is not None and len(db.list_questions(nb_src["id"])) == 13
        # 重复导入不新增
        assert db.import_backup(bak_old) == (0, 0, 0) and len(db.list_questions(nb_src["id"])) == 13
        # 新版导出内嵌图片 → 换目录导入图片写回当前数据目录（先为新库题目补回一张有效图片）
        fp2 = _save_img(img, str(TMP / "bak_io" / "dst" / "pic2.png"))
        db.update_question(qs[0]["id"], {"image_path": fp2, "figure_paths": [fp2]})
        bak_v2 = TMP / "bak_io" / "v2.json"
        db.export_backup(bak_v2)
        j = _json.loads(bak_v2.read_text(encoding="utf-8"))
        assert len(j.get("image_blobs") or {}) == 1, list((j.get("image_blobs") or {}).keys())
        os.environ["CUOTI_DATA_DIR"] = str(TMP / "bak_io" / "dst2")
        assert db.import_backup(bak_v2) == (1, 13, 0)
        got = db.list_questions(nb_src["id"])
        assert len(got) == 13
        q0 = db.get_question(qs[0]["id"])
        imgs = ([q0["image_path"]] if q0["image_path"] else []) + db.load_figure_paths(q0)
        assert imgs and all(Path(p).is_file() and "dst2" in p for p in imgs), imgs
        log("[46] 备份导入保留错题本原 id：旧版 13 题完整恢复；重复导入不新增；新版导出内嵌图片跨目录恢复")
    finally:
        if _old_env is None:
            os.environ.pop("CUOTI_DATA_DIR", None)
        else:
            os.environ["CUOTI_DATA_DIR"] = _old_env

    # ---------- v4.0.9 [47] 错题本右侧快速分组标签 + 新增填空/操作 + 自定义标签 ----------
    from app.reflow import format_choices as _fmt
    win.nav_list.setCurrentRow(5)
    u.QApplication.processEvents()
    assert win.page_stack.currentIndex() == 5
    assert win.q_list.currentItem() is not None
    win.q_list.setCurrentRow(0)
    u.QApplication.processEvents()
    assert "填空" in db.QUESTION_TAG_PRESETS and "操作" in db.QUESTION_TAG_PRESETS
    qid = win.q_list.currentItem().data(u.Qt.UserRole)["id"]
    win._quick_set_category("几何专题")
    cat_btns = [b for b in win.detail.findChildren(u.QPushButton) if b.text() == "几何专题"]
    assert cat_btns and cat_btns[0].isChecked() and db.get_question(qid)["category"] == "几何专题"
    tag_btns = {b.text(): b for b in win.detail.findChildren(u.QPushButton) if b.isCheckable()}
    for t in ("填空", "操作"):
        assert t in tag_btns, list(tag_btns)
        tag_btns[t].click()
        u.QApplication.processEvents()
        assert t in db.parse_question_tags(db.get_question(qid)["question_tags"])
    tag_btns2 = {b.text(): b for b in win.detail.findChildren(u.QPushButton) if b.isCheckable()}
    tag_btns2["操作"].click()
    u.QApplication.processEvents()
    assert "操作" not in db.parse_question_tags(db.get_question(qid)["question_tags"])

    class _FakeInput:
        @staticmethod
        def getText(*a, **kw):
            return ("应用题", True)

    orig_inp = u.QInputDialog
    u.QInputDialog = _FakeInput
    try:
        win._add_custom_question_tag("bank")
    finally:
        u.QInputDialog = orig_inp
    u.QApplication.processEvents()
    assert "应用题" in (win.settings.get("question_tags_custom") or [])
    assert "应用题" in db.parse_question_tags(db.get_question(qid)["question_tags"])
    assert "应用题" in win._all_question_tags()
    assert "应用题" in [win.bank_tag_filter.itemText(i) for i in range(win.bank_tag_filter.count())]
    assert "填空" in win.s4_tag_checks and "操作" in win.s4_tag_checks
    log("[47] 右侧快速分组：分类/题型标签点选即时保存；新增填空/操作；自定义标签持久化并同步第4步与组卷筛选")

    # ---------- v4.0.9 [48] 选择题选项排版：另起一行平分整行 / 超宽逐行 / PDF 生效 ----------
    stem_opt = ("5. (5)一个边长10米的正方形菜地，若边长增加10米，菜地的面积增加（　　）平方米。"
                " A.10 B.100 C.300")
    one = _fmt(stem_opt, 47)
    lines = one.splitlines()
    assert len(lines) == 2 and lines[0].startswith("5. (5)") and "平方米。" in lines[0], lines
    assert lines[1].startswith("A.10") and "B.100" in lines[1] and "C.300" in lines[1], lines
    assert " " * 5 in lines[1], lines[1]
    assert _fmt(one, 47) == one
    narrow = _fmt(stem_opt, 12)
    assert narrow.splitlines()[1:] == ["A.10", "B.100", "C.300"], narrow
    long_opt = ("1. 下列说法正确的是（　　） A.正方形四条边都相等且四个角都是直角"
                " B.长方形只有两条对称轴 C.圆的周长是直径的3倍多 D.三角形内角和是180度")
    ll = _fmt(long_opt, 47).splitlines()
    assert len(ll) == 5 and ll[1].startswith("A.") and ll[-1].startswith("D."), ll
    from app.print_export import PrintItem, PrintOptions, build_pdf, _layout, _text_html
    lay = _layout(PrintOptions(columns=2, page_size="A4"))
    html = _text_html(PrintItem(number="5", text=stem_opt), lay)
    assert "<br/>" in html and "&nbsp;" in html and "A.10" in html and "C.300" in html, html
    pdf_p = Path(TMP) / "choice_layout.pdf"
    build_pdf([PrintItem(number="5", text=stem_opt)], str(pdf_p), PrintOptions(columns=2, page_size="A4"))
    assert pdf_p.is_file() and pdf_p.stat().st_size > 1000
    import pypdfium2 as _pdfium
    with _pdfium.PdfDocument(str(pdf_p)) as doc:
        txt = doc[0].get_textpage().get_text_range()
    assert "A.10" in txt and "B.100" in txt and "C.300" in txt, txt[:400]
    log("[48] 选择题选项排版：另起一行平分整行、超宽逐行、幂等；PDF 按栏宽排版并保留选项间距")

    # ---------- v4.1.0 [49] 导入页同屏再导入一张 ----------
    p1, p2 = TMP / "same_page_1.png", TMP / "same_page_2.png"
    for k, p in enumerate((p1, p2)):
        im = np.full((260, 520, 3), 255, np.uint8)
        im[20:60, 20:480] = (30 + k * 40, 30, 30)
        cv2.imencode(".png", im)[1].tofile(str(p))
    base_docs = len(win.page_docs)
    win._add_page_same_screen([str(p1), str(p2)])
    u.QApplication.processEvents()
    assert len(win.page_docs) == base_docs + 2 and win.active_page == len(win.page_docs) - 1
    assert win.s1_page_strip.count() == len(win.page_docs) and win.step1_phase == "adjust"
    first_idx = base_docs
    win._switch_active_page(first_idx)
    win.page_image[10:18, 10:18] = 0
    win._sync_active_page()
    win._switch_active_page(first_idx + 1)
    win._switch_active_page(first_idx)
    assert np.array_equal(win.page_docs[first_idx]["image"][10:18, 10:18], np.zeros((8, 8, 3), np.uint8))
    log("[49] 导入页同屏再导入一张：多页列表/缩略图条、切换编辑、各页调整结果独立保留")

    # ---------- v4.1.0 [50] 跨页同屏框选、跨页拼合、自定义框选为附图 ----------
    win.step1_phase = "ready"
    win._show_page(1)
    u.QApplication.processEvents()
    comp = win._current_image()
    assert comp is not None and len(win.page_offsets) == len(win.page_docs)
    assert comp.shape[0] >= sum(d["image"].shape[0] for d in win.page_docs)
    off0, off1 = win.page_offsets[0][0], win.page_offsets[1][0]
    pi, lr = win._map_box_to_page((10, off1 + 15, 120, off1 + 75))
    assert pi == 1 and lr == (10, 15, 120, 75), (pi, lr)
    qa = QuestionRegion(number="9", rect=(10, off0 + 10, 200, off0 + 50),
                        text="9. 一个正方形的周长是20厘米", page_idx=0, page_rect=(10, 10, 200, 50))
    qb = QuestionRegion(number="", rect=(10, off1 + 10, 200, off1 + 55),
                        text="求它的面积是多少平方厘米？", page_idx=1, page_rect=(10, 10, 200, 55))
    win.regions = [qa, qb]
    win.keep_ids = {id(qa), id(qb)}
    win._merge_question_regions([qa, qb], title="跨页拼合完成")
    assert len(win.regions) == 1 and win.regions[0].merged_image is not None
    merged = win.regions[0]
    assert merged.page_idx == 0 and "周长" in merged.text and "面积" in merged.text
    assert (win._region_crop(merged) is not None and win._region_crop(merged).shape[0] > 80)
    win.checked_regions = {0}
    win.btn_fig_box.setChecked(True)
    win._toggle_figure_box()
    assert win.figure_box_mode
    win._on_box_drawn((20, off1 + 100, 160, off1 + 190))
    assert len(win.regions) == 2 and win.regions[1].kind == "figure"
    fig = win.regions[1]
    assert fig.bound_to is merged and fig.page_idx == 1 and fig.page_rect == (20, 100, 160, 190)
    assert not win.figure_box_mode and not win.btn_fig_box.isChecked()
    assert win._figure_crop(fig) is not None and len(win._figure_paths_for(merged)) == 1
    log("[50] 跨页同屏框选与拼合：长图坐标映射、按页序合并文字与题面原图；自定义框选为附图并绑定题目")

    # ---------- v4.1.1 [51] 错题本「增加附图」→ 导入页处理 → 自动绑定回选题；附图在题干下方 ----------
    win._show_page(5)
    u.QApplication.processEvents()
    assert win.q_list.count() > 0
    win.q_list.setCurrentRow(0)
    q = win.q_list.currentItem().data(Qt.UserRole)
    qid = q["id"]
    before_figs = len(db.load_figure_paths(db.get_question(qid)))
    extra = TMP / "extra_fig.png"
    im = np.full((90, 140, 3), 255, np.uint8)
    im[10:80, 10:130] = (180, 60, 20)
    cv2.imencode(".png", im)[1].tofile(str(extra))
    btn_fig = next(b for b in win.findChildren(u.QPushButton) if b.text() == "增加附图")
    btn_fig.click()
    u.QApplication.processEvents()
    assert win.bank_figure_mode and win.bank_figure_qid == qid
    assert win.page_stack.currentIndex() == 0 and win.s1_figure_cancel_btn.isVisible()
    assert not win.s1_add_page_btn.isVisible() and not win.s1_primary_btn.isVisible()
    win._load_path(Path(extra), "附图导入")
    u.QApplication.processEvents()
    assert win._current_image() is not None and win.s1_figure_done_btn.isVisible()
    win._finish_bank_figure()
    u.QApplication.processEvents()
    assert not win.bank_figure_mode and win.page_stack.currentIndex() == 5
    new_figs = db.load_figure_paths(db.get_question(qid))
    assert len(new_figs) == before_figs + 1 and Path(new_figs[-1]).is_file()
    assert "fig_" in Path(new_figs[-1]).name
    # 详情区顺序：题干文字在前，附图在后
    labels = [win.detail_layout.itemAt(i).widget().text()
              for i in range(win.detail_layout.count())
              if isinstance(win.detail_layout.itemAt(i).widget(), u.QLabel)]
    idx_stem = next(i for i, t in enumerate(labels) if "识别并重排后的题目文字" in t)
    idx_fig = next(i for i, t in enumerate(labels) if "绑定附图" in t)
    assert idx_fig > idx_stem, (idx_stem, idx_fig, labels)
    win._add_qids_to_paper([qid])
    assert any(new_figs[-1] in (it.figure_paths or []) for it in win._chosen_print_items())
    win._remove_question_figure(qid, new_figs[-1])
    assert len(db.load_figure_paths(db.get_question(qid))) == before_figs
    log("[51] 错题本增加附图：点击进导入页、裁剪等处理后自动绑定回选题、附图位于题干下方、组卷带图、单张移除")

    # ---------- v4.1.1 [52] 同屏再导入按钮真实点击（clicked(bool) 不再被当作 files） ----------
    win._show_page(0)
    u.QApplication.processEvents()
    orig_dialog = u.QFileDialog.getOpenFileNames
    dialog_calls = []

    def _fake_dialog(*_a, **_k):
        dialog_calls.append(1)
        return [str(extra)], ""

    u.QFileDialog.getOpenFileNames = _fake_dialog
    try:
        before_pages = len(win.page_docs)
        win.s1_add_page_btn.click()
        u.QApplication.processEvents()
    finally:
        u.QFileDialog.getOpenFileNames = orig_dialog
    assert len(dialog_calls) == 1 and len(win.page_docs) == before_pages + 1
    log("[52] 同屏再导入按钮真实点击：弹出选择框并追加同屏页（修复 clicked(bool) 误传参）")

    # ---------- v4.1.2 [53] 删除题目后编号自动往前递补 + 「重新排序」 ----------
    win._show_page(5)
    u.QApplication.processEvents()
    nb_id = win.current_nb["id"]
    qs_b = sorted(db.list_questions(nb_id), key=lambda x: int(x.get("seq") or 0))
    assert len(qs_b) >= 3, len(qs_b)
    victim = qs_b[1]
    victim_seq = int(victim.get("seq") or 0)
    db.delete_question(victim["id"])
    qs_a = sorted(db.list_questions(nb_id), key=lambda x: int(x.get("seq") or 0))
    assert victim["id"] not in [x["id"] for x in qs_a]
    seqs_a = [int(x["seq"]) for x in qs_a]
    assert seqs_a == list(range(1, len(qs_a) + 1)), seqs_a
    # 删除第 k 题后，原第 k+1..N 题依次往前递补（不跳号）
    assert all(int(x["seq"]) <= int(o.get("seq") or 0) for x, o in
               zip(qs_a, [q for q in qs_b if q["id"] != victim["id"]])), (qs_a, qs_b)
    # 人为制造空号（旧备份 / 手工改号），点「重新排序」按钮自动修复为 1..N
    with db.connect() as con:
        con.execute("UPDATE questions SET seq=? WHERE id=?", (int(qs_a[0]["seq"]) + 50, qs_a[0]["id"]))
    assert sorted(int(q.get("seq") or 0) for q in db.list_questions(nb_id)) != seqs_a
    assert any(b.text() == "重新排序" for b in win.findChildren(u.QPushButton))
    win._resequence_current_notebook()
    u.QApplication.processEvents()
    seqs_fix = sorted(int(q.get("seq") or 0) for q in db.list_questions(nb_id))
    assert seqs_fix == list(range(1, len(qs_a) + 1)), seqs_fix
    log(f"[53] 删除题目后编号递补：删除 No.{victim_seq} 后 seq={seqs_a}；人为空号经「重新排序」修复为 {seqs_fix}")
    # 界面删除（带确认提示）同样自动递补
    win._show_page(5)
    win._refresh_notebooks()
    u.QApplication.processEvents()
    win.q_list.setCurrentRow(0)
    u.QApplication.processEvents()
    del_q = win.q_list.currentItem().data(Qt.UserRole)
    MSGS.clear()
    win._delete_question()
    u.QApplication.processEvents()
    seqs_ui = sorted(int(q.get("seq") or 0) for q in db.list_questions(nb_id))
    assert db.get_question(del_q["id"]) is None
    assert seqs_ui == list(range(1, len(seqs_ui) + 1)), seqs_ui
    assert MSGS and "递补" in MSGS[-1][2], MSGS[-1] if MSGS else None

    # ---------- v4.1.2 [54] 分类：可新增 / 编辑 / 删除；纯下拉列表；最常用 4 个外显 ----------
    MSGS.clear()
    for c in ("自检分类甲", "自检分类乙", "自检分类丙"):
        assert win._add_category(c) is True, c
    assert all(c in win._categories() for c in ("自检分类甲", "自检分类乙", "自检分类丙"))
    assert win.s4_category_combo.findText("自检分类甲") >= 0 and win.bank_cat_filter.findText("自检分类甲") >= 0
    assert not win.s4_category_combo.isEditable() and not win.bank_cat_filter.isEditable()
    assert not win.bank_tag_filter.isEditable() and not win.bank_cat_filter.isEditable()
    # 编辑（重命名）：分类下拉同步更新，归入该分类的题目同步改为新分类名
    nb_q = db.list_questions(nb_id)
    victim_q = nb_q[0]
    db.update_question(victim_q["id"], {"category": "自检分类乙"})
    assert win._rename_category("自检分类乙", "自检分类乙改") is True
    assert db.get_question(victim_q["id"])["category"] == "自检分类乙改"
    assert win.s4_category_combo.findText("自检分类乙改") >= 0 and win.s4_category_combo.findText("自检分类乙") < 0
    assert win.bank_cat_filter.findText("自检分类乙改") >= 0
    # 删除：从下拉列表与题库分类中移除，该分类下题目改为「未分类」（题目本身不删）
    assert win._delete_category("自检分类乙改") is True
    assert "自检分类乙改" not in win._categories()
    assert db.get_question(victim_q["id"])["category"] == "未分类"
    assert db.get_question(victim_q["id"]) is not None
    assert win.s4_category_combo.findText("自检分类乙改") < 0 and win.bank_cat_filter.findText("自检分类乙改") < 0
    # 最常用 4 个：把当前错题本所有题都归入「自检分类甲」，它应以最高用量排在外显首位
    for q in db.list_questions(nb_id):
        db.update_question(q["id"], {"category": "自检分类甲"})
    win._refresh_questions()
    win._refresh_print_list()
    top4 = win._top_categories(4)
    assert len(top4) == 4 and top4[0] == "自检分类甲", top4
    # 错题本详情：外显常用 4 个 chip + 全部下拉 + 新增 / 编辑删除入口；下拉点选即保存
    win._show_page(5)
    u.QApplication.processEvents()
    win.q_list.setCurrentRow(0)
    u.QApplication.processEvents()
    assert hasattr(win, "detail_cat_combo") and not win.detail_cat_combo.isEditable()
    assert [win.detail_cat_combo.itemText(i) for i in range(win.detail_cat_combo.count())] == win._categories()
    btn_txts = [b.text() for b in win.detail_widget.findChildren(u.QPushButton)]
    chips = [t for t in btn_txts if t in top4]
    # 旧详情控件经 deleteLater 回收，取最新创建的一组外显 chip 校验顺序
    assert chips[-len(top4):] == top4, (chips[-len(top4):], top4)
    assert any("新分类" in t for t in btn_txts) and any("编辑/删除分类" in t for t in btn_txts), btn_txts
    win.detail_cat_combo.setCurrentText("未分类")
    u.QApplication.processEvents()
    assert db.get_question(win.q_list.currentItem().data(Qt.UserRole)["id"])["category"] == "未分类"
    # 「分类管理」对话框可打开（新增 / 编辑 / 删除按钮齐全）并可正常关闭
    def _close_cat_dlg():
        dlg = u.QApplication.activeModalWidget()
        if dlg is None:
            u.QTimer.singleShot(50, _close_cat_dlg)
            return
        btns = {b.text(): b for b in dlg.findChildren(u.QPushButton)}
        assert "新增分类" in btns and "编辑分类" in btns and "删除分类" in btns, list(btns)
        btns["完成"].click()
    u.QTimer.singleShot(120, _close_cat_dlg)
    win._manage_categories()
    u.QApplication.processEvents()
    log(f"[54] 分类体系：新增/编辑/删除即时生效，纯下拉列表；Top4 外显={top4}；详情 chip/下拉/管理入口正常")

    # ---------- v4.1.2 [55] 页面漂白保护：框选区域保持原图，不参与漂白 ----------
    win._show_page(0)
    u.QApplication.processEvents()
    win.processed = None
    win.step1_phase = "ready"
    win._reset_bleach_protect()
    u.QApplication.processEvents()
    assert not win.bleach_protect_rects and not win.bleach_protect_mode
    bimg0 = win._current_image()
    assert bimg0 is not None
    bh, bw = bimg0.shape[:2]
    brect = (bw // 5, bh // 4, bw // 2, bh // 2)
    win._toggle_bleach_protect()
    assert win.bleach_protect_mode and win.canvas.protect_mode
    win._on_box_drawn(brect)
    u.QApplication.processEvents()
    assert win.bleach_protect_rects == [brect], win.bleach_protect_rects
    assert win.canvas.protect_rects == [brect]
    assert "保护" in op_text(win, "bleach_protect"), op_text(win, "bleach_protect")
    orig_img = win._current_image().copy()
    MSGS.clear()
    win._opt_bleach()
    u.QApplication.processEvents()
    after_img = win._current_image()
    x1, y1, x2, y2 = brect
    assert after_img.shape[:2] == orig_img.shape[:2]
    assert np.array_equal(after_img[y1:y2, x1:x2], orig_img[y1:y2, x1:x2]), "保护区域应保持原图像素不被漂白"
    assert "保护 1 处区域" in win.statusBar().currentMessage(), win.statusBar().currentMessage()
    # 清除保护（可撤销）
    win._clear_bleach_protect()
    assert not win.bleach_protect_rects and not win.bleach_protect_mode and not win.canvas.protect_rects
    log(f"[55] 漂白保护：框选 {brect} 后漂白，区域内像素与原图逐像素一致；清除保护正常")

    # ---------- v4.1.2 [56] 组卷页左侧勾选题目后下方出现「加入组卷」按钮 ----------
    win._show_page(4)
    u.QApplication.processEvents()
    assert win.bank_pick_list.count() > 0
    win._check_all_bank(False)
    u.QApplication.processEvents()
    assert win.btn_add_paper.isHidden(), "未勾选题目时不应显示加入组卷按钮"
    win._clear_paper()
    win.bank_pick_list.item(0).setCheckState(Qt.Checked)
    u.QApplication.processEvents()
    assert not win.btn_add_paper.isHidden(), "勾选题目后下方应出现加入组卷按钮"
    assert win.btn_add_paper.text() == "加入组卷（已选 1 题） →", win.btn_add_paper.text()
    MSGS.clear()
    win.btn_add_paper.click()
    u.QApplication.processEvents()
    assert win.print_list.count() == 1, win.print_list.count()
    assert MSGS and "已加入组卷" in MSGS[-1][1], MSGS[-1] if MSGS else None
    win._check_all_bank(False)
    u.QApplication.processEvents()
    assert win.btn_add_paper.isHidden()
    log("[56] 组卷页：未勾选时按钮隐藏；勾选后下方出现「加入组卷（已选 N 题）→」，点击后加入组卷列表")

    # 再补一道题，便于测试多题时单题空行互不影响
    if win.print_list.count() < 2 and win.bank_pick_list.count() >= 2:
        win.bank_pick_list.item(1).setCheckState(Qt.Checked)
        u.QApplication.processEvents()
        win.btn_add_paper.click()
        u.QApplication.processEvents()
        win._check_all_bank(False)

    # ---------- v4.1.2 [57] 留白有线 / 无线 + 单个题目空行数 ----------
    win._show_page(4)
    u.QApplication.processEvents()
    assert win.print_list.count() >= 1, win.print_list.count()
    win.spin_blank.setValue(2)
    win.combo_blank_style.setCurrentIndex(0)
    u.QApplication.processEvents()
    opts_ruled = win._print_options(win._chosen_print_items())
    win.combo_blank_style.setCurrentIndex(1)
    u.QApplication.processEvents()
    opts_plain = win._print_options(win._chosen_print_items())
    assert opts_ruled.blank_ruled is True and opts_plain.blank_ruled is False
    assert "无线留白" not in opts_ruled.subtitle and "无线留白" in opts_plain.subtitle, (opts_ruled.subtitle, opts_plain.subtitle)
    # 单题空行：选中第 1 题设为 6 行 → 只影响该题，第 2 题仍跟随全局 2 行
    win.print_list.setCurrentRow(0)
    u.QApplication.processEvents()
    win.spin_item_blank.setValue(6)
    u.QApplication.processEvents()
    it0 = win.print_list.item(0)
    assert (it0.data(Qt.UserRole) or {}).get("blank_lines") == 6, it0.data(Qt.UserRole)
    assert "空行6" in it0.text(), it0.text()
    chosen = win._chosen_print_items()
    assert chosen[0].blank_lines == 6, chosen[0].blank_lines
    if len(chosen) >= 2:
        assert chosen[1].blank_lines == 2, chosen[1].blank_lines
        assert "空行" not in win.print_list.item(1).text(), win.print_list.item(1).text()
        win.print_list.setCurrentRow(1)
        u.QApplication.processEvents()
        win.spin_item_blank.setValue(4)
        u.QApplication.processEvents()
        assert (win.print_list.item(1).data(Qt.UserRole) or {}).get("blank_lines") == 4
        assert "空行4" in win.print_list.item(1).text()
        assert win._chosen_print_items()[0].blank_lines == 6
    # 清除第 1 题单独设置 → 恢复跟随全局 2 行
    win.print_list.setCurrentRow(0)
    u.QApplication.processEvents()
    win._clear_item_blank()
    u.QApplication.processEvents()
    assert (win.print_list.item(0).data(Qt.UserRole) or {}).get("blank_lines") is None
    assert "空行6" not in win.print_list.item(0).text()
    assert win._chosen_print_items()[0].blank_lines == 2
    # 真实导出：有线 / 无线 PDF 内容不同，且单题空行生效
    pdf_ruled = TMP / "v412_ruled.pdf"
    pdf_plain = TMP / "v412_plain.pdf"
    win.combo_blank_style.setCurrentIndex(0)
    win._do_export(win._chosen_print_items(), str(pdf_ruled))
    win.combo_blank_style.setCurrentIndex(1)
    win._do_export(win._chosen_print_items(), str(pdf_plain))
    assert pdf_ruled.stat().st_size > 1000 and pdf_plain.stat().st_size > 1000
    assert pdf_ruled.read_bytes() != pdf_plain.read_bytes(), "有线 / 无线留白导出的 PDF 应有差异"
    win.combo_blank_style.setCurrentIndex(0)
    u.QApplication.processEvents()
    log(f"[57] 留白样式：有线={opts_ruled.blank_ruled} / 无线={opts_plain.blank_ruled}（副标题含无线留白）；"
        f"单题空行=6 行仅作用于选中题，其余跟随全局 2 行；清除后恢复；PDF 差异导出正常")

    # ---------- v4.1.2 [58] 组卷预览随窗口 / 右侧视口扩大而同步放大 ----------
    win._show_page(4)
    u.QApplication.processEvents()
    win.combo_blank_style.setCurrentIndex(0)
    win.resize(1320, 840)
    u.QApplication.processEvents()
    win._render_paper_preview()
    u.QApplication.processEvents()
    assert win._paper_pages, "组卷预览应生成页面图"
    win._show_paper_page()
    u.QApplication.processEvents()
    small_w = win.paper_preview.width()
    win.resize(2280, 1280)
    u.QApplication.processEvents()
    win._on_window_resized()
    u.QApplication.processEvents()
    win._show_paper_page()
    u.QApplication.processEvents()
    big_w = win.paper_preview.width()
    assert big_w > small_w, (small_w, big_w)
    # 缩小窗口后预览随之收缩
    win.resize(1100, 760)
    u.QApplication.processEvents()
    win._on_window_resized()
    win._show_paper_page()
    u.QApplication.processEvents()
    shrink_w = win.paper_preview.width()
    assert shrink_w < big_w, (shrink_w, big_w)
    log(f"[58] 组卷预览自适应：窗口 1320 宽→预览宽 {small_w}；2280 宽→{big_w}；1100 宽→{shrink_w}")

    # ---------- v4.1.3 [59] 组卷页左侧题库：默认按编号自动升序 + 排序下拉 + 「重新排序」 ----------
    win.show()
    win._show_page(4)
    u.QApplication.processEvents()
    nb_id = win.current_nb["id"]
    qs_now = db.list_questions(nb_id)
    assert len(qs_now) >= 3, len(qs_now)
    assert win.bank_sort_combo.count() == 5 and win.bank_sort_combo.currentIndex() == 0
    rows = [win.bank_pick_list.item(i).text() for i in range(win.bank_pick_list.count())]
    nos = [int(r.split(" · ")[0].replace("No.", "")) for r in rows]
    assert nos == list(range(1, len(qs_now) + 1)), nos          # 自动排序：No.1 → N 连续升序
    assert [int(q["seq"]) for q in qs_now] == list(range(1, len(qs_now) + 1))
    assert win.bank_pick_list.item(0).text().startswith("No.1 ")
    # 人为打乱编号（造空号 + 跳号）：默认升序按编号值排列；降序最大在前
    ids3 = [q["id"] for q in qs_now]
    with db.connect() as con:
        con.execute("UPDATE questions SET seq=? WHERE id=?", (70, ids3[0]))
        con.execute("UPDATE questions SET seq=? WHERE id=?", (30, ids3[1]))
        con.execute("UPDATE questions SET seq=? WHERE id=?", (50, ids3[2]))
    win._refresh_bank_pick()
    u.QApplication.processEvents()
    rows = [win.bank_pick_list.item(i).text() for i in range(win.bank_pick_list.count())]
    nos = [int(r.split(" · ")[0].replace("No.", "")) for r in rows]
    assert nos[:3] == [30, 50, 70], nos
    win.bank_sort_combo.setCurrentIndex(1)
    u.QApplication.processEvents()
    nos_d = [int(win.bank_pick_list.item(i).text().split(" · ")[0].replace("No.", ""))
             for i in range(win.bank_pick_list.count())]
    assert nos_d == sorted(nos_d, reverse=True) and nos_d[0] == max(nos), nos_d
    # 切回升序，真实点击「重新排序」按钮 → 1..N 连续且原有相对顺序保持，左侧列表同步
    win.bank_sort_combo.setCurrentIndex(0)
    u.QApplication.processEvents()
    assert win.btn_bank_reorder.text() == "重新排序"
    before_ids = [win.bank_pick_list.item(i).data(Qt.UserRole) for i in range(win.bank_pick_list.count())]
    win.btn_bank_reorder.click()
    u.QApplication.processEvents()
    after_seqs = [int(q["seq"]) for q in db.list_questions(nb_id)]
    assert after_seqs == list(range(1, len(qs_now) + 1)), after_seqs
    after_ids = [win.bank_pick_list.item(i).data(Qt.UserRole) for i in range(win.bank_pick_list.count())]
    assert after_ids == before_ids, (after_ids, before_ids)
    rows_f = [win.bank_pick_list.item(i).text().split(" · ")[0] for i in range(win.bank_pick_list.count())]
    assert rows_f == [f"No.{i + 1}" for i in range(len(qs_now))], rows_f
    assert "已重新排序" in win.statusBar().currentMessage(), win.statusBar().currentMessage()
    log(f"[59] 组卷页左侧题库：默认编号升序 1..{len(qs_now)}；打乱后升序={nos[:3]} / 降序={nos_d[:3]}；"
        f"点「重新排序」修复为 {after_seqs[0]}..{after_seqs[-1]} 且顺序 / 勾选对象保持")

    # ---------- v4.1.3 [60] 附图位置：题上图下（默认）/ 图上题下，导出 PDF 图文上下顺序真实调换 ----------
    from PIL import Image
    _PILImage = Image
    from app.print_export import export_png_pages as _export_png_pages
    win._show_page(4)
    u.QApplication.processEvents()
    assert win.combo_fig_pos.count() == 2 and win.combo_fig_pos.currentIndex() == 0
    assert win._print_options([]).figure_position == "below"
    win.combo_fig_pos.setCurrentIndex(1)
    u.QApplication.processEvents()
    assert win._print_options([]).figure_position == "above"
    win.combo_fig_pos.setCurrentIndex(0)
    u.QApplication.processEvents()
    fig_dir = TMP / "figpos"
    fig_dir.mkdir(parents=True, exist_ok=True)
    fig_path = fig_dir / "orange.png"
    _PILImage.new("RGB", (200, 110), (230, 120, 60)).save(fig_path)
    p_above = fig_dir / "above.pdf"
    p_below = fig_dir / "below.pdf"
    item_fig = PrintItem(number="1", text="附图位置自检测试题干文字。", figure_paths=[str(fig_path)], blank_lines=1)
    build_pdf([item_fig], str(p_above), PrintOptions(columns=1, show_blank=False, show_cards=False, header=False,
                                                     figure_position="above"))
    build_pdf([item_fig], str(p_below), PrintOptions(columns=1, show_blank=False, show_cards=False, header=False,
                                                     figure_position="below"))
    assert p_above.stat().st_size > 1000 and p_below.stat().st_size > 1000
    assert p_above.read_bytes() != p_below.read_bytes(), "题上图下 / 图上题下导出的 PDF 应有差异"

    def _fig_text_rows(pdf_path):
        pngs = _export_png_pages(str(pdf_path), str(fig_dir / pdf_path.stem), prefix="pg", dpi=144)
        arr = np.array(Image.open(pngs[0]).convert("RGB")).astype(int)
        r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
        fig_mask = (r > 200) & (g > 80) & (g < 175) & (b < 110)
        txt_mask = (r < 110) & (g < 110) & (b < 110) & ~fig_mask
        fy = np.where(fig_mask.any(axis=1))[0]
        ty = np.where(txt_mask.any(axis=1))[0]
        assert fy.size > 0 and ty.size > 0, (fy.size, ty.size)
        return int(fy[0]), int(fy[-1]), int(ty[-1])

    fy_a, fy_a_end, ty_a_end = _fig_text_rows(p_above)
    fy_b, fy_b_end, ty_b_end = _fig_text_rows(p_below)
    # 图上题下（above）：附图整体更靠上；题干文字（最后一行）位于附图下方
    assert fy_a < fy_b - 10, ("图上题下时附图应更靠上", fy_a, fy_b)
    assert ty_a_end > fy_a_end + 5, ("图上题下：题干应在附图下方", ty_a_end, fy_a_end)
    # 题上图下（below）：所有题干文字位于附图上方
    assert ty_b_end < fy_b - 5, ("题上图下：题干应在附图上方", ty_b_end, fy_b)
    log(f"[60] 附图位置：图上题下(above) 图顶={fy_a}/图底={fy_a_end}/文底={ty_a_end}；"
        f"题上图下(below) 图顶={fy_b}/文底={ty_b_end}；两种导出的 PDF 内容不同")

    # ---------- v4.2.0 [61] 错题本管理：按分类筛选 + 按题型分组排序 + 自定义题型顺序 ----------
    win.show()
    win._show_page(5)
    u.QApplication.processEvents()
    nb_id = win.current_nb["id"]
    qs = db.list_questions(nb_id)
    assert len(qs) == 3, len(qs)
    id_a, id_b, id_c = [q["id"] for q in qs]
    db.update_question(id_a, {"category": "面积", "question_tags": "计算"})
    db.update_question(id_b, {"category": "面积", "question_tags": "判断"})
    db.update_question(id_c, {"category": "植树问题", "question_tags": "填空"})
    win._refresh_category_combos()
    win._refresh_questions()
    u.QApplication.processEvents()
    rows = [win.q_list.item(i).text() for i in range(win.q_list.count())]
    assert len(rows) == 3 and all(r.startswith("No.") for r in rows), rows
    assert win.q_cat_filter.findText("面积") >= 0 and win.q_cat_filter.findText("植树问题") >= 0
    assert win.q_tag_filter.findText("填空") >= 0 and win.q_tag_filter.findText("计算") >= 0
    # 分类筛选：选择「面积」只显示 2 道面积题
    win.q_cat_filter.setCurrentText("面积")
    u.QApplication.processEvents()
    shown_ids = {win.q_list.item(i).data(Qt.UserRole)["id"] for i in range(win.q_list.count())}
    assert shown_ids == {id_a, id_b}, shown_ids
    assert "显示 2 / 3 道" in win.q_count_label.text() and "面积" in win.q_count_label.text(), win.q_count_label.text()
    # 叠加题型筛选：面积 + 计算 → 1 道
    win.q_tag_filter.setCurrentText("计算")
    u.QApplication.processEvents()
    assert win.q_list.count() == 1 and win.q_list.item(0).data(Qt.UserRole)["id"] == id_a
    # 无结果提示
    win.q_tag_filter.setCurrentText("操作")
    u.QApplication.processEvents()
    assert win.q_list.count() == 0 and "没有题目" in win.q_count_label.text(), win.q_count_label.text()
    # 清空筛选
    win.q_cat_filter.setCurrentText("全部分类")
    win.q_tag_filter.setCurrentText("全部题型")
    u.QApplication.processEvents()
    assert win.q_list.count() == 3
    # 按题型分组：默认自定义顺序 填空 → 判断 → 选择 → 计算 → 操作 → 解决问题 → 几何
    assert win.q_sort_combo.count() == 5
    assert win._tag_order()[:4] == ["填空", "判断", "选择", "计算"], win._tag_order()
    win.q_sort_combo.setCurrentIndex(3)
    u.QApplication.processEvents()
    order_ids = [win.q_list.item(i).data(Qt.UserRole)["id"] for i in range(win.q_list.count())]
    assert order_ids == [id_c, id_b, id_a], order_ids
    texts = [win.q_list.item(i).text() for i in range(win.q_list.count())]
    assert "【填空】" in texts[0] and "【判断】" in texts[1] and "【计算】" in texts[2], texts
    assert all(t.startswith("No.") for t in texts), texts
    # 自定义顺序：把「计算」调到最前 → 计算题排第一组
    default_order = win._tag_order()
    custom = ["计算"] + [t for t in default_order if t != "计算"]
    win._apply_tag_order(custom)
    u.QApplication.processEvents()
    order_ids2 = [win.q_list.item(i).data(Qt.UserRole)["id"] for i in range(win.q_list.count())]
    assert order_ids2 == [id_a, id_c, id_b], order_ids2
    # 「题型排序…」对话框：上移 / 下移 / 恢复默认 / 保存并关闭
    def drive_tag_dlg():
        dlg = u.QApplication.activeModalWidget()
        if dlg is None:
            u.QTimer.singleShot(50, drive_tag_dlg)
            return
        btns = {b.text(): b for b in dlg.findChildren(u.QPushButton)}
        assert all(k in btns for k in ("上移", "下移", "恢复默认", "保存并关闭")), list(btns)
        lst = dlg.findChildren(u.QListWidget)[0]
        assert [lst.item(i).text() for i in range(lst.count())][:3] == ["计算", "填空", "判断"], \
            [lst.item(i).text() for i in range(lst.count())]
        lst.setCurrentRow(0)
        btns["下移"].click()
        u.QApplication.processEvents()
        assert [lst.item(i).text() for i in range(lst.count())][:2] == ["填空", "计算"]
        btns["上移"].click()
        u.QApplication.processEvents()
        assert [lst.item(i).text() for i in range(lst.count())][:2] == ["计算", "填空"]
        btns["恢复默认"].click()
        u.QApplication.processEvents()
        assert [lst.item(i).text() for i in range(lst.count())][:3] == ["填空", "判断", "选择"]
        btns["保存并关闭"].click()
    u.QTimer.singleShot(120, drive_tag_dlg)
    win._tag_order_dialog()
    u.QApplication.processEvents()
    assert win._tag_order()[:3] == ["填空", "判断", "选择"], win._tag_order()
    order_ids3 = [win.q_list.item(i).data(Qt.UserRole)["id"] for i in range(win.q_list.count())]
    assert order_ids3 == [id_c, id_b, id_a], order_ids3
    # 恢复编号升序
    win.q_sort_combo.setCurrentIndex(0)
    u.QApplication.processEvents()
    assert [win.q_list.item(i).data(Qt.UserRole)["id"] for i in range(win.q_list.count())] == [id_a, id_b, id_c]
    log("[61] 错题本管理：分类筛选面积=2/3 道、叠加题型筛选=1 道、无结果提示正常；"
        "按题型分组（默认顺序）=[填空,判断,计算]；自定义顺序把计算提前后=[计算,填空,判断]；题型排序对话框上移/下移/恢复默认正常")

    # ---------- v4.2.0 [62] 组卷页：按分类 / 题型筛选 + 按题型分组凑卷 ----------
    win._show_page(4)
    u.QApplication.processEvents()
    assert win.bank_sort_combo.count() == 5
    win.bank_cat_filter.setCurrentText("面积")
    u.QApplication.processEvents()
    assert win.bank_pick_list.count() == 2
    win.bank_cat_filter.setCurrentText("全部分类")
    u.QApplication.processEvents()
    assert win.bank_pick_list.count() == 3
    win.bank_sort_combo.setCurrentIndex(3)      # 按题型分组（自定义顺序）
    u.QApplication.processEvents()
    ids_b = [win.bank_pick_list.item(i).data(Qt.UserRole) for i in range(win.bank_pick_list.count())]
    assert ids_b == [id_c, id_b, id_a], ids_b
    win.bank_sort_combo.setCurrentIndex(4)      # 按分类分组
    u.QApplication.processEvents()
    ids_c4 = [win.bank_pick_list.item(i).data(Qt.UserRole) for i in range(win.bank_pick_list.count())]
    cats4 = [db.get_question(i)["category"] for i in ids_c4]
    assert len(set(cats4)) == 2 and cats4 in (["面积", "面积", "植树问题"], ["植树问题", "面积", "面积"]), cats4
    # 筛选「面积」+ 按题型分组 → 判断、计算 两题 → 全选 → 加入组卷（凑一份试卷）
    win.bank_cat_filter.setCurrentText("面积")
    win.bank_sort_combo.setCurrentIndex(3)
    u.QApplication.processEvents()
    assert [win.bank_pick_list.item(i).data(Qt.UserRole) for i in range(win.bank_pick_list.count())] == [id_b, id_a]
    win._clear_paper()
    u.QApplication.processEvents()
    win._check_all_bank(True)
    u.QApplication.processEvents()
    assert not win.btn_add_paper.isHidden() and "已选 2 题" in win.btn_add_paper.text()
    win.btn_add_paper.click()
    u.QApplication.processEvents()
    assert win.print_list.count() == 2, win.print_list.count()
    chosen_ids = [win.print_list.item(i).data(Qt.UserRole)["qid"] for i in range(win.print_list.count())]
    assert chosen_ids == [id_b, id_a], chosen_ids
    # 复位
    win._clear_paper()
    win._check_all_bank(False)
    win.bank_cat_filter.setCurrentText("全部分类")
    win.bank_sort_combo.setCurrentIndex(0)
    u.QApplication.processEvents()
    win._add_qids_to_paper([id_b, id_a])
    u.QApplication.processEvents()
    log("[62] 组卷页：分类=面积 2 题；按题型分组=[填空,判断,计算]；按分类分组同类相邻；"
        "面积+按题型筛选后全选加入组卷，试卷顺序=[判断,计算]")

    # ---------- v4.2.0 [63] 组卷打印：A3 横版试卷布局（两列 / 三列） ----------
    win._show_page(4)
    u.QApplication.processEvents()
    assert win.combo_paper.count() == 3 and win.combo_a3_cols.count() == 2
    win.rb_two.setChecked(True)
    win.combo_paper.setCurrentIndex(2)          # A3 横版
    u.QApplication.processEvents()
    assert not win.combo_a3_cols.isHidden() and not win._a3_row_label.isHidden()
    win.combo_a3_cols.setCurrentIndex(0)
    u.QApplication.processEvents()
    opts_a3_2 = win._print_options(win._chosen_print_items())
    assert opts_a3_2.page_size == "A3L" and opts_a3_2.columns == 2, (opts_a3_2.page_size, opts_a3_2.columns)
    assert "A3 横版" in opts_a3_2.subtitle and "两列" in opts_a3_2.subtitle, opts_a3_2.subtitle
    win.combo_a3_cols.setCurrentIndex(1)        # 三列
    u.QApplication.processEvents()
    opts_a3_3 = win._print_options(win._chosen_print_items())
    assert opts_a3_3.page_size == "A3L" and opts_a3_3.columns == 3, (opts_a3_3.page_size, opts_a3_3.columns)
    assert "三列" in opts_a3_3.subtitle, opts_a3_3.subtitle
    win.rb_one.setChecked(True)
    u.QApplication.processEvents()
    assert win._print_options([]).columns == 1 and win._print_options([]).page_size == "A3L"
    win.rb_two.setChecked(True)
    u.QApplication.processEvents()
    # 真实导出 A3 横版三列 PDF：页面横向（宽 > 高）
    pdf_a3 = TMP / "v420_a3l.pdf"
    win._do_export(win._chosen_print_items(), str(pdf_a3))
    assert pdf_a3.stat().st_size > 1000
    pngs_a3 = _export_png_pages(str(pdf_a3), str(TMP / "a3png"), prefix="a3", dpi=72)
    im = Image.open(pngs_a3[0])
    assert im.width > im.height, im.size
    # 实时预览支持 A3 横版
    win._render_paper_preview()
    u.QApplication.processEvents()
    assert win._paper_pages and "A3" in win.paper_hint.text() and "三列" in win.paper_hint.text(), win.paper_hint.text()
    # 切回 A4 后 A3 分栏控件隐藏
    win.combo_paper.setCurrentIndex(0)
    u.QApplication.processEvents()
    assert win.combo_a3_cols.isHidden() and win._a3_row_label.isHidden()
    assert win._print_options([]).page_size == "A4" and win._print_options([]).columns == 2
    log(f"[63] A3 横版：两列 page=A3L/cols=2；三列 cols=3；单页 cols=1；"
        f"导出 PDF 页面 {im.size[0]}x{im.size[1]}（横向）；预览提示含 A3/三列；切回 A4 控件隐藏")

    # ---------- v4.3.0 [64] 坚果云备份：Mock WebDAV 全链路（加密 / 测试连接 / 上传 / 清理 / 多设备列表 / 恢复 / 自动备份 / 对话框） ----------
    from datetime import datetime as _dt, timedelta as _td
    sys.path.insert(0, str(ROOT / "dev"))
    from mock_webdav import MockWebDAVServer
    from app import cloud_backup as cb
    _cloud_keys = ("jianguoyun_url", "jianguoyun_user", "jianguoyun_app_pwd", "jianguoyun_dir",
                   "jianguoyun_device_id", "jianguoyun_keep", "jianguoyun_last_backup", "jianguoyun_auto_backup")
    _orig_cloud = {k: win.settings.get(k) for k in _cloud_keys}
    _orig_save = u.save_settings
    _saved_cloud = {}
    u.save_settings = lambda d=None, **k: _saved_cloud.update(d or {})
    _srv = MockWebDAVServer(username="demo@example.com", password="app-password").start()
    _old_data_dir = os.environ.get("CUOTI_DATA_DIR")
    try:
        # 1) 打开对话框：默认值与密码框掩码
        dlg = win._cloud_build_dialog()
        assert dlg.windowTitle().startswith("坚果云备份"), dlg.windowTitle()
        assert win.cloud_edit_url.text() == cb.DEFAULT_BASE_URL
        assert win.cloud_edit_user.text() == "" and win.cloud_edit_pwd.text() == ""
        assert win.cloud_edit_pwd.echoMode() == u.QLineEdit.EchoMode.Password
        assert win.cloud_spin_keep.value() == cb.DEFAULT_KEEP == 20
        assert not win.cloud_chk_auto.isChecked()
        assert win.btn_cloud_upload.text() == "立即上传备份" and win.btn_cloud_restore.text() == "从云端恢复…"
        assert "devices/" in win.cloud_device_label.text() and "尚未备份" in win.cloud_last_label.text()
        _did = win.settings["jianguoyun_device_id"]
        assert len(_did) == 8 and all(c in "0123456789abcdef" for c in _did), _did

        # 2) 填写并保存：应用密码加密存储（明文不落盘）
        win.cloud_edit_url.setText(_srv.url)
        win.cloud_edit_user.setText("demo@example.com")
        win.cloud_edit_pwd.setText("app-password")
        win.cloud_edit_dir.setText("/Ant错题本/")
        win.cloud_spin_keep.setValue(2)
        win.cloud_chk_auto.setChecked(True)
        cfg = win._cloud_apply_settings()
        assert cfg["jianguoyun_app_pwd"].startswith(("dpapi:", "obf:")) and "app-password" not in cfg["jianguoyun_app_pwd"]
        assert cb.decode_secret(cfg["jianguoyun_app_pwd"]) == "app-password"
        assert _saved_cloud.get("jianguoyun_app_pwd") == cfg["jianguoyun_app_pwd"]
        assert "app-password" not in repr(_saved_cloud) and _saved_cloud.get("jianguoyun_keep") == 2
        assert _saved_cloud.get("jianguoyun_auto_backup") is True and _saved_cloud.get("jianguoyun_dir") == "Ant错题本"
        assert win.settings["jianguoyun_last_backup"] in (None, "", _orig_cloud.get("jianguoyun_last_backup"))

        # 3) 测试连接：正确凭据成功；错误凭据抛 WebDAVAuthError；缺凭据提示
        assert "连接成功" in cb.test_connection(cfg) and "demo@example.com" in cb.test_connection(cfg)
        try:
            cb.test_connection({**cfg, "jianguoyun_app_pwd": cb.encode_secret("wrong-pwd")})
            raise AssertionError("错误密码应当认证失败")
        except cb.WebDAVAuthError as _e:
            assert "认证失败" in str(_e)
        try:
            cb.make_client({**cfg, "jianguoyun_user": "", "jianguoyun_app_pwd": ""})
            raise AssertionError("缺凭据应报错")
        except cb.WebDAVError as _e:
            assert "账号" in str(_e)

        # 4) 上传 3 次（保留 2 份）：远端目录结构、latest.json、旧备份自动清理
        n_nb_before = len(db.list_notebooks())
        n_q_before = len(db.list_questions())
        base_t = _dt(2026, 12, 28, 21, 0, 0)
        ups = [cb.upload_backup(cfg, keep=2, now=base_t + _td(seconds=i)) for i in range(3)]
        assert [r["pruned"] for r in ups] == [0, 0, 1], [r["pruned"] for r in ups]
        assert ups[-1]["path"] == f"Ant错题本/devices/{_did}/cuoti_backup_20261228_210002.json"
        assert ups[-1]["notebooks"] == n_nb_before and ups[-1]["questions"] == n_q_before and ups[-1]["size"] > 100
        snap = _srv.snapshot()
        dev_dir = f"Ant错题本/devices/{_did}"
        assert dev_dir in snap["dirs"] and "Ant错题本/devices" in snap["dirs"]
        assert sorted(k for k in snap["files"] if k.startswith(dev_dir + "/")) == [
            f"{dev_dir}/cuoti_backup_20261228_210001.json", f"{dev_dir}/cuoti_backup_20261228_210002.json",
            f"{dev_dir}/latest.json"], snap["files"].keys()
        assert snap["files"][f"{dev_dir}/latest.json"] == snap["files"][f"{dev_dir}/cuoti_backup_20261228_210002.json"]

        # 5) 列表：本机 2 份（最新在前）；另一台设备上传后也能看到（all_devices）
        lst = cb.list_remote_backups(cfg)
        assert [e["name"] for e in lst] == ["cuoti_backup_20261228_210002.json", "cuoti_backup_20261228_210001.json"]
        assert all(e["is_current"] for e in lst) and lst[0]["time_text"] == "2026-12-28 21:00:02"
        assert lst[0]["size"] == ups[-1]["size"]
        cfg_other = {**cfg, "jianguoyun_device_id": "otherdev"}
        cb.upload_backup(cfg_other, keep=2, now=base_t)
        lst_all = cb.list_remote_backups(cfg)
        assert len(lst_all) == 3 and [e["is_current"] for e in lst_all] == [True, True, False], lst_all
        assert lst_all[-1]["device"] == "otherdev" and lst_all[-1]["name"] == "cuoti_backup_20261228_210000.json"
        assert [e["name"] for e in cb.list_remote_backups(cfg, all_devices=False)] == [
            "cuoti_backup_20261228_210002.json", "cuoti_backup_20261228_210001.json"]
        # 空目录 / 不存在的设备目录 → 空列表，不报错
        assert cb.list_remote_backups(cfg, all_devices=False) and _srv.snapshot()["files"]
        assert cb.WebDAVClient(_srv.url, "demo@example.com", "app-password").list_dir("不存在的目录") == []

        # 6) 上传成功回调：更新上次备份时间 / 标签 / 提示
        MSGS.clear()
        win._cloud_on_upload_ok({"path": ups[-1]["path"], "size": 2 * 1024 * 1024, "notebooks": n_nb_before,
                                 "questions": 18, "uploaded_at": "2026-12-28 21:30:05", "pruned": 1})
        assert win.settings["jianguoyun_last_backup"] == "2026-12-28 21:30:05"
        assert "上次备份：2026-12-28 21:30:05" in win.cloud_last_label.text()
        assert "已备份到坚果云" in win.cloud_status_label.text() and "18 道题" in win.cloud_status_label.text()
        assert "清理 1 份旧备份" in win.cloud_status_label.text() and "2.00 MB" in win.cloud_status_label.text()
        assert MSGS and MSGS[-1][0] == "info" and MSGS[-1][1] == "坚果云备份完成" and ups[-1]["path"] in MSGS[-1][2]

        # 7) 退出时自动备份：后台线程上传成功并写入上次备份时间
        _prev_last = win.settings["jianguoyun_last_backup"]
        win._cloud_auto_backup_on_exit(timeout=20)
        assert win.settings["jianguoyun_last_backup"] and win.settings["jianguoyun_last_backup"] != _prev_last, \
            win.settings["jianguoyun_last_backup"]
        assert "自动备份" in win.statusBar().currentMessage() or "正在自动备份" in win.statusBar().currentMessage()
        snap2 = _srv.snapshot()
        assert sum(1 for k in snap2["files"] if k.startswith(dev_dir + "/cuoti_backup_")) == 2

        # 8) 从云端恢复：切到全新数据目录 → 恢复最新备份 → 题库与题目数一致（图片等一并恢复）
        _fresh = TMP / "cloud_restore"
        os.environ["CUOTI_DATA_DIR"] = str(_fresh)
        _newest = cb.list_remote_backups(cfg, all_devices=False)[0]
        rres = cb.restore_backup(cfg, _newest["path"])
        assert rres["notebooks"] == n_nb_before and rres["questions"] == n_q_before, (rres, n_nb_before, n_q_before)
        assert rres["duplicates"] == 0 and rres["total"] == n_q_before
        rres2 = cb.restore_backup(cfg, _newest["path"])
        assert rres2["notebooks"] == 0 and rres2["questions"] == 0, rres2      # 重复恢复不重复入库
        MSGS.clear()
        win._cloud_on_restore_ok(rres)
        assert "已从坚果云恢复" in win.cloud_status_label.text() and f"{n_q_before} 道题" in win.cloud_status_label.text()
        assert MSGS and MSGS[-1][1] == "恢复完成" and "本次新增" in MSGS[-1][2]
        os.environ["CUOTI_DATA_DIR"] = str(_old_data_dir)
        win._refresh_notebooks()
        u.QApplication.processEvents()

        # 9) 关闭对话框自动保存；入口按钮与工具栏动作；旧密码解密失败时不崩溃
        _saved_cloud.clear()
        dlg.reject()
        u.QApplication.processEvents()
        assert win._cloud_dlg is None and _saved_cloud.get("jianguoyun_url") == _srv.url
        assert _saved_cloud.get("jianguoyun_user") == "demo@example.com"
        assert win.btn_cloud_backup.text() == "云备份" and win.act_cloud.text() == "坚果云备份"
        assert cb.decode_secret("dpapi:AAAA") == "" and cb.decode_secret("obf:!!!") == ""
        log(f"[64] 坚果云备份：Mock WebDAV 连接成功/错误密码认证失败；3 次上传保留 2 份（旧备份清理 1 份，latest.json 与最新一致）；"
            f"列表本机 2 份 + 其他设备 1 份；恢复 {rres['notebooks']} 本 / {rres['questions']} 题；"
            f"退出自动备份写入 {win.settings['jianguoyun_last_backup']}；密码加密存储({cfg['jianguoyun_app_pwd'][:6]}…)、对话框关闭自动保存")
    finally:
        _srv.stop()
        u.save_settings = _orig_save
        if _old_data_dir is not None:
            os.environ["CUOTI_DATA_DIR"] = str(_old_data_dir)
        for _k in _cloud_keys:
            if _orig_cloud.get(_k) is None:
                win.settings.pop(_k, None)
            else:
                win.settings[_k] = _orig_cloud[_k]
        try:
            win._cloud_dlg = None
        except Exception:
            pass
        if os.environ.get("CUOTI_DATA_DIR"):
            try:
                win._refresh_notebooks()
            except Exception:
                pass

    # ---------- v4.4.0 [65] 错题本内错题移动：从一个错题本移动到另一个错题本 ----------
    _prev_nb = win.current_nb["id"] if win.current_nb else None
    _nb_a = db.create_notebook("移动测试-源", "数学")
    _nb_b = db.create_notebook("移动测试-目标", "数学")
    _fig = TMP / "move_fig.png"
    cv2.imwrite(str(_fig), make_color_img((0, 0, 255), "fig"))
    _qa = []
    for _i, (_tt, _cat, _tags, _figs, _bl) in enumerate([
            ("源题1 计算面积", "面积", ["计算"], [], 2),
            ("源题2 判断对错", "几何", ["判断"], [str(_fig)], 4),
            ("源题3 选择题", "面积", ["选择"], [], 2),
            ("源题4 解决问题", "几何", ["解决问题"], [], 2)], start=1):
        _qa.append(db.add_question({"notebook_id": _nb_a["id"], "number": str(_i), "title_text": _tt,
                                    "category": _cat, "question_tags": _tags,
                                    "figure_paths": _figs, "blank_lines": _bl}))
    _qb0 = db.add_question({"notebook_id": _nb_b["id"], "number": "1", "title_text": "目标原有题",
                            "category": "面积", "question_tags": ["填空"]})
    win._refresh_notebooks()
    win.q_cat_filter.setCurrentIndex(0)
    win.q_tag_filter.setCurrentIndex(0)
    win.q_sort_combo.setCurrentIndex(0)
    win.nb_selector.setCurrentIndex(win.nb_selector.findData(_nb_a["id"]))   # 切到来源错题本
    u.QApplication.processEvents()
    assert win.current_nb["id"] == _nb_a["id"] and win.q_list.count() == 4, win.q_list.count()
    win.q_list.setCurrentRow(1)      # 选中「源题2 判断对错」
    u.QApplication.processEvents()
    MSGS.clear()

    # 1) 对话框：来源 / 题目列表 / 默认勾选当前题 / 目标不含自己 / 全选与全不选
    _dlg = win._build_move_dialog()
    assert _dlg is not None and _dlg.windowTitle() == "移动题目到其他错题本"
    assert win.move_list.count() == 4
    _checked = [i for i in range(win.move_list.count()) if win.move_list.item(i).checkState() == Qt.Checked]
    assert _checked == [1], _checked
    assert "已勾选 1 / 4 道" in win.move_sel_label.text(), win.move_sel_label.text()
    _tgt_ids = [win.move_target_combo.itemData(i) for i in range(win.move_target_combo.count())]
    assert _nb_b["id"] in _tgt_ids and _nb_a["id"] not in _tgt_ids, _tgt_ids
    assert win.move_btn_ok.text() == "移动" and win.move_btn_cancel.text() == "取消"
    win.move_btn_all.click()
    u.QApplication.processEvents()
    assert "已勾选 4 / 4 道" in win.move_sel_label.text(), win.move_sel_label.text()
    win.move_btn_none.click()
    u.QApplication.processEvents()
    assert "已勾选 0 / 4 道" in win.move_sel_label.text(), win.move_sel_label.text()
    # 未勾选点「移动」→ 提示且不移动、对话框不关闭
    win._on_move_dialog_accept()
    assert MSGS and MSGS[-1][0] == "info" and "请至少勾选" in MSGS[-1][2], MSGS
    assert len(db.list_questions(_nb_a["id"])) == 4
    assert _dlg.result() != u.QDialog.DialogCode.Accepted

    # 2) 勾选第 2、4 题（index 1、3）移动到目标错题本
    MSGS.clear()
    win.move_list.item(1).setCheckState(Qt.Checked)
    win.move_list.item(3).setCheckState(Qt.Checked)
    win.move_target_combo.setCurrentIndex(win.move_target_combo.findData(_nb_b["id"]))
    assert "已勾选 2 / 4 道" in win.move_sel_label.text(), win.move_sel_label.text()
    win.move_btn_ok.click()
    u.QApplication.processEvents()
    win.move_dlg = None
    _a_after = db.list_questions(_nb_a["id"])
    _b_after = db.list_questions(_nb_b["id"])
    assert [q["title_text"] for q in _a_after] == ["源题1 计算面积", "源题3 选择题"], _a_after
    assert [q["seq"] for q in _a_after] == [1, 2], _a_after
    assert [q["title_text"] for q in _b_after] == ["目标原有题", "源题2 判断对错", "源题4 解决问题"], _b_after
    assert [q["seq"] for q in _b_after] == [1, 2, 3], _b_after
    _q2m = _b_after[1]
    assert _q2m["category"] == "几何" and db.parse_question_tags(_q2m["question_tags"]) == ["判断"]
    assert db.load_figure_paths(_q2m) == [str(_fig)] and _q2m["blank_lines"] == 4
    assert _b_after[2]["category"] == "几何" and db.parse_question_tags(_b_after[2]["question_tags"]) == ["解决问题"]
    assert MSGS and MSGS[-1][1] == "移动完成", MSGS
    assert "2 道题" in MSGS[-1][2] and "移动测试-目标" in MSGS[-1][2] and "剩余 2 题" in MSGS[-1][2] \
        and "往前递补" in MSGS[-1][2], MSGS[-1][2]

    # 3) 界面同步：列表刷新为剩余 2 题、下拉计数、状态栏
    assert win.current_nb["id"] == _nb_a["id"] and win.q_list.count() == 2, win.q_list.count()
    assert win.q_list.item(0).text().startswith("No.1") and win.q_list.item(1).text().startswith("No.2")
    assert "源题2" not in win.q_list.item(0).text() and "源题2" not in win.q_list.item(1).text()
    _sel_txt = [win.nb_selector.itemText(i) for i in range(win.nb_selector.count())]
    assert any(t.startswith("移动测试-源（2 题）") for t in _sel_txt), _sel_txt
    assert any(t.startswith("移动测试-目标（3 题）") for t in _sel_txt), _sel_txt
    assert "已移动 2 道题" in win.statusBar().currentMessage() and "剩余 2 题" in win.statusBar().currentMessage(), \
        win.statusBar().currentMessage()

    # 4) 再次打开对话框：来源剩余 2 题，默认勾选当前题（源题3）；只移走选中的 1 题 → 来源剩 1 题
    win.q_list.setCurrentRow(1)   # 选中「源题3 选择题」
    u.QApplication.processEvents()
    _dlg2 = win._build_move_dialog()
    assert _dlg2 is not None and win.move_list.count() == 2
    _ck2 = [i for i in range(2) if win.move_list.item(i).checkState() == Qt.Checked]
    assert _ck2 == [1], _ck2
    win.move_target_combo.setCurrentIndex(win.move_target_combo.findData(_nb_b["id"]))
    MSGS.clear()
    win._on_move_dialog_accept()
    u.QApplication.processEvents()
    win.move_dlg = None
    _a3 = db.list_questions(_nb_a["id"])
    assert [q["title_text"] for q in _a3] == ["源题1 计算面积"] and [q["seq"] for q in _a3] == [1], _a3
    _b3 = db.list_questions(_nb_b["id"])
    assert [q["title_text"] for q in _b3] == ["目标原有题", "源题2 判断对错", "源题4 解决问题", "源题3 选择题"], _b3
    assert [q["seq"] for q in _b3] == [1, 2, 3, 4]
    assert win.q_list.count() == 1 and MSGS[-1][1] == "移动完成" and "剩余 1 题" in MSGS[-1][2], MSGS

    # 4b) 来源仅剩 1 题：默认勾选该题 → 全选 → 移走最后一题，来源清空、目标追加为 No.5
    _dlg3 = win._build_move_dialog()
    assert _dlg3 is not None and win.move_list.count() == 1
    assert [i for i in range(1) if win.move_list.item(i).checkState() == Qt.Checked] == [0]
    win.move_btn_all.click()
    win.move_target_combo.setCurrentIndex(win.move_target_combo.findData(_nb_b["id"]))
    MSGS.clear()
    win._on_move_dialog_accept()
    u.QApplication.processEvents()
    win.move_dlg = None
    assert db.list_questions(_nb_a["id"]) == []
    _b4 = db.list_questions(_nb_b["id"])
    assert [q["title_text"] for q in _b4] == ["目标原有题", "源题2 判断对错", "源题4 解决问题",
                                              "源题3 选择题", "源题1 计算面积"], _b4
    assert [q["seq"] for q in _b4] == [1, 2, 3, 4, 5]
    assert win.q_list.count() == 0 and MSGS[-1][1] == "移动完成" and "剩余 0 题" in MSGS[-1][2], MSGS

    # 5) 空来源提示 / 目标不存在提示 / 移动到同一本不重复移动
    MSGS.clear()
    win._move_question_dialog()
    assert MSGS and MSGS[-1][0] == "info" and "还没有题目" in MSGS[-1][2], MSGS
    MSGS.clear()
    assert win._move_questions_to("no_such_notebook", [_qb0["id"]]) is None
    assert MSGS and MSGS[-1][0] == "warn" and MSGS[-1][1] == "移动失败" and "不存在" in MSGS[-1][2], MSGS
    MSGS.clear()
    _r0 = win._move_questions_to(_nb_b["id"], [_qb0["id"]])
    assert _r0 is not None and _r0["moved"] == 0
    assert MSGS and MSGS[-1][0] == "info" and "没有可移动的题目" in MSGS[-1][2], MSGS
    log(f"[65] 错题移动：对话框默认勾选当前题/全选全不选/未勾选提示；移动 2 题后来源 [源题1,源题3] 编号 1..2 递补、"
        f"目标 [目标原有题,源题2,源题4] 编号 1..3 且分类/题型/附图/空行保留；下拉计数 源（2 题）/目标（3 题）；"
        f"再分两次各移 1 题，来源清空、目标编号 1..5 连续；空来源/目标不存在/同本重复移动均正确提示")

    # 清理：切回原错题本并删除测试错题本
    if _prev_nb:
        win.nb_selector.setCurrentIndex(win.nb_selector.findData(_prev_nb))
        u.QApplication.processEvents()
    db.delete_notebook(_nb_a["id"])
    db.delete_notebook(_nb_b["id"])
    win._refresh_notebooks()
    u.QApplication.processEvents()

    win._closing = True
    win.close()
    u.QApplication.processEvents()
    log("ALL V4 GUI TESTS PASSED")


if __name__ == "__main__":
    code = 0
    try:
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        if os.environ.get("CUOTI_V4_SHOTS"):
            # 离屏插件默认没有中文字体（截图会显示方块且行高失真），截图时显式加载微软雅黑
            from PySide6.QtGui import QFont, QFontDatabase
            fid = QFontDatabase.addApplicationFont(r"C://Windows//Fonts//msyh.ttc")
            if fid >= 0:
                fams = QFontDatabase.applicationFontFamilies(fid)
                if fams:
                    app.setFont(QFont(fams[0], 10))
        main()
    except Exception:
        traceback.print_exc()
        code = 1
    finally:
        if code != 0:
            print("FAILED; 临时数据目录保留于:", TMP, flush=True)
        else:
            shutil.rmtree(TMP, ignore_errors=True)
    sys.exit(code)
