"""PySide6 原生桌面界面 v4.0（Qt Widgets，非网页套壳）。

v4.0 —— 向导式四步整理 + 组卷打印：
- 第 1 步 导入与预处理：导入后先做调整（旋转 / 裁剪（截图）/ 漂白 / 角度矫正 / 透视矫正），点「完成调整」后只保存
  调整后的照片、不做自动预处理；随后进入预处理页：可点「一键预处理」自动完成（透视矫正 + 文字正立 + 去手写 +
  漂白 + 清晰增强），也可在左侧逐项点选功能自行处理，每一步都可单独撤销 / 重做；
- 第 2 步 智能分题框选：自动 OCR 分题 + 配图检测，勾选要整理的题目，可手动框选 / 拼题 / 连图；
- 第 3 步 识别排版与配图：上方原题图片，下方排好版的题面文字与所选配图，右侧打印效果实时预览；
  点击配图可「以图搜图（全网）」或「按题干搜学习网站（学科网 / 小猿搜题 / 作业帮…）」，结果在右侧停靠栏预览；
- 第 4 步 加入题库：查重并提示重复录入，题目与绑定附图一起入库，完成后自动进入组卷打印；
- 组卷打印：左侧勾选错题本题目加入本次组卷列表，按分栏（一页两列）/ 单页（一页一列）排到 A4 页面，
  右侧实时预览，可导出 PDF / 分页 PNG，或直接调用电脑打印机打印；
- 全局撤销 / 重做：默认记忆最近 15 步操作（Ctrl+Z / Ctrl+Y）。

v4.0.5 新增：
- 透视矫正支持「自己选点」：几何题拍弯曲时，可在题目四角依次点选 4 个点做透视矫正；
- 第 2 步「纯几何图入题」：纯几何图不识别文字，直接以第 1 步校正后的原图区域入题（可补充说明文字）；
- 题目来源（选填）、自定义题目分类（可管理）、题型标签（选择 / 判断 / 计算 / 几何 / 解决问题）；
- 自动编号：按入库时间从 1 开始递增（No.1、No.2……），每个错题本独立编号；组卷打印可按分类 / 标签筛选。

v4.0.6 修正：
- 去手写（含加强档）不再“保护”被 OCR 读成文字的手写算式 / 手写标注：只保护 AI 判定确实像印刷体的字符，
  手写算式、手写答案、图上手写标注都能被擦掉；加强档手写阈值最宽（印刷占比 ≥ 0.86 才保护）；
- 涂抹擦除：笔刷半径按画布实际缩放换算（屏幕上看到的笔迹宽度 = 实际擦除范围，原实现固定按短边 0.7% 计算，
  对高分辨率照片只有几像素所以“涂了没变化”）；新增「涂抹方式：白色覆盖（直接涂白原图）/ 智能修复（inpaint 并外扩掩码）」、
  「笔刷力度：细 / 中 / 粗」，设置持久化。

v4.0.7 新增：
- 题干出现后自动去 作业帮 / 小猿搜题 尝试搜题：第 3 步选中题目 / 重排完成 / 进入第 3 步时，后台异步用当前题干
  检索作业帮题目页（抓取题干 + 答案 + 解析）与小猿搜题；结果列在排版文字下方，可点选查看答案解析、双击或
  「浏览器打开」看原页面；「作业帮搜题」「小猿搜题」按钮可随时手动重搜；纯几何图无题干文字时提示先补充说明文字。

v4.0.8 修正：
- 备份导入保留错题本原始 id（原实现新建错题本会生成新 id，题目仍关联旧 id 导致全部被跳过、只出现空本）；
  导出备份默认把本地图片以内嵌 data URI 打包，导入时写回当前数据目录，跨版本/换目录不丢图；
  导入完成提示显示备份内题目总数，便于核对。

v4.0.9 新增：
- 错题本管理右侧外显「快速分组」标签：分类与题型标签点选即时保存，无需打开「编辑题目」；
  题型标签新增「填空」「操作」，并支持自定义标签（全局保存，同步第 4 步入库、编辑题目与组卷筛选）；
- 选择题选项自动排版：选项另起一行平分整行，单行放不下则一个选项一行；
  在重排、错题本详情、PDF / 实时预览 / 打印中统一生效。

v4.1.0 新增：
- 第 1 步导入页「＋ 同屏再导入一张」：多张试卷图片同屏载入（缩略图条可切换编辑），每页调整 / 预处理结果独立保留；
- 第 2 步跨页同屏框选与拼合：多页在画布垂直同屏显示，可分别框选题块并按页序「跨页拼合」为一道题
  （文字按页序合并、题面原图上下拼合）；新增「框选为附图」按钮，框选区域直接绑定为指定题目的附图；
- 错题本管理「加入附图」：为单道已入库题目追加本地图片（可多选），并在详情区展示 / 单张移除。

v4.1.1 修正：
- 修复「＋ 同屏再导入一张」与「加入附图」按钮点击无反应：clicked 信号会附带 checked 布尔值，
  原槽函数把它当成 files 参数导致直接跳过文件选择框；
- 「增加附图」改为进入导入照片页面，旋转 / 裁剪等调整完成后点「完成附图并绑定到选题」，
  自动把处理结果作为附图绑定回错题本中原先选中的题目（中断时恢复此前工作区）；
- 错题本详情中题目附图移至题干文字下方。

v4.3.0 新增：
- 坚果云（WebDAV）云备份：工具栏「坚果云备份」/ 错题本管理页「云备份」打开对话框，可填写账号与应用密码（DPAPI 加密保存）、
  测试连接、立即上传整库备份（内嵌图片，每台设备独立目录 + 自动清理旧备份）、从云端恢复（列出本机与其他设备的全部备份，
  选择后合并导入，重复题自动跳过）；可选「退出程序时自动备份」。
"""
from __future__ import annotations

import copy
import hashlib
import os
import re
import shutil
import socket
import sys
import tempfile
import threading
import uuid
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from PySide6.QtCore import QEvent, QSize, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import (QAction, QColor, QCursor, QDesktopServices, QFont, QIcon, QKeySequence,
                           QPixmap)
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
    QFormLayout, QFrame, QGridLayout, QGroupBox, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListView, QListWidget,
    QListWidgetItem, QMainWindow, QMenu, QMessageBox, QPlainTextEdit, QProgressBar, QPushButton,
    QRadioButton, QScrollArea, QSizePolicy, QSpinBox, QSplitter, QStackedWidget, QTextEdit, QToolBar,
    QVBoxLayout, QWidget,
)

from . import cloud_backup, db
from .config import APP_TITLE, VERSION, images_dir, load_settings, save_settings
from .image_processing import (
    BinaryHandwritingSegmenter, HandwritingSegmenter, PreprocessResult, bleach_page, clarity_score,
    cleanup_residue, clean_scan_artifacts, crop_rect, enhance_document, estimate_skew_angle,
    load_image, preprocess_page,
    rectify_perspective, rectify_perspective_points, remove_handwriting, rotate_image, save_image,
)
from .ocr_engine import (
    FormulaRecognizer, OCREngine, OCRLine, QuestionRegion, detect_figures, detect_formulas,
    fillblank_handwriting_mask, residue_handwriting_mask, split_questions,
)
from .print_export import (
    PAGE_SIZES,
    PrintItem, PrintOptions, build_pdf, default_printer_name, export_png_pages, pdf_page_count,
    print_pdf, suggested_prefix,
)
from .reflow import ReflowOptions, format_choices, reflow_text
from .search_engine import (
    ENGINE_MAP, SearchCandidate, reverse_image_search, search_question, search_question_sources,
    site_search_urls,
)
from .text_export import blocks_to_plain_text, export_docx, export_txt
from .undo import HistoryStack
from .ui_widgets import IMAGE_EXTS, CameraDialog, PhotoCanvas, qpixmap

# 右侧搜图面板的检索方式（界面文字 → 内部引擎）
SEARCH_MODES: list[tuple[str, str]] = [
    ("按题干搜学习网站（学科网/小猿/作业帮）", "study_all"),
    ("以图搜图（全网）", "reverse"),
    ("仅学科网", "zxxk"),
    ("仅第一试卷网", "shijuan1"),
    ("仅小猿搜题", "yuanfudao"),
    ("仅作业帮", "zuoyebang"),
    ("百度图片", "baidu"),
    ("Bing 图片", "bing"),
]

STYLE = """
QLabel#h1 { font-size: 15pt; font-weight: 700; color: #111827; }
QLabel#stepTitle { font-size: 12pt; font-weight: 700; color: #1d4ed8; }
QLabel#hint { color: #6b7280; }
QLabel#infoOk { color: #166534; background: #f0fdf4; border: 1px solid #bbf7d0; padding: 6px; border-radius: 4px; }
QLabel#infoWarn { color: #b45309; background: #fffbeb; border: 1px solid #fde68a; padding: 6px; border-radius: 4px; }
QPushButton#primary { background: #2563eb; color: white; font-weight: 600; padding: 6px 16px; border-radius: 6px; }
QPushButton#primary:hover { background: #1d4ed8; }
QPushButton#primary:disabled { background: #93c5fd; }
QListWidget#nav { border: 1px solid #e5e7eb; border-radius: 6px; font-size: 10.5pt; }
QListWidget#nav::item { padding: 10px 8px; }
QListWidget#nav::item:selected { background: #dbeafe; color: #1d4ed8; font-weight: 700; }
QListWidget#ops { border: 1px solid #e5e7eb; border-radius: 6px; }
QListWidget#ops::item { padding: 9px 6px; }
QListWidget#figList { border: 1px solid #e5e7eb; border-radius: 6px; background: #fafafa; }
"""


DEFAULT_TAG_ORDER = ["填空", "判断", "选择", "计算", "操作", "解决问题", "几何"]


class CloudTask(QThread):
    """坚果云网络操作后台线程：完成时发出 done(ok, 错误信息, 结果)。"""

    done = Signal(bool, str, object)

    def __init__(self, fn, parent=None):
        super().__init__(parent)
        self._fn = fn

    def run(self):
        try:
            res = self._fn()
            self.done.emit(True, "", res)
        except Exception as exc:  # noqa: BLE001 - 错误原文要展示给用户
            self.done.emit(False, str(exc) or exc.__class__.__name__, None)


def _ordered_tags(preferred: list[str] | None, all_tags: list[str] | None) -> list[str]:
    """合并「自定义题型顺序」与全部可用题型：自定义顺序在前，其余按出现顺序追加在后。"""
    out: list[str] = []
    for t in (preferred or []):
        t = str(t).strip()
        if t and t not in out:
            out.append(t)
    for t in (all_tags or []):
        t = str(t).strip()
        if t and t not in out:
            out.append(t)
    return out


def _cols_style_text(cols: int) -> str:
    return {1: "单页（一页一列）", 2: "分栏（一页两列）", 3: "分栏（一页三列）"}.get(int(cols), "分栏（一页两列）")


def _sort_bank_questions(qs: list[dict], mode: int, tag_order: list[str] | None = None,
                         cat_order: list[str] | None = None) -> list[dict]:
    """题库列表排序：0=编号升序（默认，未编号排最后） 1=编号降序 2=最新入库在前
    3=按题型分组（题型按自定义顺序，同题型在一起，组内编号升序）
    4=按分类分组（同分类在一起，组内编号升序）。"""
    out = list(qs)
    if mode == 1:
        out.sort(key=lambda q: -(int(q.get("seq") or 0)))
    elif mode == 2:
        out.sort(key=lambda q: q.get("created_at") or "", reverse=True)
    elif mode == 3:
        order = list(tag_order or [])

        def _key3(q):
            tags = db.parse_question_tags(q.get("question_tags", ""))
            ranks = [order.index(t) for t in tags if t in order]
            return (min(ranks) if ranks else 10 ** 6,
                    int(q.get("seq") or 0) or 10 ** 9, q.get("created_at") or "")

        out.sort(key=_key3)
    elif mode == 4:
        co = list(cat_order or [])

        def _key4(q):
            c = q.get("category") or "未分类"
            return (co.index(c) if c in co else 10 ** 6,
                    int(q.get("seq") or 0) or 10 ** 9, q.get("created_at") or "")

        out.sort(key=_key4)
    else:
        out.sort(key=lambda q: (int(q.get("seq") or 0) or 10 ** 9, q.get("created_at") or ""))
    return out


class MainWindow(QMainWindow):
    qsearch_done = Signal(str, object)          # 题干搜题后台线程 → 主线程：(缓存键, 搜题结果 dict)

    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_TITLE}  v{VERSION}")
        try:
            _logo = Path(__file__).resolve().parent.parent / "assets" / "logo.png"
            if not _logo.exists() and getattr(sys, "_MEIPASS", None):
                _logo = Path(sys._MEIPASS) / "assets" / "logo.png"
            if _logo.exists():
                self.setWindowIcon(QIcon(str(_logo)))
        except Exception:
            pass
        self.resize(1440, 920)
        self.setAcceptDrops(True)
        self.setStyleSheet(STYLE)
        self.settings = load_settings()
        self.ocr = OCREngine()
        self.formula = FormulaRecognizer(self.settings.get("formula_engine", "auto"))

        # —— 向导状态 ——
        self.original_image: np.ndarray | None = None     # 刚导入的原始照片（重置调整用）
        self.page_image: np.ndarray | None = None         # 调整后的照片（预处理对象）
        self.processed: PreprocessResult | None = None    # 一键预处理 / 追加处理结果
        # adjust=第 1 步照片调整；ready=已完成调整、待预处理（可一键预处理或逐项自行处理）；processed=预处理完成
        self.step1_phase = "adjust"
        self.step1_cropping = False
        self.step1_quad_mode = False                      # 选点透视矫正：在画布上自己点四角
        self.pure_figure_mode = False                     # 第②步：纯几何图入题（原图校正后直接入题）
        self.regions: list[QuestionRegion] = []
        self.keep_ids: set[int] = set()                   # 勾选“纳入整理”的题目（id(reg)）
        self.checked_regions: set[int] = set()            # 当前点选/操作的框索引
        self.stitch_source: int | None = None
        self.link_figure_source: int | None = None
        self.formula_box_mode = False
        self.figure_box_mode = False                      # 第②步：框选一块区域直接作为附图绑定题目
        self.page_docs: list[dict] = []                   # 同屏导入的多页：[{"name","path","image"}]
        self.active_page = 0                              # 第①步当前正在调整/预处理的页序号
        self.page_offsets: list[tuple[int, int, int]] = []  # 同屏长图 y 区间 -> page_idx
        self._composite_cache: tuple | None = None        # (签名, 合成图) 缓存，避免重复拼接大图
        self.opt_erase = False
        # 漂白保护：第 1 步框选的矩形不参与漂白（坐标基于当前页图像）
        self.bleach_protect_rects: list[tuple[int, int, int, int]] = []
        self.bleach_protect_mode = False
        self.erase_white = bool(self.settings.get("erase_white_cover", True))   # True=白色覆盖（直接涂白） False=智能修复
        self.erase_brush = max(0, min(2, int(self.settings.get("erase_brush_size", 1))))  # 0=细 1=中 2=粗
        self._pipeline_token = 0                          # 图像每变化一次 +1
        self._split_for = -1                              # 已按哪个 token 做过智能分题
        self._restoring = False
        self._nav_guard = False

        # —— 重排 / 配图 / 预览 ——
        self.reflow_current: QuestionRegion | None = None
        self.reflow_cache: dict[int, str] = {}            # id(reg) -> 重排稿（含未应用的编辑）
        self._reflow_loading = False
        self._fig_current: QuestionRegion | None = None
        self._print_dirty = True
        self._closing = False
        self._preview_pages: list[str] = []
        self._preview_page_idx = 0
        self._preview_tmp = tempfile.mkdtemp(prefix="cuoti_preview_")
        self._paper_pages: list[str] = []
        self._paper_page_idx = 0
        self._paper_tmp = tempfile.mkdtemp(prefix="cuoti_paper_")

        # —— 搜图（右侧停靠栏） ——
        self.search_candidates: list[SearchCandidate] = []
        self._search_ctx: dict = {}
        self._search_hint_text = ""

        # —— 题干搜题（作业帮 / 小猿搜题，第 3 步题干出现后自动尝试） ——
        self._qs_cache: dict[str, dict] = {}
        self._qs_loading_key = ""
        self._qs_key = ""
        self._qs_cur: SearchCandidate | None = None
        self._qs_enabled = os.environ.get("CUOTI_DISABLE_AUTO_QSEARCH", "").strip().lower() not in ("1", "true", "yes")
        self.qsearch_done.connect(self._on_qsearch_done)
        self._qs_timer = QTimer(self)
        self._qs_timer.setSingleShot(True)
        self._qs_timer.setInterval(700)
        self._qs_timer.timeout.connect(self._auto_search_current_question)

        # —— 错题本 / 队列 / 撤销 ——
        self.current_nb = None
        self.batch_queue: list[Path] = []
        # 错题本「增加附图」流程：选中题目 → 导入照片页制作附图 → 完成后绑定回本题
        self.bank_figure_mode = False
        self.bank_figure_qid = ""
        self._wizard_snapshot: dict | None = None
        self.history = HistoryStack(int(self.settings.get("undo_depth", 15)))
        self._selftest = False
        self._preview_timer = QTimer(self)
        self._preview_timer.setSingleShot(True)
        self._preview_timer.setInterval(380)
        self._preview_timer.timeout.connect(self._render_reflow_preview)
        self._paper_timer = QTimer(self)
        self._paper_timer.setSingleShot(True)
        self._paper_timer.setInterval(380)
        self._paper_timer.timeout.connect(self._render_paper_preview)

        self._build_ui()
        self._refresh_notebooks()
        self._update_undo_ui()
        self._show_page(0)
        self.statusBar().showMessage(self._idle_status())

    # =====================================================================
    # UI 搭建
    # =====================================================================
    def _idle_status(self) -> str:
        seg4 = HandwritingSegmenter.instance().available
        dis = BinaryHandwritingSegmenter.instance().available
        ai = "双模型" if (seg4 and dis) else ("单模型" if (seg4 or dis) else "规则")
        return (f"就绪 · OCR：{self.ocr.status} · 去手写：{ai} · 公式：{self.formula.engine_name}"
                f" · 撤销可记忆最近 {self.history.limit} 步 · 可直接把试卷图片拖进窗口")

    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        h = QHBoxLayout(root)
        h.setContentsMargins(8, 8, 8, 8)
        h.addWidget(self._build_sidebar())

        # 单个画布实例在第 ① 步（调整/预处理）与第 ② 步（分题框选）之间复用
        self.canvas = PhotoCanvas(self)
        self.canvas.box_drawn.connect(self._on_box_drawn)
        self.canvas.erase_strokes.connect(self._on_erase_stroke)
        self.canvas.box_clicked.connect(self._on_box_clicked)
        self.canvas.box_delete.connect(self._delete_region)
        self.canvas.box_plus.connect(self._on_box_plus)
        self.canvas.cancel_mode.connect(self._cancel_modes)
        self.canvas.file_dropped.connect(self._handle_dropped_paths)
        self.canvas.quad_picked.connect(self._on_quad_picked)

        self.page_stack = QStackedWidget()
        self.page_stack.addWidget(self._build_step1())      # 0
        self.page_stack.addWidget(self._build_step2())      # 1
        self.page_stack.addWidget(self._build_step3())      # 2
        self.page_stack.addWidget(self._build_step4())      # 3
        self.page_stack.addWidget(self._build_paper_page())  # 4
        self.page_stack.addWidget(self._build_notebook_page())  # 5
        h.addWidget(self.page_stack, 1)

        self._build_toolbar()
        self._build_search_dock()

        self.progress = QProgressBar()
        self.progress.setMaximumWidth(190)
        self.progress.setVisible(False)
        self.statusBar().addPermanentWidget(self.progress)
        self.queue_label = QLabel("")
        self.statusBar().addPermanentWidget(self.queue_label)
        self._refresh_category_combos()

    def eventFilter(self, obj, event):
        """右侧预览随窗口 / 分隔条 / 滚动视口尺寸变化实时重新缩放（放大窗口后预览同步变大）。"""
        try:
            if (event.type() == QEvent.Type.Resize and hasattr(self, "paper_preview_scroll")
                    and obj is self.paper_preview_scroll.viewport()):
                QTimer.singleShot(0, self._show_paper_page)
        except Exception:
            pass
        return super().eventFilter(obj, event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "page_stack"):
            QTimer.singleShot(0, self._on_window_resized)

    def _on_window_resized(self):
        for fn in ("_rescale_reflow_preview", "_show_preview_page", "_show_paper_page"):
            try:
                getattr(self, fn)()
            except Exception:
                pass

    def _build_toolbar(self):
        tb = QToolBar("快捷操作")
        tb.setMovable(False)
        self.addToolBar(tb)
        tb.addAction("导入照片", self._import_image)
        tb.addAction("摄像头拍照", self._camera_capture)
        self.act_next = tb.addAction("下一张（队列）", self._next_in_queue)
        tb.addSeparator()
        self.act_undo = QAction("撤销", self)
        self.act_undo.setShortcut(QKeySequence.Undo)
        self.act_undo.setToolTip("撤销上一步操作（Ctrl+Z），默认记忆最近 15 步")
        self.act_undo.triggered.connect(self._undo)
        tb.addAction(self.act_undo)
        self.act_redo = QAction("重做", self)
        self.act_redo.setShortcut(QKeySequence.Redo)
        self.act_redo.setToolTip("重做被撤销的操作（Ctrl+Y）")
        self.act_redo.triggered.connect(self._redo)
        tb.addAction(self.act_redo)
        tb.addSeparator()
        tb.addAction("组卷打印", lambda: self._show_page(4))
        tb.addAction("错题本", lambda: self._show_page(5))
        tb.addSeparator()
        self.act_cloud = tb.addAction("坚果云备份", lambda: self._cloud_backup_dialog())
        self.act_cloud.setToolTip("把题库备份到坚果云 WebDAV / 从云端恢复（v4.3.0）")

    def _build_sidebar(self) -> QWidget:
        side = QWidget()
        side.setFixedWidth(206)
        v = QVBoxLayout(side)
        v.setContentsMargins(0, 0, 4, 0)
        title = QLabel("Ant错题本")
        title.setStyleSheet("font-size: 14pt; font-weight: 800; color:#1d4ed8;")
        v.addWidget(title)
        sub = QLabel("拍一张 → 四步整理成册")
        sub.setObjectName("hint")
        v.addWidget(sub)

        self.nav_list = QListWidget()
        self.nav_list.setObjectName("nav")
        for text in ("① 导入与预处理", "② 智能分题框选", "③ 识别排版与配图",
                     "④ 加入题库", "组卷打印", "错题本管理"):
            self.nav_list.addItem(text)
        self.nav_list.setSpacing(2)
        self.nav_list.currentRowChanged.connect(self._on_nav_changed)
        v.addWidget(self.nav_list, 1)

        nb_box = QGroupBox("当前错题本")
        nv = QVBoxLayout(nb_box)
        self.nb_selector = QComboBox()
        self.nb_selector.currentIndexChanged.connect(self._on_nb_changed)
        nv.addWidget(self.nb_selector)
        tip = QLabel("入库 / 组卷都作用于当前错题本")
        tip.setObjectName("hint")
        tip.setWordWrap(True)
        nv.addWidget(tip)
        v.addWidget(nb_box)
        return side

    # ---------- 第 1 步：导入 → 调整照片 → 预处理（一键预处理 / 逐项自行处理） ----------
    def _build_step1(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        self.s1_title = QLabel("第 1 步 · 调整照片与预处理")
        self.s1_title.setObjectName("h1")
        v.addWidget(self.s1_title)
        self.s1_hint = QLabel("")
        self.s1_hint.setObjectName("hint")
        self.s1_hint.setWordWrap(True)
        v.addWidget(self.s1_hint)

        sp = QSplitter(Qt.Horizontal)
        # 左：可选操作列表
        left = QWidget()
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 0, 0)
        ops_title = QLabel("处理操作（功能标签显示状态：\n已执行再点=撤销，已撤销再点=重做）")
        ops_title.setWordWrap(True)
        lv.addWidget(ops_title)
        self.ops_list = QListWidget()
        self.ops_list.setObjectName("ops")
        self.ops_list.setWordWrap(True)
        self.ops_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.ops_list.itemClicked.connect(self._on_op_clicked)
        lv.addWidget(self.ops_list, 1)
        left.setMinimumWidth(236)
        sp.addWidget(left)

        # 中：画布
        self.s1_canvas_holder = QWidget()
        self.s1_canvas_layout = QVBoxLayout(self.s1_canvas_holder)
        self.s1_canvas_layout.setContentsMargins(0, 0, 0, 0)
        sp.addWidget(self.s1_canvas_holder)

        # 右：结果与主按钮
        right = QWidget()
        right.setMinimumWidth(270)
        right.setMaximumWidth(320)
        rv = QVBoxLayout(right)
        rv.setContentsMargins(4, 0, 0, 0)
        self.s1_result = QLabel("")
        self.s1_result.setWordWrap(True)
        self.s1_result.setStyleSheet("background:#f8fafc; border:1px solid #e2e8f0; padding:8px; border-radius:6px;")
        rv.addWidget(self.s1_result)
        self.s1_add_page_btn = QPushButton("＋ 同屏再导入一张")
        self.s1_add_page_btn.setToolTip("再导入一张试卷图片并与当前图片同屏处理，第②步支持跨页拼合")
        # clicked 会附带 checked(bool)，必须屏蔽，否则会被误当作 files 参数导致按钮无反应
        self.s1_add_page_btn.clicked.connect(lambda _=False: self._add_page_same_screen())
        rv.addWidget(self.s1_add_page_btn)
        rv.addWidget(QLabel("同屏图片（点击切换处理）："))
        self.s1_page_strip = QListWidget()
        self.s1_page_strip.setMaximumHeight(96)
        self.s1_page_strip.setIconSize(QSize(28, 28))
        self.s1_page_strip.currentRowChanged.connect(self._switch_active_page)
        rv.addWidget(self.s1_page_strip)
        tip2 = QLabel("提示：\n· 拖入照片后先旋转 / 裁剪 / 漂白 / 角度矫正 / 透视矫正；点「完成调整，进入预处理」只保存调整结果，不做自动预处理；\n"
                      "· 进入预处理页后，可点右侧「一键预处理」自动完成（透视矫正 + 文字正立 + 去手写 + 漂白 + 增强），"
                      "也可在左侧逐项点选去手写 / 漂白 / 增强 / 角度矫正 / 透视矫正等自行处理；\n"
                      "· 左侧功能标签显示每步状态：已执行的再点一次即撤销该步，已撤销的再点一次即重做；\n"
                      "· 也可用顶部「撤销上一步 / 重做」或 Ctrl+Z / Ctrl+Y（最多记忆最近 15 步）。")
        tip2.setObjectName("hint")
        tip2.setWordWrap(True)
        rv.addWidget(tip2)
        rv.addStretch()
        self.s1_preprocess_btn = QPushButton("一键预处理")
        self.s1_preprocess_btn.setObjectName("primary")
        self.s1_preprocess_btn.setMinimumHeight(40)
        self.s1_preprocess_btn.setToolTip(
            "一键自动完成：透视矫正 + 文字正立 + AI 去手写（黑+彩+填空语义）+ 页面漂白 + 清晰增强")
        self.s1_preprocess_btn.clicked.connect(self._preprocess_page)
        self.s1_preprocess_btn.setVisible(False)
        rv.addWidget(self.s1_preprocess_btn)
        self.s1_primary_btn = QPushButton("完成调整，进入预处理 →")
        self.s1_primary_btn.setObjectName("primary")
        self.s1_primary_btn.setMinimumHeight(38)
        self.s1_primary_btn.clicked.connect(self._s1_primary)
        rv.addWidget(self.s1_primary_btn)
        # 错题本「增加附图」专用完成/取消按钮（仅制作附图时显示）
        self.s1_figure_done_btn = QPushButton("完成附图并绑定到选题 ✓")
        self.s1_figure_done_btn.setObjectName("primary")
        self.s1_figure_done_btn.setMinimumHeight(40)
        self.s1_figure_done_btn.clicked.connect(lambda _=False: self._finish_bank_figure())
        self.s1_figure_done_btn.setVisible(False)
        rv.addWidget(self.s1_figure_done_btn)
        self.s1_figure_cancel_btn = QPushButton("取消制作附图，返回错题本")
        self.s1_figure_cancel_btn.clicked.connect(lambda _=False: self._cancel_bank_figure())
        self.s1_figure_cancel_btn.setVisible(False)
        rv.addWidget(self.s1_figure_cancel_btn)
        sp.addWidget(right)
        sp.setSizes([250, 760, 300])
        v.addWidget(sp, 1)
        return w

    # ---------- 第 2 步：智能分题框选 ----------
    def _build_step2(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        top = QHBoxLayout()
        t = QLabel("第 2 步 · 智能分题框选：勾选需要整理的题目")
        t.setObjectName("h1")
        top.addWidget(t)
        top.addStretch()
        self.col_combo = QComboBox()
        self.col_combo.addItems(["自动检测", "一页一列", "一页两列"])
        top.addWidget(QLabel("分题栏数："))
        top.addWidget(self.col_combo)
        b_resplit = QPushButton("重新智能分题")
        b_resplit.clicked.connect(lambda: self._auto_split(silent=False))
        top.addWidget(b_resplit)
        v.addLayout(top)

        bar = QHBoxLayout()
        self.btn_manual = QPushButton("手动框选")
        self.btn_manual.setCheckable(True)
        self.btn_manual.clicked.connect(self._toggle_manual)
        bar.addWidget(self.btn_manual)
        self.btn_pure_fig = QPushButton("纯几何图入题")
        self.btn_pure_fig.setCheckable(True)
        self.btn_pure_fig.setToolTip(
            "纯几何图（无文字）：拖拽框选图形区域，以第 1 步校正后的原图直接入题；\n"
            "不需要 OCR 文字，第③步可补充说明，打印时以原图作为题面")
        self.btn_pure_fig.clicked.connect(self._toggle_pure_figure)
        bar.addWidget(self.btn_pure_fig)
        self.btn_fig_box = QPushButton("框选为附图")
        self.btn_fig_box.setCheckable(True)
        self.btn_fig_box.setToolTip("拖拽框选一块区域，直接作为当前选中题目的附图（不 OCR，可跨页）")
        self.btn_fig_box.clicked.connect(self._toggle_figure_box)
        bar.addWidget(self.btn_fig_box)
        self.btn_cross_merge = QPushButton("跨页拼合")
        self.btn_cross_merge.setToolTip("勾选不同页的题目块后按页序拼成一道题（文字与题面原图一起合并）")
        self.btn_cross_merge.clicked.connect(self._cross_page_merge)
        bar.addWidget(self.btn_cross_merge)
        self.btn_erase = QPushButton("涂抹擦除")
        self.btn_erase.setCheckable(True)
        self.btn_erase.clicked.connect(self._toggle_erase)
        bar.addWidget(self.btn_erase)
        for text, slot in [("公式框选转 LaTeX", self._formula_box_mode),
                           ("拼合选中题目", self._merge_selected),
                           ("删除选中", self._remove_selected_regions),
                           ("全选", lambda: self._set_all_keep(True)),
                           ("全不选", lambda: self._set_all_keep(False))]:
            b = QPushButton(text)
            b.clicked.connect(slot)
            bar.addWidget(b)
        bar.addStretch()
        v.addLayout(bar)

        sp = QSplitter(Qt.Horizontal)
        self.s2_canvas_holder = QWidget()
        self.s2_canvas_layout = QVBoxLayout(self.s2_canvas_holder)
        self.s2_canvas_layout.setContentsMargins(0, 0, 0, 0)
        sp.addWidget(self.s2_canvas_holder)

        right = QWidget()
        right.setMinimumWidth(360)
        rv = QVBoxLayout(right)
        rv.setContentsMargins(4, 0, 0, 0)
        lab = QLabel("检测到的题目（勾选 = 纳入整理；点题框可选中后操作，＋ 可定框 / 连图 / 拼题）")
        lab.setWordWrap(True)
        rv.addWidget(lab)
        self.region_list = QListWidget()
        self.region_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.region_list.setTextElideMode(Qt.ElideRight)
        self.region_list.itemChanged.connect(self._on_region_checked)
        self.region_list.itemClicked.connect(self._on_region_clicked)
        rv.addWidget(self.region_list, 1)
        self.s2_count = QLabel("已勾选 0 道题纳入整理")
        self.s2_count.setStyleSheet("color:#1d4ed8; font-weight:600;")
        rv.addWidget(self.s2_count)
        sp.addWidget(right)
        sp.setSizes([780, 430])
        v.addWidget(sp, 1)

        bot = QHBoxLayout()
        b_prev = QPushButton("← 上一步：导入与预处理")
        b_prev.clicked.connect(lambda: self._show_page(0))
        bot.addWidget(b_prev)
        bot.addStretch()
        self.btn_s2_next = QPushButton("下一步：识别排版与配图 →")
        self.btn_s2_next.setObjectName("primary")
        self.btn_s2_next.clicked.connect(lambda: self._goto_step(3))
        bot.addWidget(self.btn_s2_next)
        v.addLayout(bot)
        return w

    # ---------- 第 3 步：识别排版与配图（上方原题 / 下方文字+配图 / 右侧实时预览） ----------
    def _build_step3(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        top = QHBoxLayout()
        t = QLabel("第 3 步 · 文字识别 + 重新排版：上方原题图片，下方排好版文字与所选配图")
        t.setObjectName("h1")
        top.addWidget(t)
        top.addStretch()
        for text, slot in [("导出 Word", self._export_etext_docx), ("导出 TXT", self._export_etext_txt),
                           ("复制全文", self._copy_etext)]:
            b = QPushButton(text)
            b.clicked.connect(slot)
            top.addWidget(b)
        v.addLayout(top)

        sp = QSplitter(Qt.Horizontal)
        # 左：题目列表
        left = QWidget()
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 0, 0)
        lv.addWidget(QLabel("题目列表（选一题，编辑一题）"))
        self.reflow_list = QListWidget()
        self.reflow_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.reflow_list.setTextElideMode(Qt.ElideRight)
        self.reflow_list.currentRowChanged.connect(self._on_reflow_selected)
        lv.addWidget(self.reflow_list, 1)
        tip = QLabel("未应用的编辑也会实时进入右侧打印预览；点「应用到文字」写回题目并同步打印。")
        tip.setObjectName("hint")
        tip.setWordWrap(True)
        lv.addWidget(tip)
        left.setMinimumWidth(190)
        sp.addWidget(left)

        # 中：原题画面（框体高度可自由拖动调节） + 排版文字 + 所选配图
        mid = QWidget()
        m_lay = QVBoxLayout(mid)
        m_lay.setContentsMargins(4, 0, 4, 0)
        m_lay.setSpacing(0)

        self.reflow_vsplit = QSplitter(Qt.Vertical)
        self.reflow_vsplit.setChildrenCollapsible(False)
        self.reflow_vsplit.setHandleWidth(8)
        self.reflow_vsplit.setStyleSheet(
            "QSplitter::handle{background:#cbd5e1; border-radius:3px;}"
            "QSplitter::handle:hover{background:#60a5fa;}")

        # 上：原题画面（高度由分隔条自由调节，方便放大观察原题文字）
        top_box = QWidget()
        tb = QVBoxLayout(top_box)
        tb.setContentsMargins(0, 0, 0, 0)
        tb.setSpacing(3)
        ov_head = QHBoxLayout()
        ov_lbl = QLabel("原题画面（按住下方分隔条上下拖动，可自由调节框体高度）")
        ov_lbl.setObjectName("hint")
        ov_head.addWidget(ov_lbl)
        ov_head.addStretch()
        for text, slot in [("放大框", lambda: self._resize_reflow_view(60)),
                           ("缩小框", lambda: self._resize_reflow_view(-60))]:
            b = QPushButton(text)
            b.setFixedWidth(58)
            b.setToolTip("调节原题画面框体高度（也可直接上下拖动分隔条）")
            b.clicked.connect(slot)
            ov_head.addWidget(b)
        tb.addLayout(ov_head)
        self.reflow_preview = QLabel("识别后这里显示当前题的原题图片（已去手写 / 漂白）")
        self.reflow_preview.setAlignment(Qt.AlignCenter)
        self.reflow_preview.setWordWrap(True)
        self.reflow_preview.setStyleSheet("background:#f8fafc; border:1px solid #e2e8f0; color:#6b7280;")
        self.reflow_preview.setMinimumHeight(120)
        self.reflow_preview.resize(340, 130)
        self.reflow_scroll = QScrollArea()
        self.reflow_scroll.setWidget(self.reflow_preview)
        # 不用 widgetResizable：否则大图 preview 的最小尺寸会向外传播，把整页 / 主窗口的最小宽度撑大
        self.reflow_scroll.setWidgetResizable(False)
        self.reflow_scroll.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
        self.reflow_scroll.setMinimumHeight(110)
        tb.addWidget(self.reflow_scroll, 1)
        self.reflow_vsplit.addWidget(top_box)

        # 下：排版文字 + 操作按钮 + 所选配图
        bottom_box = QWidget()
        mv = QVBoxLayout(bottom_box)
        mv.setContentsMargins(0, 2, 0, 0)
        self.reflow_info = QLabel("")
        self.reflow_info.setStyleSheet("color:#1d4ed8;")
        self.reflow_info.setWordWrap(True)
        # 长说明文字不参与最小宽度计算，避免把中间栏 / 主窗口撑宽
        self.reflow_info.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        mv.addWidget(self.reflow_info)
        self.reflow_edit = QPlainTextEdit()
        self.reflow_edit.setPlaceholderText("识别并重新排版后的题面会显示在这里；每段一行，可直接逐行修改。")
        self.reflow_edit.setStyleSheet("QPlainTextEdit{background:#ffffff; border:1px solid #cbd5e1;"
                                       " padding:8px; font-size:12pt; color:#111827;}")
        self.reflow_edit.setMinimumHeight(150)
        self.reflow_edit.textChanged.connect(self._on_reflow_text_changed)
        mv.addWidget(self.reflow_edit, 1)

        rules = QHBoxLayout()
        rules.addWidget(QLabel("排版规则："))
        self.rf_opts: dict[str, QCheckBox] = {}
        for key, label in [("join_lines", "合并断行"), ("normalize_punct", "规范标点"),
                           ("sub_newline", "小问另起一行"), ("fix_blank", "补全填空括号"),
                           ("unify_number", "统一题号")]:
            cb = QCheckBox(label)
            cb.setChecked(bool(self.settings.get(f"reflow_{key}", True)))
            cb.toggled.connect(lambda _=False: self._reflow_options_changed())
            rules.addWidget(cb)
            self.rf_opts[key] = cb
        rules.addStretch()
        mv.addLayout(rules)

        # 操作按钮分三行摆放，避免把窗口最小宽度撑得过大（1366 / 1440 屏也能完整显示）
        ops = QHBoxLayout()
        for text, slot in [("一键重排本题", self._reflow_auto_current),
                           ("重排全部题目", self._reflow_auto_all),
                           ("应用到文字", lambda: self._reflow_apply(silent=False)),
                           ("应用并下一题", lambda: self._reflow_apply(silent=False, advance=True))]:
            b = QPushButton(text)
            b.clicked.connect(slot)
            ops.addWidget(b)
        ops.addStretch()
        mv.addLayout(ops)

        edit_row = QHBoxLayout()
        for text, slot in [("删行", self._reflow_delete_line),
                           ("并入上行", self._reflow_merge_prev),
                           ("新起一段", self._reflow_new_line)]:
            b = QPushButton(text)
            b.clicked.connect(slot)
            edit_row.addWidget(b)
        edit_row.addStretch()
        mv.addLayout(edit_row)

        ins_row = QHBoxLayout()
        ins_row.addWidget(QLabel("插入符号："))
        for label, ins in [("（　　）", "（　　）"), ("×", "×"), ("÷", "÷"), ("√", "√"), ("²", "²")]:
            b = QPushButton(label)
            b.setFixedWidth(64 if len(label) > 1 else 48)
            b.clicked.connect(lambda _=False, s=ins: self._insert_reflow(s))
            ins_row.addWidget(b)
        ins_row.addStretch()
        mv.addLayout(ins_row)

        fig_head = QHBoxLayout()
        self.fig_hint = QLabel("所选配图（点击配图可选择搜图）")
        self.fig_hint.setStyleSheet("font-weight:600;")
        fig_head.addWidget(self.fig_hint)
        fig_head.addStretch()
        self.btn_fig_reverse = QPushButton("以图搜图（全网）")
        self.btn_fig_reverse.clicked.connect(lambda: self._search_fig_action("reverse"))
        self.btn_fig_text = QPushButton("按题干搜学习网站")
        self.btn_fig_text.clicked.connect(lambda: self._search_fig_action("study_all"))
        self.btn_fig_delete = QPushButton("删除配图")
        self.btn_fig_delete.clicked.connect(self._delete_current_figure)
        for b in (self.btn_fig_reverse, self.btn_fig_text, self.btn_fig_delete):
            fig_head.addWidget(b)
        mv.addLayout(fig_head)
        self.fig_list = QListWidget()
        self.fig_list.setObjectName("figList")
        self.fig_list.setViewMode(QListView.ViewMode.IconMode)
        self.fig_list.setFlow(QListView.Flow.LeftToRight)
        self.fig_list.setWrapping(False)
        self.fig_list.setMovement(QListView.Movement.Static)
        self.fig_list.setResizeMode(QListView.ResizeMode.Adjust)
        self.fig_list.setIconSize(QSize(112, 80))
        self.fig_list.setGridSize(QSize(124, 100))
        self.fig_list.setFixedHeight(108)
        self.fig_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.fig_list.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.fig_list.currentItemChanged.connect(self._on_fig_current_changed)
        self.fig_list.itemClicked.connect(self._on_fig_clicked)
        mv.addWidget(self.fig_list)

        # 题干搜题（作业帮 / 小猿搜题）：题干出现后自动尝试，也可手动重搜；结果显示在这里
        qs_head = QHBoxLayout()
        qs_lbl = QLabel("题目搜索：")
        qs_lbl.setStyleSheet("font-weight:600;")
        qs_head.addWidget(qs_lbl)
        self.qs_status = QLabel("题干出现后自动去 作业帮 / 小猿搜题 尝试搜索同题")
        self.qs_status.setObjectName("hint")
        self.qs_status.setWordWrap(True)
        self.qs_status.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        qs_head.addWidget(self.qs_status, 1)
        self.btn_qs_zyb = QPushButton("作业帮搜题")
        self.btn_qs_zyb.setToolTip("用当前题干去作业帮搜索同题（题干 + 答案 + 解析）")
        self.btn_qs_zyb.clicked.connect(lambda: self._search_current_question(["zuoyebang"], manual=True))
        self.btn_qs_yuan = QPushButton("小猿搜题")
        self.btn_qs_yuan.setToolTip("用当前题干去小猿搜题搜索同题（官网无公开网页题库时自动尝试公开同题）")
        self.btn_qs_yuan.clicked.connect(lambda: self._search_current_question(["yuanfudao"], manual=True))
        self.btn_qs_open = QPushButton("浏览器打开")
        self.btn_qs_open.setToolTip("在浏览器打开选中的搜题结果原页面")
        self.btn_qs_open.setEnabled(False)
        self.btn_qs_open.clicked.connect(self._open_qs_result)
        for b in (self.btn_qs_zyb, self.btn_qs_yuan, self.btn_qs_open):
            qs_head.addWidget(b)
        mv.addLayout(qs_head)
        self.qs_list = QListWidget()
        self.qs_list.setMaximumHeight(86)
        self.qs_list.setVisible(False)
        self.qs_list.currentItemChanged.connect(self._on_qs_selected)
        self.qs_list.itemDoubleClicked.connect(lambda *_: self._open_qs_result())
        mv.addWidget(self.qs_list)
        self.qs_detail = QPlainTextEdit()
        self.qs_detail.setReadOnly(True)
        self.qs_detail.setMaximumHeight(116)
        self.qs_detail.setVisible(False)
        self.qs_detail.setStyleSheet("QPlainTextEdit{background:#f8fafc; border:1px solid #e2e8f0; padding:4px;"
                                     " color:#111827;}")
        mv.addWidget(self.qs_detail)
        # 下半部分放进滚动区：把上面的原题画面框体拖大时，下方文字 / 按钮可滚动而不会把框体顶回去
        self.reflow_bottom_scroll = QScrollArea()
        self.reflow_bottom_scroll.setWidgetResizable(True)
        self.reflow_bottom_scroll.setFrameShape(QFrame.NoFrame)
        self.reflow_bottom_scroll.setMinimumHeight(120)
        self.reflow_bottom_scroll.setWidget(bottom_box)
        self.reflow_vsplit.addWidget(self.reflow_bottom_scroll)
        self.reflow_vsplit.setCollapsible(0, False)
        self.reflow_vsplit.setCollapsible(1, False)
        self.reflow_vsplit.setStretchFactor(0, 0)
        self.reflow_vsplit.setStretchFactor(1, 1)
        self.reflow_vsplit.setSizes([250, 540])
        self.reflow_vsplit.splitterMoved.connect(lambda *_: self._rescale_reflow_preview())
        m_lay.addWidget(self.reflow_vsplit, 1)
        sp.addWidget(mid)

        # 右：打印效果实时预览
        pv = QWidget()
        pl = QVBoxLayout(pv)
        pl.setContentsMargins(4, 0, 0, 0)
        head = QHBoxLayout()
        head.addWidget(QLabel("打印预览"))
        self.preview_label = QLabel("第 0/0 页")
        self.preview_label.setStyleSheet("color:#1d4ed8; font-weight:600;")
        head.addWidget(self.preview_label)
        head.addStretch()
        for text, slot in [("上一页", lambda: self._preview_page(-1)), ("下一页", lambda: self._preview_page(1)),
                           ("刷新", self._render_reflow_preview)]:
            b = QPushButton(text)
            b.setFixedWidth(54)
            b.clicked.connect(slot)
            head.addWidget(b)
        pl.addLayout(head)
        self.preview_hint = QLabel("按当前排版稿 / 所选附图 / 打印设置实时生成，所见即所得")
        self.preview_hint.setObjectName("hint")
        self.preview_hint.setWordWrap(True)
        self.preview_hint.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        pl.addWidget(self.preview_hint)
        self.page_preview = QLabel("识别并重排后，这里实时显示要生成的打印页面样子")
        self.page_preview.setAlignment(Qt.AlignTop | Qt.AlignHCenter)
        self.page_preview.setStyleSheet("background:#eef2f7; color:#6b7280; padding:6px;")
        self.page_preview.setMinimumWidth(320)
        self.page_preview_scroll = QScrollArea()
        self.page_preview_scroll.setWidget(self.page_preview)
        self.page_preview_scroll.setWidgetResizable(False)
        self.page_preview_scroll.setMinimumWidth(344)
        pl.addWidget(self.page_preview_scroll, 1)
        sp.addWidget(pv)
        sp.setStretchFactor(0, 0)
        sp.setStretchFactor(1, 1)
        sp.setStretchFactor(2, 1)
        sp.setSizes([196, 620, 430])
        v.addWidget(sp, 1)

        bot = QHBoxLayout()
        b_prev = QPushButton("← 上一步：智能分题框选")
        b_prev.clicked.connect(lambda: self._show_page(1))
        bot.addWidget(b_prev)
        bot.addStretch()
        self.btn_s3_next = QPushButton("下一步：加入题库 →")
        self.btn_s3_next.setObjectName("primary")
        self.btn_s3_next.clicked.connect(lambda: self._goto_step(4))
        bot.addWidget(self.btn_s3_next)
        v.addLayout(bot)
        return w

    # ---------- 第 4 步：加入题库 ----------
    def _build_step4(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        t = QLabel("第 4 步 · 加入题库：确认题目与绑定附图，查重后入库")
        t.setObjectName("h1")
        v.addWidget(t)
        row = QHBoxLayout()
        self.s4_nb_label = QLabel("目标错题本：—")
        self.s4_nb_label.setStyleSheet("font-weight:600; color:#1d4ed8;")
        row.addWidget(self.s4_nb_label)
        hint = QLabel("（可在左下角切换 / 管理错题本；题目与所选附图会绑定在一起入库）")
        hint.setObjectName("hint")
        row.addWidget(hint)
        row.addStretch()
        v.addLayout(row)

        sp = QSplitter(Qt.Horizontal)
        left = QWidget()
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 0, 0)
        lv.addWidget(QLabel("本次整理的题目（取消勾选的可暂不入库）"))
        self.commit_list = QListWidget()
        self.commit_list.itemChanged.connect(lambda *_: self._update_commit_count())
        lv.addWidget(self.commit_list, 1)
        self.s4_count = QLabel("")
        self.s4_count.setStyleSheet("color:#1d4ed8; font-weight:600;")
        lv.addWidget(self.s4_count)
        sp.addWidget(left)

        right = QWidget()
        rv = QVBoxLayout(right)
        rv.setContentsMargins(6, 0, 0, 0)
        info_box = QGroupBox("题目信息（本次入库统一应用；来源选填，分类 / 标签用于组卷筛选）")
        form = QFormLayout(info_box)
        self.s4_source_edit = QLineEdit()
        self.s4_source_edit.setPlaceholderText("如：2026 秋 期末试卷 / 数学练习册 P12（选填）")
        form.addRow("题目来源（选填）", self.s4_source_edit)
        cat_row = QHBoxLayout()
        cat_row.setContentsMargins(0, 0, 0, 0)
        self.s4_category_combo = QComboBox()
        self.s4_category_combo.setEditable(False)
        self.s4_category_combo.setToolTip("从下拉列表选择分类；需要新增 / 编辑 / 删除分类请点右侧「管理分类…」")
        btn_manage_cat = QPushButton("管理分类…")
        btn_manage_cat.setFixedWidth(92)
        btn_manage_cat.clicked.connect(self._manage_categories)
        cat_row.addWidget(self.s4_category_combo, 1)
        cat_row.addWidget(btn_manage_cat)
        cat_w = QWidget()
        cat_w.setLayout(cat_row)
        form.addRow("题目分类", cat_w)
        tag_w = QWidget()
        tag_lay = QHBoxLayout(tag_w)
        tag_lay.setContentsMargins(0, 0, 0, 0)
        tag_lay.setSpacing(5)
        self.s4_tag_layout = tag_lay
        self.s4_tag_checks: dict[str, QCheckBox] = {}
        for tag in self._all_question_tags():
            cb = QCheckBox(tag)
            self.s4_tag_checks[tag] = cb
            tag_lay.addWidget(cb)
        btn_s4_tag = QPushButton("＋自定义")
        btn_s4_tag.setFixedWidth(78)
        btn_s4_tag.clicked.connect(lambda: self._add_custom_question_tag("step4"))
        tag_lay.addWidget(btn_s4_tag)
        tag_lay.addStretch()
        form.addRow("题型标签", tag_w)
        s4_info_tip = QLabel("题型标签可多选（组卷打印可按分类 / 标签筛选）；纯几何图题入库时会自动加上「几何」标签；"
                             "来源留空时记为「向导整理（识别重排）」。")
        s4_info_tip.setObjectName("hint")
        s4_info_tip.setWordWrap(True)
        form.addRow(s4_info_tip)
        rv.addWidget(info_box)
        rv.addWidget(QLabel("查重结果（与当前错题本已有题目 + 本批题目比对）"))
        self.s4_dup_label = QLabel("")
        self.s4_dup_label.setObjectName("infoOk")
        self.s4_dup_label.setWordWrap(True)
        rv.addWidget(self.s4_dup_label)
        note = QLabel("入库时会再次查重：发现重复题目将弹出「重复录入提示」，可选择「跳过重复（推荐）」「仍然全部导入」或「取消」。\n\n"
                      "自动编号：按入库时间从 1 开始递增（No.1、No.2……），每个错题本独立编号。\n"
                      "入库成功后会自动把本次题目加入「组卷打印」列表，可直接分栏 / 单页排版导出或打印。")
        note.setObjectName("hint")
        note.setWordWrap(True)
        rv.addWidget(note)
        rv.addStretch()
        sp.addWidget(right)
        sp.setSizes([620, 560])
        v.addWidget(sp, 1)

        bot = QHBoxLayout()
        b_prev = QPushButton("← 上一步：识别排版与配图")
        b_prev.clicked.connect(lambda: self._show_page(2))
        bot.addWidget(b_prev)
        bot.addStretch()
        b_skip = QPushButton("暂不入库")
        b_skip.clicked.connect(lambda: self._show_page(2))
        bot.addWidget(b_skip)
        self.btn_commit = QPushButton("加入错题本，完成整理")
        self.btn_commit.setObjectName("primary")
        self.btn_commit.setMinimumHeight(36)
        self.btn_commit.clicked.connect(self._commit_step4)
        bot.addWidget(self.btn_commit)
        v.addLayout(bot)
        return w

    # ---------- 组卷打印 ----------
    def _build_paper_page(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        top = QHBoxLayout()
        t = QLabel("组卷打印 · 从错题本勾选题目加入本次组卷，按分栏 / 单页排到 A4 页面")
        t.setObjectName("h1")
        top.addWidget(t)
        top.addStretch()
        v.addLayout(top)

        sp = QSplitter(Qt.Horizontal)
        # 左：错题本勾选加入
        left = QWidget()
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 0, 0)
        lab = QLabel("错题本题目（勾选后加入本次组卷；可按分类 / 标签筛选）")
        lv.addWidget(lab)
        filt_row = QHBoxLayout()
        filt_row.setContentsMargins(0, 0, 0, 0)
        self.bank_cat_filter = QComboBox()
        self.bank_tag_filter = QComboBox()
        self.bank_cat_filter.setToolTip("按题目分类筛选错题本列表")
        self.bank_tag_filter.setToolTip("按题型标签筛选错题本列表（选择 / 判断 / 计算 / 几何 / 解决问题）")
        self.bank_cat_filter.currentIndexChanged.connect(lambda *_: self._refresh_bank_pick())
        self.bank_tag_filter.currentIndexChanged.connect(lambda *_: self._refresh_bank_pick())
        filt_row.addWidget(self.bank_cat_filter, 1)
        filt_row.addWidget(self.bank_tag_filter, 1)
        lv.addLayout(filt_row)
        # v4.1.3：自动排序（默认按编号升序）+ 「重新排序」入口
        sort_row = QHBoxLayout()
        sort_row.setContentsMargins(0, 0, 0, 0)
        self.bank_sort_combo = QComboBox()
        self.bank_sort_combo.addItems(["编号升序（No.1 → N）", "编号降序（N → No.1）", "最新入库在前",
                                       "按题型分组（自定义顺序）", "按分类分组"])
        self.bank_sort_combo.setToolTip("左侧题库列表的显示顺序：默认按编号升序自动排列")
        self.bank_sort_combo.currentIndexChanged.connect(lambda *_: self._refresh_bank_pick())
        sort_row.addWidget(self.bank_sort_combo, 1)
        self.btn_bank_reorder = QPushButton("重新排序")
        self.btn_bank_reorder.setToolTip("按 1..N 重新连续编号当前错题本（删除 / 导入后出现的空号、跳号自动往前递补）")
        self.btn_bank_reorder.clicked.connect(lambda _=False: self._resequence_bank_pick())
        sort_row.addWidget(self.btn_bank_reorder)
        lv.addLayout(sort_row)
        self.bank_pick_list = QListWidget()
        self.bank_pick_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.bank_pick_list.setTextElideMode(Qt.ElideRight)
        self.bank_pick_list.itemChanged.connect(lambda *_: self._update_bank_count())
        lv.addWidget(self.bank_pick_list, 1)
        self.bank_count = QLabel("")
        self.bank_count.setObjectName("hint")
        lv.addWidget(self.bank_count)
        row = QHBoxLayout()
        for text, slot in [("全选", lambda: self._check_all_bank(True)),
                           ("全不选", lambda: self._check_all_bank(False))]:
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        row.addStretch()
        lv.addLayout(row)
        self.btn_add_paper = QPushButton("加入组卷 →")
        self.btn_add_paper.setObjectName("primary")
        self.btn_add_paper.setMinimumHeight(34)
        self.btn_add_paper.setToolTip("把左侧已勾选的错题加入本次组卷打印列表（勾选后按钮才出现）")
        self.btn_add_paper.clicked.connect(self._add_checked_bank_to_paper)
        self.btn_add_paper.setVisible(False)
        lv.addWidget(self.btn_add_paper)
        left.setMinimumWidth(236)
        sp.addWidget(left)

        # 中：本次组卷列表 + 版式设置 + 导出
        mid_scroll = QScrollArea()
        mid_scroll.setWidgetResizable(True)
        mid_scroll.setMinimumWidth(420)
        mid_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        mid = QWidget()
        mv = QVBoxLayout(mid)
        mv.setContentsMargins(0, 0, 6, 0)
        mv.addWidget(QLabel("本次组卷 / 打印列表（拖拽排序，勾选决定是否打印）"))
        self.print_list = QListWidget()
        self.print_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.print_list.setTextElideMode(Qt.ElideRight)
        self.print_list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.print_list.setDefaultDropAction(Qt.MoveAction)
        self.print_list.setMinimumHeight(140)
        self.print_list.itemChanged.connect(self._update_print_count)
        self.print_list.currentRowChanged.connect(self._on_print_row_selected)
        self.print_list.model().rowsMoved.connect(lambda *_: self._on_print_rows_changed())
        mv.addWidget(self.print_list, 1)
        order = QHBoxLayout()
        for text, slot in [("上移", lambda: self._move_print_item(-1)), ("下移", lambda: self._move_print_item(1)),
                           ("复制", self._duplicate_print_item), ("移除", self._remove_print_item),
                           ("清空", self._clear_paper), ("全选", self._check_all_print)]:
            b = QPushButton(text)
            b.clicked.connect(slot)
            order.addWidget(b)
        mv.addLayout(order)

        # v4.1.2：单个题目下方空行数（选中一道题后单独设置；未设置的题跟随下方「全局默认留白行数」）
        item_blank_row = QHBoxLayout()
        item_blank_row.setContentsMargins(0, 0, 0, 0)
        lbl_item_blank = QLabel("选中题空行数：")
        lbl_item_blank.setStyleSheet("font-weight:600; color:#334155;")
        item_blank_row.addWidget(lbl_item_blank)
        self.spin_item_blank = QSpinBox()
        self.spin_item_blank.setRange(0, 10)
        self.spin_item_blank.setToolTip("只作用于「本次组卷 / 打印列表」中当前选中的这一道题；未单独设置的题跟随全局默认留白行数")
        self.spin_item_blank.setValue(int(self.settings.get("print_blank_lines", 2)))
        item_blank_row.addWidget(self.spin_item_blank)
        self.btn_item_blank_apply = QPushButton("设置到选中题")
        self.btn_item_blank_apply.setToolTip("把左侧空行数保存为当前选中题目的单题留白（会同步到预览 / 打印 / 导出）")
        self.btn_item_blank_apply.clicked.connect(self._apply_item_blank)
        item_blank_row.addWidget(self.btn_item_blank_apply)
        self.btn_item_blank_clear = QPushButton("恢复跟随全局")
        self.btn_item_blank_clear.setToolTip("取消当前选中题目的单题空行数，改为跟随全局默认留白行数")
        self.btn_item_blank_clear.clicked.connect(self._clear_item_blank)
        item_blank_row.addWidget(self.btn_item_blank_clear)
        item_blank_row.addStretch()
        mv.addLayout(item_blank_row)
        self.item_blank_hint = QLabel("提示：在列表中点选一道题，再用「选中题空行数」单独设置该题下方的空行数（不设置的题用全局默认）。")
        self.item_blank_hint.setObjectName("hint")
        self.item_blank_hint.setWordWrap(True)
        mv.addWidget(self.item_blank_hint)

        box1 = QGroupBox("纸张与版式")
        f1 = QFormLayout(box1)
        self.combo_paper = QComboBox()
        self.combo_paper.addItems(["A4（210×297mm）", "B5（176×250mm）", "A3 横版（420×297mm，A3 试卷版式）"])
        _ps = str(self.settings.get("print_page_size", "A4")).upper()
        self.combo_paper.setCurrentIndex({"B5": 1, "A3L": 2}.get(_ps, 0))
        f1.addRow("纸张", self.combo_paper)
        self._a3_row_label = QLabel("A3 横版分栏")
        self.combo_a3_cols = QComboBox()
        self.combo_a3_cols.addItems(["两列（对开两张 A4 宽）", "三列（更省纸）"])
        self.combo_a3_cols.setCurrentIndex(1 if int(self.settings.get("print_a3_cols", 2)) == 3 else 0)
        self.combo_a3_cols.setToolTip("仅纸张为 A3 横版时生效：两列 / 三列排题；版式选「单页」时仍为一列")
        f1.addRow(self._a3_row_label, self.combo_a3_cols)
        _a3_on = self.combo_paper.currentIndex() == 2
        self._a3_row_label.setVisible(_a3_on)
        self.combo_a3_cols.setVisible(_a3_on)
        self.rb_two = QRadioButton("分栏（一页两列，省纸，适合选择/填空）")
        self.rb_one = QRadioButton("单页（一页一列，大字留白，适合解答题）")
        (self.rb_one if int(self.settings.get("print_columns", 2)) == 1 else self.rb_two).setChecked(True)
        cols_box = QVBoxLayout()
        cols_box.addWidget(self.rb_two)
        cols_box.addWidget(self.rb_one)
        f1.addRow("版式", cols_box)
        self.chk_img = QCheckBox("包含题目绑定的附图（只打印所选配图，不打印整题截图）")
        self.chk_img.setChecked(True)
        f1.addRow("附图", self.chk_img)
        self.combo_fig_pos = QComboBox()
        self.combo_fig_pos.addItems(["题上图下（先题干，后附图）", "图上题下（先附图，后题干）"])
        self.combo_fig_pos.setCurrentIndex(1 if str(self.settings.get("print_figure_position", "below")) == "above" else 0)
        self.combo_fig_pos.setToolTip("附图在每道题中的位置：题上图下 = 题干在上、附图在下；图上题下 = 附图在题干上方")
        f1.addRow("附图位置", self.combo_fig_pos)
        self.chk_text = QCheckBox("包含识别重排后的题目文字 / LaTeX 公式")
        self.chk_text.setChecked(True)
        f1.addRow("文字", self.chk_text)
        self.chk_cards = QCheckBox("题卡头（第N题 · 日期学科来源 · 错因勾选）")
        self.chk_cards.setChecked(True)
        f1.addRow("题卡", self.chk_cards)
        self.chk_blank = QCheckBox("每题下方保留作答留白")
        self.chk_blank.setChecked(True)
        f1.addRow("留白", self.chk_blank)
        self.spin_blank = QSpinBox()
        self.spin_blank.setRange(0, 10)
        self.spin_blank.setValue(int(self.settings.get("print_blank_lines", 2)))
        self.spin_blank.setToolTip("全局默认：每道题下方保留的空行数（单题可在上方「选中题空行数」单独覆盖）")
        f1.addRow("留白行数（全局）", self.spin_blank)
        self.combo_blank_style = QComboBox()
        self.combo_blank_style.addItems(["有线（画横线）", "无线（纯空白）"])
        self.combo_blank_style.setCurrentIndex(0 if bool(self.settings.get("print_blank_ruled", True)) else 1)
        self.combo_blank_style.setToolTip("有线：留白处画横线，方便规范书写；无线：留白处不画线，适合画图 / 自由作答")
        f1.addRow("留白样式", self.combo_blank_style)
        self.title_edit = QLineEdit("错题重做练习")
        f1.addRow("试卷标题", self.title_edit)
        mv.addWidget(box1)

        box2 = QGroupBox("错因标签（应用到导出的每一题）")
        f2 = QHBoxLayout(box2)
        self.reason_checks = {}
        for r in ("概念", "计算", "方法"):
            cb = QCheckBox(r)
            self.reason_checks[r] = cb
            f2.addWidget(cb)
        f2.addStretch()
        mv.addWidget(box2)

        self.print_count = QLabel("已选 0 题")
        self.print_count.setStyleSheet("color:#1d4ed8; font-weight:600;")
        mv.addWidget(self.print_count)
        pbtns = QHBoxLayout()
        b_pdf = QPushButton("导出 PDF")
        b_pdf.setObjectName("primary")
        b_pdf.clicked.connect(lambda: self._export_pdf(do_print=False))
        b_png = QPushButton("导出图片（分页 PNG）")
        b_png.clicked.connect(self._export_png_only)
        b_print = QPushButton("直接打印")
        b_print.clicked.connect(lambda: self._export_pdf(do_print=True))
        for b in (b_pdf, b_png, b_print):
            pbtns.addWidget(b)
        mv.addLayout(pbtns)
        self.paper_tip = QLabel("打印 PDF 时请在打印对话框选择「实际大小 / 100%」，不要选「适合页面」，否则题卡与留白会被缩放。")
        self.paper_tip.setObjectName("infoWarn")
        self.paper_tip.setWordWrap(True)
        mv.addWidget(self.paper_tip)
        mid_scroll.setWidget(mid)
        sp.addWidget(mid_scroll)

        # 右：组卷实时预览
        pv = QWidget()
        pl = QVBoxLayout(pv)
        pl.setContentsMargins(4, 0, 0, 0)
        head = QHBoxLayout()
        head.addWidget(QLabel("组好题的样子 · 实时预览"))
        self.paper_label = QLabel("第 0/0 页")
        self.paper_label.setStyleSheet("color:#1d4ed8; font-weight:600;")
        head.addWidget(self.paper_label)
        head.addStretch()
        for text, slot in [("上一页", lambda: self._paper_preview_page(-1)), ("下一页", lambda: self._paper_preview_page(1)),
                           ("刷新", self._render_paper_preview)]:
            b = QPushButton(text)
            b.setMaximumWidth(64)
            b.clicked.connect(slot)
            head.addWidget(b)
        pl.addLayout(head)
        self.paper_hint = QLabel("勾选错题加入列表并选择分栏 / 单页后，这里实时显示组好题的页面")
        self.paper_hint.setObjectName("hint")
        self.paper_hint.setWordWrap(True)
        pl.addWidget(self.paper_hint)
        self.paper_preview = QLabel("还没有组卷题目：在左侧勾选错题 → 点「加入组卷」")
        self.paper_preview.setAlignment(Qt.AlignTop | Qt.AlignHCenter)
        self.paper_preview.setStyleSheet("background:#eef2f7; color:#6b7280; padding:6px;")
        self.paper_preview.setMinimumWidth(330)
        self.paper_preview_scroll = QScrollArea()
        self.paper_preview_scroll.setWidget(self.paper_preview)
        self.paper_preview_scroll.setWidgetResizable(False)
        self.paper_preview_scroll.setMinimumWidth(352)
        self.paper_preview_scroll.viewport().installEventFilter(self)
        pl.addWidget(self.paper_preview_scroll, 1)
        sp.addWidget(pv)
        sp.setSizes([260, 450, 480])
        # 拖动分隔条 / 放大窗口时，右侧组卷预览跟随可用宽度实时放大
        sp.splitterMoved.connect(lambda *_: QTimer.singleShot(0, self._show_paper_page))
        v.addWidget(sp, 1)

        # 版式设置变动 → 实时预览
        for wdg, sig in [(self.combo_paper, "currentIndexChanged"), (self.rb_one, "toggled"),
                         (self.rb_two, "toggled"), (self.chk_img, "toggled"), (self.chk_text, "toggled"),
                         (self.chk_cards, "toggled"), (self.chk_blank, "toggled"),
                         (self.spin_blank, "valueChanged"), (self.combo_blank_style, "currentIndexChanged"),
                         (self.combo_fig_pos, "currentIndexChanged"), (self.combo_a3_cols, "currentIndexChanged"),
                         (self.reason_checks["概念"], "toggled"), (self.reason_checks["计算"], "toggled"),
                         (self.reason_checks["方法"], "toggled")]:
            getattr(wdg, sig).connect(lambda *_: self._schedule_paper_preview())
        self.title_edit.textChanged.connect(lambda *_: self._schedule_paper_preview())
        self.combo_paper.currentIndexChanged.connect(lambda *_: self._sync_paper_controls())
        self.spin_item_blank.valueChanged.connect(self._on_item_blank_spin_changed)
        self.spin_blank.valueChanged.connect(self._on_global_blank_changed)
        return w

    # ---------- 错题本管理 ----------
    def _build_notebook_page(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        t = QLabel("错题本管理")
        t.setObjectName("h1")
        v.addWidget(t)
        bar = QHBoxLayout()
        self.nb_page_label = QLabel("当前错题本：—")
        self.nb_page_label.setStyleSheet("font-weight:600; color:#1d4ed8;")
        bar.addWidget(self.nb_page_label)
        bar.addStretch()
        for text, slot in [("新建", self._new_notebook), ("重命名", self._rename_notebook),
                           ("删除", self._delete_notebook), ("编辑题目", self._edit_question),
                           ("增加附图", lambda _=False: self._add_question_figures()),
                           ("删除题目", self._delete_question),
                           ("移动题目", self._move_question_dialog),
                           ("重新排序", self._resequence_current_notebook),
                           ("分类管理", self._manage_categories), ("搜题换配图", self._replace_question_image),
                           ("加入组卷", self._add_current_q_to_paper), ("导出备份", self._export_backup),
                           ("导入备份", self._import_backup)]:
            b = QPushButton(text)
            b.clicked.connect(slot)
            bar.addWidget(b)
        self.btn_cloud_backup = QPushButton("云备份")
        self.btn_cloud_backup.setToolTip("坚果云备份：上传整库备份 / 从云端恢复（v4.3.0）")
        self.btn_cloud_backup.clicked.connect(self._cloud_backup_dialog)
        bar.addWidget(self.btn_cloud_backup)
        v.addLayout(bar)

        # v4.2.0：按分类 / 题型筛选 + 排序（按题型分组时同题型在一起，题型顺序可自定义）
        qbar = QHBoxLayout()
        qbar.setContentsMargins(0, 0, 0, 0)
        ql = QLabel("筛选 / 排序")
        ql.setStyleSheet("color:#334155; font-weight:600;")
        qbar.addWidget(ql)
        self.q_cat_filter = QComboBox()
        self.q_cat_filter.addItems(["全部分类"])
        self.q_cat_filter.setToolTip("按分类筛选错题本列表：例如选择「面积」只显示面积题")
        self.q_cat_filter.currentIndexChanged.connect(lambda *_: self._refresh_questions())
        qbar.addWidget(self.q_cat_filter)
        self.q_tag_filter = QComboBox()
        self.q_tag_filter.addItems(["全部题型"])
        self.q_tag_filter.setToolTip("按题型筛选错题本列表（填空 / 判断 / 选择 / 计算 / 操作 / 解决问题…）")
        self.q_tag_filter.currentIndexChanged.connect(lambda *_: self._refresh_questions())
        qbar.addWidget(self.q_tag_filter)
        self.q_sort_combo = QComboBox()
        self.q_sort_combo.addItems(["编号升序（默认）", "编号降序（N → No.1）", "最新入库在前",
                                    "按题型分组（自定义顺序）", "按分类分组"])
        self.q_sort_combo.setToolTip("题目排序：按题型分组时同一题型的题排在一起，题型顺序可在「题型排序…」中自定义")
        self.q_sort_combo.currentIndexChanged.connect(lambda *_: self._refresh_questions())
        qbar.addWidget(self.q_sort_combo)
        self.btn_tag_order = QPushButton("题型排序…")
        self.btn_tag_order.setToolTip("自定义题型排序顺序（默认：填空 → 判断 → 选择 → 计算 → 操作 → 解决问题 → 几何）")
        self.btn_tag_order.clicked.connect(lambda _=False: self._tag_order_dialog())
        qbar.addWidget(self.btn_tag_order)
        self.q_count_label = QLabel("")
        self.q_count_label.setObjectName("hint")
        qbar.addWidget(self.q_count_label)
        qbar.addStretch()
        v.addLayout(qbar)

        sp = QSplitter(Qt.Horizontal)
        self.q_list = QListWidget()
        self.q_list.currentItemChanged.connect(self._show_question_detail)
        self.q_list.itemDoubleClicked.connect(lambda *_: self._edit_question())
        # v4.4.0：右键菜单（编辑 / 移动到其他错题本 / 增加附图 / 加入组卷 / 删除）
        self.q_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.q_list.customContextMenuRequested.connect(self._q_list_menu)
        sp.addWidget(self.q_list)
        self.detail = QScrollArea()
        self.detail.setWidgetResizable(True)
        self.detail_widget = QWidget()
        self.detail_layout = QVBoxLayout(self.detail_widget)
        self.detail.setWidget(self.detail_widget)
        sp.addWidget(self.detail)
        sp.setSizes([420, 680])
        v.addWidget(sp, 1)
        return w

    # ---------- 右侧搜图停靠栏（输入 + 结果列表 + 大图预览） ----------
    def _build_search_dock(self):
        from PySide6.QtWidgets import QDockWidget
        dock = QDockWidget("配图搜索 · 右侧预览", self)
        dock.setObjectName("searchDock")
        dock.setAllowedAreas(Qt.RightDockWidgetArea | Qt.LeftDockWidgetArea)
        dock.setFeatures(QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetClosable)
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(6, 4, 6, 6)
        self.search_mode = QComboBox()
        for text, _ in SEARCH_MODES:
            self.search_mode.addItem(text)
        v.addWidget(self.search_mode)
        row = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("检索词（默认取排好版的题干）")
        self.search_edit.returnPressed.connect(self._run_search)
        row.addWidget(self.search_edit, 1)
        self.search_btn = QPushButton("搜索")
        self.search_btn.setObjectName("primary")
        self.search_btn.clicked.connect(self._run_search)
        row.addWidget(self.search_btn)
        v.addLayout(row)
        self.search_sites_btn = QPushButton("在浏览器打开学习网站搜索页")
        sites_menu = QMenu(self)
        for nm, _dom in [("学科网", "zxxk.com"), ("第一试卷网", "shijuan1.com"),
                         ("小猿搜题", "yuanfudao.com"), ("作业帮", "zuoyebang.com")]:
            act = sites_menu.addAction(f"浏览器打开：{nm}")
            act.triggered.connect(lambda _=False, n=nm: self._open_site_search(n))
        self.search_sites_btn.setMenu(sites_menu)
        v.addWidget(self.search_sites_btn)
        self.search_info = QLabel("点击配图或「按题干搜学习网站 / 以图搜图」后，检索结果与预览会显示在这里。")
        self.search_info.setObjectName("hint")
        self.search_info.setWordWrap(True)
        v.addWidget(self.search_info)

        self.search_list = QListWidget()
        self.search_list.setIconSize(QSize(96, 64))
        self.search_list.setMaximumHeight(190)
        self.search_list.currentItemChanged.connect(self._on_search_selected)
        self.search_list.itemDoubleClicked.connect(lambda *_: self._use_search_result())
        v.addWidget(self.search_list)

        self.search_meta = QLabel("选中上方结果，这里显示大图预览")
        self.search_meta.setWordWrap(True)
        self.search_meta.setStyleSheet("color:#374151;")
        v.addWidget(self.search_meta)
        self.search_preview = QLabel("")
        self.search_preview.setAlignment(Qt.AlignCenter)
        self.search_preview.setStyleSheet("background:#f8fafc; border:1px solid #e2e8f0; color:#6b7280;")
        self.search_preview.setMinimumHeight(220)
        self.search_preview_scroll = QScrollArea()
        self.search_preview_scroll.setWidget(self.search_preview)
        self.search_preview_scroll.setWidgetResizable(False)
        self.search_preview_scroll.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
        v.addWidget(self.search_preview_scroll, 1)

        btn_row = QHBoxLayout()
        self.btn_use_search = QPushButton("选用为配图")
        self.btn_use_search.setObjectName("primary")
        self.btn_use_search.clicked.connect(self._use_search_result)
        self.btn_open_search = QPushButton("浏览器打开原页面")
        self.btn_open_search.clicked.connect(self._open_search_page)
        for b in (self.btn_use_search, self.btn_open_search):
            b.setEnabled(False)
            btn_row.addWidget(b)
        v.addLayout(btn_row)
        dock.setWidget(w)
        dock.setMinimumWidth(380)
        self.addDockWidget(Qt.RightDockWidgetArea, dock)
        dock.hide()
        # 先脱离停靠区成为隐藏的浮动面板：宽度够时再停靠回右侧，避免小屏一打开搜图就把主窗口撑出屏幕
        dock.setFloating(True)
        self.search_dock = dock

    # =====================================================================
    # 导航
    # =====================================================================
    def _on_nav_changed(self, row: int):
        if self._nav_guard or row < 0:
            return
        if row <= 3:
            self._goto_step(row + 1)
        else:
            self._show_page(row)

    def _mount_canvas(self, layout: QVBoxLayout):
        holder = layout.parentWidget()
        if self.canvas.parentWidget() is not holder:
            layout.addWidget(self.canvas)

    def _show_page(self, page: int):
        page = max(0, min(5, int(page)))
        # 用户从导航切走时自动退出附图制作模式，并恢复进入前的工作区
        if page != 0 and getattr(self, "bank_figure_mode", False):
            self._exit_bank_figure_mode(restore=True)
        self._nav_guard = True
        self.page_stack.setCurrentIndex(page)
        self.nav_list.setCurrentRow(page)
        self._nav_guard = False
        if page == 0:
            self._mount_canvas(self.s1_canvas_layout)
            self.canvas.set_image(self._current_image())
            self._rebuild_ops_list()
            self._update_step1_ui()
        elif page == 1:
            self._sync_active_page()
            self._mount_canvas(self.s2_canvas_layout)
            self.canvas.set_image(self._current_image())
            self._refresh_region_list()
        elif page == 2:
            self._refresh_reflow_list(prefer=self.reflow_current)
            self._schedule_reflow_preview()
            self._schedule_question_search(900)
        elif page == 3:
            self._refresh_commit_list()
            self._run_step4_dups()
        elif page == 4:
            self._refresh_bank_pick()
            self._update_print_count()
            self._schedule_paper_preview()
        elif page == 5:
            self._refresh_questions()

    def _goto_step(self, step: int) -> bool:
        """向导第 step 步（1..4）。必要时自动分题 / 查重（第 1 步调整完成后不自动预处理）。"""
        if step == 1:
            if self.page_image is None:
                QMessageBox.information(self, "提示", "请先导入照片（拖入图片、点「导入照片」或「摄像头拍照」）")
                self._show_page(0)
                return False
            self._show_page(0)
            return True
        if self._current_image() is None:
            QMessageBox.information(self, "提示", "请先导入照片并在第 1 步点「完成调整，进入预处理 →」")
            self._show_page(0)
            return False
        if step == 2:
            if self.step1_phase == "adjust":
                QMessageBox.information(self, "提示",
                                        "请先在第 1 步点「完成调整，进入预处理 →」，进入预处理页后再进入分题")
                self._show_page(0)
                return False
            if self._split_for != self._pipeline_token or not [r for r in self.regions if r.kind == "question"]:
                if not self._auto_split(silent=False):
                    self._show_page(0)
                    return False
            self._show_page(1)
            return True
        if step == 3:
            qs = self._chosen_questions()
            if not qs:
                QMessageBox.information(self, "提示",
                                        "请先在第 ② 步「智能分题框选」中勾选至少一道需要整理的题目（右侧列表勾选）")
                self._show_page(1)
                return False
            self._show_page(2)
            return True
        if step == 4:
            if not self._chosen_questions():
                QMessageBox.information(self, "提示", "请先在第 ② 步勾选要整理的题目")
                self._show_page(1)
                return False
            self._apply_all_reflow(silent=True)
            self._show_page(3)
            return True
        return False

    # =====================================================================
    # 撤销 / 重做（默认最近 15 步）
    # =====================================================================
    def _snapshot(self) -> dict:
        cur = self.reflow_current
        qs = self._chosen_questions()
        cur_q = 0
        for i, r in enumerate(qs):
            if r is cur:
                cur_q = i
                break
        cache_idx = {}
        for i, r in enumerate(self.regions):
            if id(r) in self.reflow_cache:
                cache_idx[i] = self.reflow_cache[id(r)]
        # 预处理结果对象会被后续“追加操作”原地换图（processed.image = 新图），
        # 快照必须保存当时的外壳副本，否则撤销时看到的是被改后的图。
        processed_snap = copy.copy(self.processed) if self.processed is not None else None
        return {
            "page_image": self.page_image,
            "processed": processed_snap,
            "phase": self.step1_phase,
            "original": self.original_image,
            "regions": copy.deepcopy(self.regions),
            "keep": [i for i, r in enumerate(self.regions) if r.kind == "question" and id(r) in self.keep_ids],
            "checked": sorted(i for i in self.checked_regions if 0 <= i < len(self.regions)),
            "cur_q": cur_q,
            "cache": cache_idx,
            "token": self._pipeline_token,
            "split_for": self._split_for,
            "page": self.page_stack.currentIndex(),
            "erase": self.opt_erase,
            "bleach_protect": list(self.bleach_protect_rects),
            "page_docs": [dict(d) for d in self.page_docs],
            "active_page": self.active_page,
        }

    def _push_undo(self, label: str):
        if self._restoring:
            return
        self.history.push(label, self._snapshot())
        self._update_undo_ui()

    def _update_undo_ui(self):
        if not hasattr(self, "act_undo"):
            return
        can_u, can_r = self.history.can_undo, self.history.can_redo
        self.act_undo.setEnabled(can_u)
        self.act_redo.setEnabled(can_r)
        ul, rl = self.history.undo_label(), self.history.redo_label()
        # 工具条按钮保持短文字（长标签会撑大主窗口最小宽度），下一步可撤销什么放在悬停提示里
        self.act_undo.setText("撤销")
        self.act_redo.setText("重做")
        self.act_undo.setToolTip(f"撤销上一步：{ul}（Ctrl+Z）· 已记忆 {len(self.history)}/{self.history.limit} 步" if can_u
                                 else f"暂无可撤销操作（最多记忆最近 {self.history.limit} 步）")
        self.act_redo.setToolTip(f"重做：{rl}（Ctrl+Y）" if can_r else "没有可重做的操作")

    def _undo(self) -> bool:
        if not self.history.can_undo:
            self.statusBar().showMessage(f"没有可撤销的操作（最多记忆最近 {self.history.limit} 步）")
            return False
        label, state = self.history.undo(self._snapshot())
        self._apply_snapshot(state)
        self._update_undo_ui()
        self.statusBar().showMessage(f"已撤销：{label} · 还可撤销 {len(self.history)} 步（重做：Ctrl+Y）")
        return True

    def _redo(self) -> bool:
        if not self.history.can_redo:
            self.statusBar().showMessage("没有可重做的操作")
            return False
        label, state = self.history.redo(self._snapshot())
        self._apply_snapshot(state)
        self._update_undo_ui()
        self.statusBar().showMessage(f"已重做：{label}")
        return True

    def _apply_snapshot(self, state: dict):
        self._restoring = True
        try:
            self.original_image = state.get("original")
            self.page_image = state.get("page_image")
            self.processed = state.get("processed")
            self.step1_phase = state.get("phase", "adjust")
            self.regions = copy.deepcopy(state.get("regions") or [])
            self.keep_ids = {id(self.regions[i]) for i in (state.get("keep") or []) if 0 <= i < len(self.regions)}
            self.checked_regions = set(state.get("checked") or [])
            self.reflow_cache = {id(self.regions[i]): t for i, t in (state.get("cache") or {}).items()
                                 if 0 <= i < len(self.regions)}
            self._pipeline_token = state.get("token", self._pipeline_token)
            self._split_for = state.get("split_for", self._split_for)
            self.opt_erase = bool(state.get("erase", False))
            self.bleach_protect_rects = [tuple(int(v) for v in r) for r in (state.get("bleach_protect") or [])]
            self.bleach_protect_mode = False
            self.stitch_source = None
            self.link_figure_source = None
            self.formula_box_mode = False
            self.figure_box_mode = False
            if state.get("page_docs"):
                self.page_docs = [dict(d) for d in state["page_docs"]]
            self.active_page = int(state.get("active_page", self.active_page))
            self._composite_cache = None
            self.step1_cropping = (self.step1_phase == "adjust")
            self.reflow_current = None
            self._fig_current = None
            if hasattr(self, "btn_manual"):
                self.btn_manual.setChecked(False)
                self.btn_erase.setChecked(False)
            self.canvas.erase_mode = False
            self.canvas.manual_mode = False
            self.canvas.crop_mode = False
            self.canvas.quad_mode = False
            self.canvas.quad_points = []
            self.canvas.protect_mode = False
            self.canvas.protect_rects = list(self.bleach_protect_rects)
            self.step1_quad_mode = False
            self.pure_figure_mode = False
            if hasattr(self, "btn_manual"):
                self.btn_manual.setChecked(False)
                self.btn_erase.setChecked(False)
            if hasattr(self, "btn_pure_fig"):
                self.btn_pure_fig.setChecked(False)
            if hasattr(self, "btn_fig_box"):
                self.btn_fig_box.setChecked(False)
            if hasattr(self, "s1_page_strip"):
                self._refresh_page_strip()
            if hasattr(self, "print_list"):
                self._refresh_print_list()
            if hasattr(self, "commit_list"):
                self._refresh_commit_list()
            # 直接切到快照所在页面（不触发自动分题）
            self._nav_guard = True
            self.page_stack.setCurrentIndex(state.get("page", self.page_stack.currentIndex()))
            self.nav_list.setCurrentRow(self.page_stack.currentIndex())
            self._nav_guard = False
            page = self.page_stack.currentIndex()
            if page == 0:
                self._mount_canvas(self.s1_canvas_layout)
            elif page == 1:
                self._mount_canvas(self.s2_canvas_layout)
            self.canvas.set_image(self._current_image())
            self._refresh_region_list()
            self._rebuild_ops_list()
            self._update_step1_ui()
            qs = self._chosen_questions()
            prefer = qs[min(state.get("cur_q", 0), len(qs) - 1)] if qs else None
            self._refresh_reflow_list(prefer=prefer)
            self._show_page(page) if page not in (0, 1) else None
        finally:
            self._restoring = False

    # =====================================================================
    # 导入 / 拖拽 / 批量队列
    # =====================================================================
    def dragEnterEvent(self, e):
        md = e.mimeData()
        if md.hasUrls() and any(Path(u.toLocalFile()).is_dir() or Path(u.toLocalFile()).suffix.lower() in IMAGE_EXTS
                                for u in md.urls() if u.isLocalFile()):
            e.acceptProposedAction()

    def dropEvent(self, e):
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if paths:
            self._handle_dropped_paths(paths)
            e.acceptProposedAction()

    def _expand_paths(self, raw_paths: list) -> list[Path]:
        out: list[Path] = []
        for raw in raw_paths:
            p = Path(str(raw))
            if p.is_dir():
                out += sorted([c for c in p.iterdir() if c.is_file() and c.suffix.lower() in IMAGE_EXTS],
                              key=lambda c: c.name)
            elif p.is_file() and p.suffix.lower() in IMAGE_EXTS:
                out.append(p)
        seen, uniq = set(), []
        for p in out:
            try:
                key = str(p.resolve()).lower()
            except Exception:
                key = str(p).lower()
            if key not in seen:
                seen.add(key)
                uniq.append(p)
        return uniq

    def _handle_dropped_paths(self, raw_paths):
        paths = self._expand_paths(raw_paths)
        if not paths:
            QMessageBox.information(self, "提示", "没有发现可导入的图片（支持 jpg / png / bmp / webp / tif，或包含图片的文件夹）")
            return
        self.batch_queue = paths[1:]
        self._update_queue_label()
        self._load_path(paths[0], f"拖拽导入 1/{len(paths)}")

    def _update_queue_label(self):
        n = len(self.batch_queue)
        self.queue_label.setText(f"队列剩余 {n} 张" if n else "")
        if hasattr(self, "act_next"):
            self.act_next.setEnabled(n > 0)

    def _load_path(self, path: Path, source: str = ""):
        try:
            img = load_image(str(path))
        except Exception as exc:
            QMessageBox.warning(self, "导入失败", f"{path.name} 无法读取：{exc}")
            if self.batch_queue:
                self._next_in_queue()
            return
        self._open_image(img, source or path.name)

    def _next_in_queue(self):
        if not self.batch_queue:
            QMessageBox.information(self, "提示", "批量队列已处理完，可继续拖入图片")
            return
        nxt = self.batch_queue.pop(0)
        remain = len(self.batch_queue)
        self._update_queue_label()
        self._load_path(nxt, f"队列 {nxt.name}" + (f"（还剩 {remain} 张）" if remain else ""))

    def _import_image(self):
        files, _ = QFileDialog.getOpenFileNames(self, "导入试卷照片（可多选）", "",
                                                "图片 (*.jpg *.jpeg *.png *.bmp *.webp *.tif *.tiff)")
        if files:
            if len(files) > 1:
                self.batch_queue = [Path(f) for f in files[1:]]
                self._update_queue_label()
            self._load_path(Path(files[0]), f"导入 1/{len(files)}" if len(files) > 1 else "")

    def _camera_capture(self):
        dlg = CameraDialog(int(self.settings.get("camera_index", 0)), self)
        if dlg.exec() == QDialog.Accepted and dlg.frame is not None:
            self._open_image(dlg.frame.copy(), "摄像头拍照")

    def _open_image(self, img: np.ndarray, source: str):
        """导入新照片：进入第 1 步「旋转 / 裁剪调整」阶段，以修改后的照片作为后续处理对象。"""
        self.history.clear()
        self.original_image = img
        self.page_image = img
        self.processed = None
        self.step1_phase = "adjust"
        self.step1_cropping = True
        self.regions = []
        self.keep_ids = set()
        self.checked_regions = set()
        self.reflow_cache = {}
        self.reflow_current = None
        self._fig_current = None
        self.stitch_source = None
        self.link_figure_source = None
        self.formula_box_mode = False
        self.figure_box_mode = False
        self.page_docs = [{"name": source or "导入图片", "path": "", "image": img.copy()}]
        self.active_page = 0
        self.page_offsets = []
        self._composite_cache = None
        self.opt_erase = False
        self.bleach_protect_rects = []
        self.bleach_protect_mode = False
        self.step1_quad_mode = False
        self.pure_figure_mode = False
        self._pipeline_token += 1
        self._split_for = -1
        if hasattr(self, "btn_manual"):
            self.btn_manual.setChecked(False)
            self.btn_erase.setChecked(False)
        if hasattr(self, "btn_pure_fig"):
            self.btn_pure_fig.setChecked(False)
        if hasattr(self, "btn_fig_box"):
            self.btn_fig_box.setChecked(False)
        self.canvas.erase_mode = False
        self.canvas.manual_mode = True
        self.canvas.crop_mode = True
        self.canvas.quad_mode = False
        self.canvas.quad_points = []
        self.canvas.protect_mode = False
        self.canvas.protect_rects = []
        self.canvas.set_image(img)
        self._refresh_region_list()
        self._refresh_print_list()
        self._refresh_reflow_list()
        self._refresh_commit_list()
        self._show_page(0)
        h, w = img.shape[:2]
        self.statusBar().showMessage(
            f"已载入：{source} · {w}×{h} · 清晰度 {clarity_score(img):.0f} · "
            "请先旋转 / 裁剪（在图上拖拽框选）/ 漂白 / 角度矫正 / 透视矫正；完成后点「完成调整，进入预处理」")
        self._update_undo_ui()
        self._refresh_page_strip()

    # =====================================================================
    # 同屏多页：追加导入、切换、长图合成与坐标映射
    # =====================================================================
    def _sync_active_page(self):
        """把当前活动页的调整/预处理结果写回同屏页列表。"""
        if not self.page_docs or not (0 <= self.active_page < len(self.page_docs)):
            return
        img = self.processed.image if self.processed is not None else self.page_image
        if img is not None:
            self.page_docs[self.active_page]["image"] = img

    def _page_icon(self, img: np.ndarray | None) -> QIcon:
        if img is None or getattr(img, "size", 0) == 0:
            return QIcon()
        try:
            from .ui_widgets import qpixmap
            return QIcon(qpixmap(img).scaled(QSize(30, 30), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        except Exception:
            return QIcon()

    def _refresh_page_strip(self):
        if not hasattr(self, "s1_page_strip"):
            return
        self._page_guard = True
        try:
            self.s1_page_strip.blockSignals(True)
            self.s1_page_strip.clear()
            for i, d in enumerate(self.page_docs):
                it = QListWidgetItem(self._page_icon(d.get("image")), f"第 {i + 1} 页 · {d.get('name') or '图片'}")
                it.setData(Qt.UserRole, i)
                self.s1_page_strip.addItem(it)
            if self.page_docs:
                self.s1_page_strip.setCurrentRow(min(self.active_page, len(self.page_docs) - 1))
        finally:
            self.s1_page_strip.blockSignals(False)
            self._page_guard = False

    def _add_page_same_screen(self, files: list[str] | None = None):
        """第 1 步：同屏再导入一张/多张图片，保留已导入页与已框选结果。"""
        self._sync_active_page()
        if files is None or isinstance(files, bool):
            files, _ = QFileDialog.getOpenFileNames(
                self, "同屏追加导入试卷图片（可多选）", "",
                "图片 (*.jpg *.jpeg *.png *.bmp *.webp *.tif *.tiff)")
        if not files:
            return
        added = 0
        last_img = None
        last_name = ""
        for f in files:
            try:
                img = load_image(str(f))
            except Exception as exc:
                QMessageBox.warning(self, "导入失败", f"{Path(f).name} 无法读取：{exc}")
                continue
            name = Path(f).name
            self.page_docs.append({"name": name, "path": str(f), "image": img.copy()})
            last_img, last_name = img, name
            added += 1
        if not added:
            return
        self._push_undo("同屏追加导入图片")
        self.active_page = len(self.page_docs) - 1
        self.original_image = last_img
        self.page_image = last_img
        self.processed = None
        self.step1_phase = "adjust"
        self.step1_cropping = True
        self.step1_quad_mode = False
        self.canvas.quad_mode = False
        self.canvas.quad_points = []
        self._reset_bleach_protect()
        self.canvas.set_image(last_img)
        self._invalidate_after_image_change(clear_regions=False)
        self.step1_cropping = True
        self.canvas.crop_mode = True
        self.canvas.manual_mode = True
        self._update_step1_ui()
        self._show_page(0)
        self._refresh_page_strip()
        self.statusBar().showMessage(
            f"已同屏追加 {added} 张图片，当前共 {len(self.page_docs)} 页；"
            f"正在处理第 {self.active_page + 1} 页（{last_name}），完成后可切换其他页或进入第②步跨页拼合")

    def _switch_active_page(self, row: int):
        """在导入页缩略图条中切换正在调整/预处理的页。"""
        if getattr(self, "_page_guard", False) or row < 0 or row >= len(self.page_docs):
            return
        self._sync_active_page()
        self.active_page = row
        d = self.page_docs[row]
        im = d["image"]
        self.original_image = im
        self.page_image = im
        self.processed = None
        self.step1_phase = "ready"
        self.step1_cropping = False
        self.step1_quad_mode = False
        self.canvas.quad_mode = False
        self.canvas.quad_points = []
        self._reset_bleach_protect()
        self._pipeline_token += 1
        self._split_for = -1
        self.canvas.set_image(im)
        self._rebuild_ops_list()
        self._update_step1_ui()
        self._refresh_page_strip()
        self.statusBar().showMessage(f"已切换到第 {row + 1} 页（{d.get('name') or '图片'}），当前页调整/预处理结果单独保留")

    def _composite_sig(self) -> tuple:
        return tuple((id(d.get("image")), getattr(d.get("image"), "shape", ()),
                      getattr(d.get("image"), "ndim", 0)) for d in self.page_docs)

    def _composite_pages(self) -> np.ndarray | None:
        """把同屏多页垂直拼成一张长图，并记录每页在长图中的 y 区间。"""
        if not self.page_docs:
            img = self.processed.image if self.processed is not None else self.page_image
            self.page_offsets = [(0, img.shape[0], 0)] if img is not None else []
            return img
        if len(self.page_docs) == 1:
            img = self.page_docs[0].get("image")
            if img is None:
                return None
            self.page_offsets = [(0, img.shape[0], 0)]
            return img
        sig = self._composite_sig()
        if self._composite_cache is not None and self._composite_cache[0] == sig:
            return self._composite_cache[1]
        gap = 40
        parts: list[np.ndarray] = []
        offsets: list[tuple[int, int, int]] = []
        y = 0
        max_w = max(d["image"].shape[1] for d in self.page_docs)
        for pi, d in enumerate(self.page_docs):
            im = d["image"]
            if im.ndim == 2:
                im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
            band = np.full((gap + im.shape[0], max_w, 3), 255, dtype=np.uint8)
            band[gap:gap + im.shape[0], 0:im.shape[1]] = im
            if pi > 0:
                band[gap // 2, :, :] = (210, 210, 210)  # 页间分隔线
            offsets.append((y + gap, y + gap + im.shape[0], pi))
            parts.append(band)
            y += band.shape[0]
        out = np.vstack(parts)
        self.page_offsets = offsets
        self._composite_cache = (sig, out)
        return out

    def _page_offset_for(self, page_idx: int) -> int:
        for a, _b, pi in self.page_offsets:
            if pi == page_idx:
                return a
        return 0

    def _map_box_to_page(self, rect: tuple[int, int, int, int]) -> tuple[int, tuple[int, int, int, int]]:
        """把同屏长图坐标映射为 (页序号, 页内局部矩形)。"""
        x1, y1, x2, y2 = [int(v) for v in rect]
        if len(self.page_docs) <= 1:
            return 0, (x1, y1, x2, y2)
        if not self.page_offsets:
            self._composite_pages()
        hits = []
        for a, b, pi in self.page_offsets:
            top, bot = max(y1, a), min(y2, b)
            if bot > top:
                hits.append((bot - top, pi, a, b))
        if not hits:
            _, pi, a, b = min(self.page_offsets, key=lambda t: abs(y1 - (t[0] + t[1]) / 2))
            return pi, (x1, 0, x2, self.page_docs[pi]["image"].shape[0])
        _h, pi, a, b = max(hits, key=lambda t: t[0])
        return pi, (x1, max(0, y1 - a), x2, min(y2 - a, b - a))

    def _display_rect(self, reg: QuestionRegion) -> tuple[int, int, int, int]:
        """把题框的页内坐标换算成同屏长图显示坐标；page_rect 为 None 时 rect 已是显示坐标。"""
        r = getattr(reg, "page_rect", None)
        if r is None or len(self.page_docs) <= 1:
            return reg.rect
        dy = self._page_offset_for(getattr(reg, "page_idx", 0))
        return (int(r[0]), int(r[1]) + dy, int(r[2]), int(r[3]) + dy)

    def _region_page_image(self, page_idx: int) -> np.ndarray | None:
        if 0 <= page_idx < len(self.page_docs):
            return self.page_docs[page_idx].get("image")
        return self.processed.image if self.processed is not None else self.page_image

    # =====================================================================
    # 忙碌 / 当前图像
    # =====================================================================
    def _busy(self, on: bool, msg: str = ""):
        self.progress.setVisible(on)
        if on:
            self.progress.setRange(0, 0)
        else:
            self.progress.setRange(0, 100)
        QApplication.processEvents()
        if msg:
            self.statusBar().showMessage(msg)
        if not on:
            QApplication.processEvents()

    def _current_image(self) -> np.ndarray | None:
        # 第②步多页时返回同屏合成长图；其余阶段返回当前活动页 / 当前处理图像。
        if hasattr(self, "page_stack") and self.page_stack.currentIndex() == 1 and len(self.page_docs) > 1:
            return self._composite_pages()
        return self.processed.image if self.processed is not None else self.page_image

    def _idx(self, reg) -> int:
        for i, r in enumerate(self.regions):
            if r is reg:
                return i
        return -1

    def _chosen_questions(self) -> list[QuestionRegion]:
        return [r for r in self.regions if r.kind == "question" and id(r) in self.keep_ids]

    def _figure_indices(self, reg: QuestionRegion) -> list[int]:
        return [j for j, r in enumerate(self.regions) if r.kind == "figure" and r.bound_to is reg]

    # =====================================================================
    # 第 1 步：照片调整（adjust）→ 预处理（ready：一键预处理 / 逐项自行处理）→ 预处理完成（processed）
    # =====================================================================
    # 去手写四个强度对应的历史标签（与 _opt_rehand 的 label 一致）
    _REHAND_LABELS = ["智能（推荐）", "标准", "加强", "仅彩色"]

    # 涂抹擦除笔刷：屏幕上显示的笔迹宽度（px），实际擦除半径 = 宽度/2 ÷ 画布缩放（所见即所擦）
    _ERASE_BRUSH_PX = (16, 28, 44)
    _ERASE_BRUSH_NAMES = ("细", "中", "粗")

    def _apply_erase_brush(self):
        """把当前笔刷宽度同步给画布（画笔迹预览宽度），并写入设置。"""
        px = float(self._ERASE_BRUSH_PX[max(0, min(2, int(self.erase_brush)))])
        if hasattr(self, "canvas"):
            self.canvas.erase_brush_px = px
            self.canvas.erase_white = bool(self.erase_white)
            self.canvas.update()

    def _save_erase_prefs(self):
        try:
            save_settings({"erase_white_cover": bool(self.erase_white),
                           "erase_brush_size": int(self.erase_brush)})
            self.settings["erase_white_cover"] = bool(self.erase_white)
            self.settings["erase_brush_size"] = int(self.erase_brush)
        except Exception:
            pass

    def _op_labels_for(self, key: str) -> list[str]:
        """功能按键对应的撤销栈操作名（点选已执行 / 已撤销的按键时据此撤销 / 重做该步）。"""
        if key.startswith("rehand") and key[-1].isdigit():
            i = max(0, min(3, int(key[-1])))
            # 预处理页（ready）首次去手写叫「去手写（…）」，预处理完成后追加叫「重新去手写（…）」
            return [f"重新去手写（{self._REHAND_LABELS[i]}）", f"去手写（{self._REHAND_LABELS[i]}）"]
        return {
            "bleach": ["页面漂白"],
            "enhance": ["清晰增强"],
            "deskew": ["角度矫正"],
            "perspective": ["透视矫正"],
            "perspective_quad": ["选点透视矫正"],
            "rot_left": ["向左旋转 90°"],
            "rot_right": ["向右旋转 90°"],
            "rot_180": ["旋转 180°"],
            "preprocess": ["一键预处理"],
        }.get(key, [])

    # 阶段边界标签：功能按键的操作状态与“点选按键撤销/重做”只在当前阶段内生效，
    # 绝不跨越「完成调整（进入预处理）」「一键预处理」「返回调整阶段」「重置为原始照片」这些边界。
    _PHASE_FINISH_ADJUST = "完成调整（进入预处理）"
    _PHASE_ENTER_PROCESSED = "一键预处理"
    _PHASE_ENTER_ADJUST = "返回旋转 / 裁剪调整"
    _PHASE_BACK_ADJUST2 = "返回照片调整"
    _PHASE_RESET_ADJUST = "重置为原始照片"

    def _is_phase_boundary(self, label: str) -> bool:
        return (label.startswith(self._PHASE_FINISH_ADJUST)
                or label.startswith(self._PHASE_ENTER_PROCESSED)
                or label.startswith(self._PHASE_ENTER_ADJUST)
                or label.startswith(self._PHASE_BACK_ADJUST2)
                or label == self._PHASE_RESET_ADJUST)

    def _phase_scoped_labels(self) -> tuple[list[str], list[str]]:
        """当前阶段内的 (可撤销操作名, 可重做操作名)，均按时间先后排列，不含其它阶段的步骤。

        撤销栈：取最近一个阶段边界（完成调整 / 一键预处理 / 返回调整 / 重置）之后的步骤；
        重做栈：取最前面连续属于当前阶段的步骤，遇到阶段边界即停止。
        """
        labs = self.history.labels()
        rlabs = self.history.redo_labels()
        cut = 0
        for i, lb in enumerate(labs):
            if self._is_phase_boundary(lb):
                cut = i + 1
        u = labs[cut:]
        r: list[str] = []
        for lb in rlabs:
            if self._is_phase_boundary(lb):
                break
            r.append(lb)
        return u, r

    def _undo_to_labels(self, labels: list[str], name: str = "") -> bool:
        """点选已执行的功能按键：在当前阶段内撤销到这一步被撤回为止（其后步骤暂存到「重做」，可逐步恢复）。

        只在当前阶段范围内查找目标操作，避免在预处理阶段点“旋转 / 漂白”时一路撤销回调整阶段。
        """
        scoped_u, _ = self._phase_scoped_labels()
        if not any(lb in labels for lb in scoped_u):
            return False
        hit = False
        n = 0
        last_top = ""
        while self.history.can_undo:
            last_top = self.history.undo_label()
            if not self._undo():
                break
            n += 1
            if last_top in labels:
                hit = True
                break
        if hit:
            extra = (f"（其后的 {n - 1} 步已一并撤回，可点「重做」逐步恢复）" if n > 1
                     else "（可点「重做」或再点该功能按键恢复）")
            self.statusBar().showMessage(f"已撤销：{last_top}{extra}")
        return hit

    def _redo_to_labels(self, labels: list[str]) -> bool:
        """点选已撤销（可重做）的功能按键：在当前阶段内重做到这一步恢复为止。"""
        _, scoped_r = self._phase_scoped_labels()
        if not any(lb in labels for lb in scoped_r):
            return False
        hit = False
        top = ""
        while self.history.can_redo:
            top = self.history.redo_label()
            if not self._redo():
                break
            if top in labels:
                hit = True
                break
        if hit:
            self.statusBar().showMessage(f"已重做：{top}（再点该功能按键可撤销）")
        return hit

    def _rebuild_ops_list(self):
        self.ops_list.blockSignals(True)
        self.ops_list.clear()

        def add(text: str, key: str, color: str = "", enabled: bool = True, tip: str = ""):
            if not text:
                it = QListWidgetItem("——————————")
                it.setFlags(it.flags() & ~Qt.ItemIsEnabled)
                it.setForeground(QColor("#cbd5e1"))
            else:
                it = QListWidgetItem(text)
                if not enabled:
                    it.setFlags(it.flags() & ~Qt.ItemIsEnabled)
                if color:
                    it.setForeground(QColor(color))
            if tip:
                it.setToolTip(tip)
            it.setData(Qt.UserRole, key)
            self.ops_list.addItem(it)

        # 功能按键的“已执行 / 已撤销”只看当前阶段内的步骤（不把调整阶段的旋转、漂白算进预处理阶段）
        labs, redo_labs = self._phase_scoped_labels()
        can_u, can_r = self.history.can_undo, self.history.can_redo
        ul, rl = self.history.undo_label(), self.history.redo_label()

        # 顶部两条直接显示“撤销哪一步 / 重做哪一步”，点选即撤销 / 重做
        add(f"撤销上一步：{ul}" if can_u else "撤销上一步（暂无可撤销）", "undo",
            "#1d4ed8" if can_u else "", enabled=can_u)
        add(f"重做：{rl}" if can_r else "重做（暂无可重做）", "redo",
            "#1d4ed8" if can_r else "", enabled=can_r)
        add("", "sep", enabled=False)

        def op_state(labels: list[str]) -> str:
            # done=已执行（再点撤销）；redo=已撤销（再点重做）；todo=未执行
            if any(lb in labs for lb in labels):
                return "done"
            if any(lb in redo_labs for lb in labels):
                return "redo"
            return "todo"

        def decorate(text: str, labels: list[str], default_done: bool = False) -> tuple[str, str]:
            # 功能标签后的状态（含义写在面板标题：已执行再点=撤销，已撤销再点=重做）
            st = op_state(labels)
            if st == "done":
                return text + " · 已执行", "#047857"
            if st == "redo":
                return text + " · 已撤销", "#1d4ed8"
            if default_done:
                return text + " · 一键已含", "#6b7280"
            return text + " · 未执行", ""

        default_done = (self.step1_phase == "processed"
                        and any(lb.startswith(self._PHASE_ENTER_PROCESSED)
                                for lb in self.history.labels()))

        crop_tip = "在图上按住拖拽框选要保留的区域，松开即裁剪 / 截图（右键取消）"
        rehand_names = ["去手写 · 智能（推荐）", "去手写 · 标准", "去手写 · 加强", "去手写 · 仅彩色"]
        rehand_names2 = ["重新去手写 · 智能", "重新去手写 · 标准",
                         "重新去手写 · 加强", "重新去手写 · 仅彩色"]
        rehand_tips = ["智能（推荐）：双模型 + 填空语义，适合多数试卷（再点已执行的该项可撤销该步）",
                       "标准：擦除更彻底（含细笔迹）",
                       "加强：细线 / 几何线也擦（可能擦掉细印刷线，慎用）",
                       "仅彩色：只擦除彩色笔迹，不碰黑色印刷字"]
        deskew_tip = "自动检测文字行倾斜角度并旋转纠偏（已执行时再点一次即撤销该步）"
        persp_tip = "检测纸张四边边框，把拍斜 / 拍歪的页面拉正为矩形（已执行时再点一次即撤销该步）"
        quad_tip = ("手动选点透视矫正：在图上依次点击要校正区域的四个角（如几何题四角），点满 4 个自动拉正为矩形；"
                    "适合几何题拍照弯曲 / 只校正局部（右键取消）")
        quad_text = ("透视矫正：自己选四角 · 选点中…（右键取消）" if self.step1_quad_mode
                     else decorate("透视矫正：自己选四角", self._op_labels_for("perspective_quad"))[0])
        quad_color = "#7c3aed" if self.step1_quad_mode else decorate(
            "透视矫正：自己选四角", self._op_labels_for("perspective_quad"))[1]

        def add_protect_ops():
            n = len(self.bleach_protect_rects)
            active = bool(self.bleach_protect_mode)
            if active:
                txt = f"漂白保护：框选中…（已保护 {n} 处，点此结束 / 右键退出）"
            elif n:
                txt = f"漂白保护：框选不漂白区域（已保护 {n} 处，点此继续框选）"
            else:
                txt = "漂白保护：框选不漂白区域"
            add(txt, "bleach_protect", "#0f766e" if (active or n) else "",
                tip="在图上拖拽框选不希望被漂白的区域（如印章、彩色插图、手写批注、需要保留原貌的图形）；"
                    "可框选多处，漂白时这些区域保持原图像素不变")
            if n:
                add(f"清除漂白保护（{n} 处）", "bleach_protect_clear", "#b91c1c",
                    tip="清除全部漂白保护框，之后漂白恢复整页处理（可撤销）")

        if self.step1_phase == "adjust":
            for text, key in [("向左旋转 90°", "rot_left"), ("向右旋转 90°", "rot_right"),
                              ("旋转 180°", "rot_180")]:
                t, c = decorate(text, self._op_labels_for(key))
                add(t, key, c, tip="整张旋转 90° / 180°；再点已执行的旋转可撤销该步")
            add("裁剪 / 截图：已开启" if self.step1_cropping else "裁剪 / 截图：点此开启", "crop",
                "#047857" if self.step1_cropping else "", tip=crop_tip)
            for text, key, tip in [("页面漂白", "bleach", "漂白页面：去掉底色和灰影（再点已执行的漂白可撤销该步）"),
                                   ("角度矫正", "deskew", deskew_tip),
                                   ("透视矫正", "perspective", persp_tip)]:
                t, c = decorate(text, self._op_labels_for(key))
                add(t, key, c, tip=tip)
            add_protect_ops()
            add(quad_text, "perspective_quad", quad_color, tip=quad_tip)
            add("", "sep", enabled=False)
            add("重置为原始照片", "reset_adjust", tip="放弃全部调整，回到刚导入的原始照片（可撤销）")
            add("完成调整，进入预处理 →", "finish", "#1d4ed8",
                tip="保存调整后的照片并进入预处理页（不自动处理；进入后可一键预处理或逐项自行处理）")
        elif self.step1_phase == "ready":
            # 预处理页：一键预处理 + 自行点选各功能（全部作用于第 1 步调整后的照片）
            add("★ 一键预处理（自动完成全部步骤）", "preprocess", "#1d4ed8",
                tip="自动完成：透视矫正 + 文字正立 + AI 去手写（智能）+ 页面漂白 + 清晰增强（可撤销）")
            add("", "sep", enabled=False)
            for i, nm in enumerate(rehand_names):
                t, c = decorate(nm, self._op_labels_for(f"rehand{i}"))
                add(t, f"rehand{i}", c, tip=rehand_tips[i])
            t, c = decorate("页面漂白", self._op_labels_for("bleach"))
            add(t, "bleach", c, tip="漂白页面：去掉底色和灰影（再点已执行的漂白可撤销该步）")
            add_protect_ops()
            t, c = decorate("清晰增强", self._op_labels_for("enhance"))
            add(t, "enhance", c, tip="清晰增强（降噪 + 锐化），让文字更清楚（再点已执行的可撤销该步）")
            t, c = decorate("角度矫正", self._op_labels_for("deskew"))
            add(t, "deskew", c, tip=deskew_tip)
            t, c = decorate("透视矫正", self._op_labels_for("perspective"))
            add(t, "perspective", c, tip=persp_tip)
            add(quad_text, "perspective_quad", quad_color, tip=quad_tip)
            add("涂抹擦除：已开启（点此关闭）" if self.opt_erase
                else "涂抹擦除：点此开启", "erase",
                "#b91c1c" if self.opt_erase else "",
                tip="开启后在图上按住拖动，涂抹擦掉手写 / 残留笔迹（再点一次或右键退出）")
            if self.opt_erase:
                add(f"涂抹方式：{'白色覆盖（直接涂白原图）' if self.erase_white else '智能修复（去笔迹并补底纹）'} · 点此切换",
                    "erase_mode", "#b91c1c",
                    tip="白色覆盖：把涂抹区域直接覆盖成纯白（力度最大、最干净）；智能修复：按周围底纹 inpaint 修补")
                add(f"笔刷力度：{self._ERASE_BRUSH_NAMES[self.erase_brush]}（点此切换 细 → 中 → 粗）",
                    "erase_size", "#b91c1c",
                    tip="屏幕上看到的笔迹宽度就是实际擦除范围：细 / 中 / 粗循环切换")
            for text, key in [("旋转：向左 90°", "rot_left"), ("旋转：向右 90°", "rot_right")]:
                t, c = decorate(text, self._op_labels_for(key))
                add(t, key, c, tip="整张旋转 90°（再点已执行的可撤销该步）")
            add("裁剪 / 截图：已开启" if self.step1_cropping else "裁剪 / 截图：点此开启", "crop",
                "#047857" if self.step1_cropping else "", tip=crop_tip)
            add("", "sep", enabled=False)
            add("返回照片调整（旋转 / 裁剪）", "back_adjust",
                tip="回到第 1 步继续旋转 / 裁剪 / 漂白 / 角度矫正 / 透视矫正（可撤销）")
        else:
            for i, nm in enumerate(rehand_names2):
                t, c = decorate(nm, self._op_labels_for(f"rehand{i}"),
                                default_done=(i == 0 and default_done))
                add(t, f"rehand{i}", c, tip=rehand_tips[i])
            t, c = decorate("页面漂白", ["页面漂白"], default_done=default_done)
            add(t, "bleach", c, tip="重新漂白页面：去掉底色和灰影（已执行时再点一次即撤销该步）")
            add_protect_ops()
            t, c = decorate("清晰增强", ["清晰增强"], default_done=default_done)
            add(t, "enhance", c, tip="清晰增强（降噪 + 锐化），让文字更清楚（已执行时再点一次即撤销该步）")
            t, c = decorate("角度矫正", self._op_labels_for("deskew"), default_done=default_done)
            add(t, "deskew", c, tip=deskew_tip)
            t, c = decorate("透视矫正", self._op_labels_for("perspective"), default_done=default_done)
            add(t, "perspective", c, tip=persp_tip)
            add(quad_text, "perspective_quad", quad_color, tip=quad_tip)
            add("涂抹擦除：已开启（点此关闭）" if self.opt_erase
                else "涂抹擦除：点此开启", "erase",
                "#b91c1c" if self.opt_erase else "",
                tip="开启后在图上按住拖动，涂抹擦掉手写 / 残留笔迹（再点一次或右键退出）")
            if self.opt_erase:
                add(f"涂抹方式：{'白色覆盖（直接涂白原图）' if self.erase_white else '智能修复（去笔迹并补底纹）'} · 点此切换",
                    "erase_mode", "#b91c1c",
                    tip="白色覆盖：把涂抹区域直接覆盖成纯白（力度最大、最干净）；智能修复：按周围底纹 inpaint 修补")
                add(f"笔刷力度：{self._ERASE_BRUSH_NAMES[self.erase_brush]}（点此切换 细 → 中 → 粗）",
                    "erase_size", "#b91c1c",
                    tip="屏幕上看到的笔迹宽度就是实际擦除范围：细 / 中 / 粗循环切换")
            t, c = decorate("旋转：向左 90°", self._op_labels_for("rot_left"))
            add(t, "rot_left", c, tip="整张旋转 90°（已执行时再点一次即撤销该步）")
            t, c = decorate("旋转：向右 90°", self._op_labels_for("rot_right"))
            add(t, "rot_right", c, tip="整张旋转 90°（已执行时再点一次即撤销该步）")
            add("裁剪 / 截图", "crop", tip=crop_tip)
            add("", "sep", enabled=False)
            add("返回照片调整（旋转 / 裁剪）", "back_adjust",
                tip="放弃预处理结果，回到第 1 步重新旋转 / 裁剪 / 漂白 / 角度矫正 / 透视矫正（可撤销）")
        self.ops_list.blockSignals(False)
        # 宽度受限（无横向滚动条）+ 自动换行：重建后让列表按当前视口宽度重新计算每项高度，避免文字被省略
        self.ops_list.doItemsLayout()

    def _update_step1_ui(self):
        if not hasattr(self, "s1_title"):
            return
        img = self._current_image()
        fig_mode = bool(getattr(self, "bank_figure_mode", False) and getattr(self, "bank_figure_qid", ""))
        if hasattr(self, "s1_figure_done_btn"):
            self.s1_figure_done_btn.setVisible(fig_mode and img is not None)
        if hasattr(self, "s1_figure_cancel_btn"):
            self.s1_figure_cancel_btn.setVisible(fig_mode)
        if hasattr(self, "s1_add_page_btn"):
            self.s1_add_page_btn.setVisible(not fig_mode)
        if hasattr(self, "s1_primary_btn"):
            self.s1_primary_btn.setVisible(not fig_mode)
        if hasattr(self, "s1_preprocess_btn"):
            self.s1_preprocess_btn.setVisible((not fig_mode) and self.step1_phase == "ready" and img is not None)
        if fig_mode:
            q = db.get_question(self.bank_figure_qid) or {}
            tag = f"No.{q.get('seq') or '?'}（原题第 {q.get('number') or '?'} 题）"
            self.s1_title.setText(f"为错题本 {tag} 制作附图 · 导入 / 旋转 / 裁剪")
            self.s1_hint.setText("当前是为错题本中选定的题目制作附图：拖入或点「导入照片」选择图片，"
                                 "在左侧进行旋转 / 裁剪 / 漂白 / 角度矫正 / 透视矫正等处理；"
                                 "完成后点右下「完成附图并绑定到选题 ✓」，处理好的图片会自动绑定到刚才选定的题目并回到错题本管理。")
            if img is not None:
                h, w = img.shape[:2]
                self.s1_result.setText(
                    f"附图制作中 → {tag}\n\n当前附图：{w} × {h}\n清晰度：{clarity_score(img):.0f}\n"
                    f"已记忆操作 {len(self.history)} / {self.history.limit} 步\n\n"
                    "可继续在左侧点选处理（撤销 / 重做均可用）；满意后点「完成附图并绑定到选题 ✓」。")
            else:
                self.s1_result.setText(
                    f"附图制作中 → {tag}\n\n请把附图照片拖进窗口，或点左上角「导入照片」/「摄像头拍照」。"
                    "\n完成后将自动绑定回这道错题。")
            if hasattr(self, "canvas"):
                if self.step1_quad_mode:
                    self.canvas.crop_mode = False
                    self.canvas.manual_mode = False
                    self.canvas.erase_mode = False
                elif self.step1_phase == "adjust":
                    self.canvas.crop_mode = bool(self.step1_cropping)
                    self.canvas.manual_mode = bool(self.step1_cropping)
                else:
                    self.canvas.crop_mode = False
                    if not self.opt_erase:
                        self.canvas.manual_mode = False
            self._sync_active_page()
            self._refresh_page_strip()
            return
        if self.step1_phase == "adjust":
            self.s1_title.setText("第 1 步 · 调整照片（旋转 / 裁剪 / 漂白 / 角度矫正 / 透视矫正）")
            self.s1_hint.setText("导入后先调整照片：左侧点选旋转、裁剪（截图）、页面漂白、角度矫正、透视矫正；"
                                 "每一步都在左侧显示状态，再点一次即可撤销或重做。调整好点「完成调整，进入预处理 →」："
                                 "只保存当前调整后的照片，不做自动预处理。")
            self.s1_primary_btn.setText("完成调整，进入预处理 →")
            if img is not None:
                h, w = img.shape[:2]
                self.s1_result.setText(
                    f"阶段：照片调整（旋转 / 裁剪 / 漂白 / 角度矫正 / 透视矫正）\n\n当前照片：{w} × {h}\n"
                    f"清晰度：{clarity_score(img):.0f}\n"
                    f"已记忆操作 {len(self.history)} / {self.history.limit} 步（左侧显示状态，可点选撤销哪一步）\n\n"
                    "点「完成调整，进入预处理 →」后只保存调整后的照片并进入预处理页（不会自动处理）：\n"
                    "在那里可点「一键预处理」，也可逐项点选功能自行处理。")
            else:
                self.s1_result.setText("尚未导入照片。\n\n请把试卷照片拖进窗口，或点左上角「导入照片」/「摄像头拍照」。")
        elif self.step1_phase == "ready":
            self.s1_title.setText("第 1 步 · 预处理（一键预处理，或点选左侧功能自行处理）")
            self.s1_hint.setText("第 1 步调整后的照片已保存为当前操作对象（不会自动预处理）。"
                                 "点右侧「一键预处理」自动完成：透视矫正 + 文字正立 + AI 去手写 + 页面漂白 + 清晰增强；"
                                 "也可在左侧逐项点选「去手写 / 页面漂白 / 清晰增强 / 角度矫正 / 透视矫正 / 旋转 / 裁剪 / 涂抹擦除」"
                                 "自行处理（每一步都显示状态，再点一次即可撤销 / 重做）。处理完点「下一步：智能分题框选 →」。")
            self.s1_primary_btn.setText("下一步：智能分题框选 →")
            if img is not None:
                h, w = img.shape[:2]
                self.s1_result.setText(
                    f"阶段：待预处理（当前对象 = 第 1 步调整后的照片）\n\n"
                    f"当前照片：{w} × {h} · 清晰度 {clarity_score(img):.0f}\n"
                    f"已记忆操作 {len(self.history)} / {self.history.limit} 步\n\n"
                    "尚未预处理：\n· 点右侧蓝色「一键预处理」自动完成全部步骤；\n"
                    "· 或在左侧逐项点选功能自行处理（每一步都可单独撤销 / 重做）。")
        else:
            self.s1_title.setText("第 1 步 · 预处理（左侧功能按键显示操作状态）")
            self.s1_hint.setText("预处理已完成（去手写 + 漂白 + 清晰增强）。左侧每个功能按键都标出了状态："
                                 "「已执行」的再点一次即撤销该步，「已撤销」的再点一次即重做该步；也可点顶部「撤销上一步 / 重做」。"
                                 "还可继续点选左侧功能追加处理，满意后点「下一步：智能分题框选」。")
            self.s1_primary_btn.setText("下一步：智能分题框选 →")
            res = self.processed
            if res is not None and img is not None:
                h, w = img.shape[:2]
                hw = "已执行（双模型 + 填空语义）" if res.handwriting_mask is not None else "未执行"
                self.s1_result.setText(
                    f"阶段：预处理完成（后续操作对象）\n\n"
                    f"当前图像：{w} × {h} · 清晰度 {clarity_score(img):.0f}\n"
                    f"透视矫正：{'是' if res.perspective_ok else '否（未检测到纸张边框）'}\n"
                    f"文字正立旋转：{int(res.rotation) * 90}°\n纠偏角度：{res.angle:+.2f}°\n"
                    f"去手写：{hw}\n页面漂白 / 清晰增强：已应用\n"
                    f"可撤销 {len(self.history)} / {self.history.limit} 步")
        if hasattr(self, "canvas"):
            self.canvas.protect_mode = bool(self.bleach_protect_mode)
            self.canvas.protect_rects = list(self.bleach_protect_rects)
            if self.bleach_protect_mode:
                self.canvas.crop_mode = False
                self.canvas.manual_mode = True
                self.canvas.erase_mode = False
            elif self.step1_quad_mode:
                self.canvas.crop_mode = False
                self.canvas.manual_mode = False
                self.canvas.erase_mode = False
            elif self.step1_phase == "adjust":
                self.canvas.crop_mode = bool(self.step1_cropping)
                self.canvas.manual_mode = bool(self.step1_cropping)
            else:
                self.canvas.crop_mode = False
                if not self.opt_erase:
                    self.canvas.manual_mode = False
        self._sync_active_page()
        self._refresh_page_strip()
        if len(self.page_docs) > 1:
            self.s1_result.setText(
                self.s1_result.text()
                + f"\n\n同屏共 {len(self.page_docs)} 页（当前第 {self.active_page + 1} 页）："
                "右侧列表可切换处理，第②步支持跨页同屏框选与拼合。")

    def _set_crop_mode(self, on: bool):
        self.step1_cropping = bool(on)
        self.canvas.crop_mode = bool(on)
        self.canvas.manual_mode = bool(on)
        if on:
            self.bleach_protect_mode = False
            self.step1_quad_mode = False
            self.canvas.quad_mode = False
            self.canvas.quad_points = []
            self.canvas.erase_mode = False
            self.opt_erase = False
            self._sync_bleach_protect_canvas()
        self._rebuild_ops_list()
        self._update_step1_ui()

    def _s1_primary(self):
        if self.step1_phase == "adjust":
            self._finish_adjust()
        else:
            self._goto_step(2)

    def _on_op_clicked(self, item: QListWidgetItem):
        key = item.data(Qt.UserRole)
        if key in (None, "sep"):
            return
        if key == "undo":
            self._undo()
            return
        if key == "redo":
            self._redo()
            return
        # 功能按键显示操作状态：已执行的再点一次 = 撤销这一步；已撤销的再点一次 = 重做这一步
        labels = self._op_labels_for(key)
        if labels and key not in ("crop", "erase", "perspective_quad"):
            # 只在当前阶段内判断“已执行 / 已撤销”：预处理阶段再点旋转 / 漂白是新的操作，
            # 不会把调整阶段的操作以及一键预处理一并撤销掉。
            scoped_u, scoped_r = self._phase_scoped_labels()
            if any(lb in scoped_u for lb in labels):
                self._undo_to_labels(labels)
                return
            if any(lb in scoped_r for lb in labels):
                self._redo_to_labels(labels)
                return
        if key == "rot_left":
            self._rotate_current(1, "向左旋转 90°")
        elif key == "rot_right":
            self._rotate_current(-1, "向右旋转 90°")
        elif key == "rot_180":
            self._rotate_current(2, "旋转 180°")
        elif key == "crop":
            if self.step1_phase == "adjust" or not self.step1_cropping:
                self._set_crop_mode(not self.step1_cropping)
                self.statusBar().showMessage("裁剪 / 截图已开启：在图上按住拖拽框选要保留的区域，松开即裁剪（右键取消）"
                                             if self.step1_cropping else "裁剪 / 截图已关闭")
            else:
                self._set_crop_mode(False)
        elif key == "reset_adjust":
            self._reset_adjust()
        elif key == "finish":
            self._finish_adjust()
        elif key == "preprocess":
            self._preprocess_page()
        elif key.startswith("rehand"):
            self._opt_rehand(int(key[-1]))
        elif key == "bleach":
            self._opt_bleach()
        elif key == "bleach_protect":
            self._toggle_bleach_protect()
        elif key == "bleach_protect_clear":
            self._clear_bleach_protect()
        elif key == "enhance":
            self._opt_enhance()
        elif key == "deskew":
            self._opt_deskew()
        elif key == "perspective":
            self._opt_perspective()
        elif key == "perspective_quad":
            self._toggle_quad_mode()
        elif key == "erase":
            self._toggle_opt_erase()
        elif key == "erase_mode":
            self.erase_white = not self.erase_white
            self._apply_erase_brush()
            self._save_erase_prefs()
            self._rebuild_ops_list()
            self.statusBar().showMessage(
                "涂抹方式已切换为：" + ("白色覆盖（直接涂白原图，力度最大）" if self.erase_white
                                        else "智能修复（按底纹 inpaint 修补）") + " · 在图上按住拖动即可擦除")
        elif key == "erase_size":
            self.erase_brush = (int(self.erase_brush) + 1) % 3
            self._apply_erase_brush()
            self._save_erase_prefs()
            self._rebuild_ops_list()
            self.statusBar().showMessage(
                f"笔刷力度已切换为：{self._ERASE_BRUSH_NAMES[self.erase_brush]}（屏幕上红色笔迹宽度即实际擦除范围）")
        elif key == "back_adjust":
            self._back_to_adjust()

    def _on_step1_crop_drawn(self, rect):
        img = self._current_image()
        if img is None:
            return
        h, w = img.shape[:2]
        x1, y1, x2, y2 = [int(v) for v in rect]
        x1, x2 = max(0, min(w - 1, x1)), max(0, min(w, x2))
        y1, y2 = max(0, min(h - 1, y1)), max(0, min(h, y2))
        if x2 - x1 < 24 or y2 - y1 < 24:
            self.statusBar().showMessage("裁剪区域太小（至少 24×24 像素），请重新拖拽框选")
            return
        out = img[y1:y2, x1:x2].copy()
        self._push_undo("裁剪 / 截图")
        self._reset_bleach_protect()
        if self.processed is not None and self.step1_phase == "processed":
            self.processed.image = out
        else:
            self.page_image = out
        self._invalidate_after_image_change(clear_regions=True)
        if self.step1_phase == "adjust":
            self._set_crop_mode(True)
        self.canvas.set_image(out)
        self.statusBar().showMessage(
            f"已裁剪 / 截图为 {out.shape[1]}×{out.shape[0]}，后续操作以这张修改后的图片为对象（可撤销）")

    def _rotate_current(self, k: int, label: str):
        img = self._current_image()
        if img is None:
            return
        out = np.rot90(img, k).copy()
        self._push_undo(label)
        self._reset_bleach_protect()
        if self.processed is not None and self.step1_phase == "processed":
            self.processed.image = out
        else:
            self.page_image = out
        self._invalidate_after_image_change(clear_regions=True)
        if self.step1_phase == "adjust":
            self._set_crop_mode(True)
        self.canvas.set_image(out)
        self.statusBar().showMessage(f"已{label}，当前 {out.shape[1]}×{out.shape[0]}（后续操作以修改后的图片为对象，可撤销）")

    def _reset_adjust(self):
        if self.original_image is None:
            return
        self._push_undo("重置为原始照片")
        self._reset_bleach_protect()
        self.page_image = self.original_image
        self.processed = None
        self.step1_phase = "adjust"
        self._invalidate_after_image_change(clear_regions=True)
        self._set_crop_mode(True)
        self.canvas.set_image(self.page_image)
        self.statusBar().showMessage("已重置为刚导入的原始照片（可撤销）")

    def _finish_adjust(self):
        """第 1 步点「完成调整，进入预处理」：只保存调整后的照片，不做自动预处理。"""
        if self.page_image is None:
            QMessageBox.information(self, "提示", "请先导入试卷照片")
            return
        if self.step1_phase != "adjust":
            self._goto_step(2)
            return
        self._push_undo(self._PHASE_FINISH_ADJUST)      # 撤销可回到照片调整阶段（同一张调整后的照片）
        self.step1_cropping = False
        self.canvas.crop_mode = False
        self.canvas.manual_mode = False
        self.step1_phase = "ready"
        self.canvas.set_image(self._current_image())
        self._refresh_region_list()
        self._rebuild_ops_list()
        self._update_step1_ui()
        h, w = self.page_image.shape[:2]
        self.statusBar().showMessage(
            f"已完成照片调整：以这张 {w}×{h} 的照片进入预处理（未自动处理）。"
            "点「一键预处理」自动完成，或在左侧逐项点选功能自行处理（可撤销回到调整）")

    def _preprocess_page(self):
        """一键预处理（预处理页执行）：透视矫正 + 文字正立 + 去手写 + 漂白 + 清晰增强。"""
        if self.page_image is None:
            QMessageBox.information(self, "提示", "请先导入照片")
            return False
        if self.step1_phase == "adjust":
            QMessageBox.information(self, "提示", "请先点「完成调整，进入预处理 →」，进入预处理页后再一键预处理")
            return False
        if self.step1_phase != "ready":
            return False
        if self._selftest:
            return False
        strength = int(self.settings.get("handwriting_strength", 0))
        self._busy(True, "正在一键预处理：透视矫正、文字正立、AI 去手写（黑+彩+填空语义）、页面漂白、清晰增强…")
        try:
            res = preprocess_page(
                self.page_image,
                perspective=True,
                deskew=self.settings.get("auto_deskew", True),
                remove_hand=self.settings.get("auto_remove_handwriting", True),
                enhance=self.settings.get("auto_enhance", True),
                bleach=self.settings.get("page_bleach", True),
                handwriting_strength=strength,
                ocr_engine=self.ocr,
                semantic_fillblank=True,
            )
        except Exception as exc:
            QMessageBox.warning(self, "预处理失败", f"{type(exc).__name__}: {exc}")
            return False
        finally:
            self._busy(False)
        self._push_undo(f"{self._PHASE_ENTER_PROCESSED}（透视矫正+文字正立+去手写+页面漂白+清晰增强）")
        self._reset_bleach_protect()
        self.processed = res
        self.step1_phase = "processed"
        self.step1_cropping = False
        self._invalidate_after_image_change(clear_regions=True)
        self.canvas.set_image(res.image)
        seg4 = HandwritingSegmenter.instance().available
        dis = BinaryHandwritingSegmenter.instance().available
        ai = "双模型" if (seg4 and dis) else ("单模型" if (seg4 or dis) else "规则")
        self.statusBar().showMessage(
            f"一键预处理完成 · {ai} · 透视:{'是' if res.perspective_ok else '否'} · 旋转:{res.rotation * 90}° · "
            f"纠偏:{res.angle:+.2f}° · 清晰度 {clarity_score(res.image):.0f} · "
            "左侧功能按键显示每步状态：再点已执行的按键可撤销该步，再点已撤销的可重做")
        if not self._selftest:
            self._show_page(0)
        return True

    def _invalidate_after_image_change(self, clear_regions: bool = True):
        if clear_regions:
            self.regions = []
            self.keep_ids = set()
            self.checked_regions = set()
            self.reflow_cache = {}
            self.reflow_current = None
            self._fig_current = None
            self.stitch_source = None
            self.link_figure_source = None
            self.formula_box_mode = False
        self.opt_erase = False
        self.step1_quad_mode = False
        self.pure_figure_mode = False
        self.figure_box_mode = False
        if hasattr(self, "btn_fig_box"):
            self.btn_fig_box.setChecked(False)
        self.canvas.erase_mode = False
        self.canvas.manual_mode = False
        self.canvas.crop_mode = False
        self.canvas.quad_mode = False
        self.canvas.quad_points = []
        self.step1_cropping = False
        if hasattr(self, "btn_manual"):
            self.btn_manual.setChecked(False)
            self.btn_erase.setChecked(False)
        if hasattr(self, "btn_pure_fig"):
            self.btn_pure_fig.setChecked(False)
        self._pipeline_token += 1
        self._split_for = -1
        self.canvas.set_image(self._current_image())
        self._refresh_region_list()
        self._refresh_reflow_list()
        self._refresh_commit_list()
        self._refresh_print_list()
        self._rebuild_ops_list()
        self._update_step1_ui()

    def _back_to_adjust(self):
        if self.step1_phase == "adjust":
            return
        self._push_undo("返回照片调整（旋转 / 裁剪）")
        self._reset_bleach_protect()
        self.processed = None
        self.step1_phase = "adjust"
        self._invalidate_after_image_change(clear_regions=True)
        self._set_crop_mode(True)
        self.canvas.set_image(self.page_image)
        self._show_page(0)
        self.statusBar().showMessage(
            "已返回照片调整：可重新旋转 / 裁剪 / 漂白 / 角度矫正 / 透视矫正，完成后点「完成调整，进入预处理」（可撤销）")

    def _opt_rehand(self, strength: int):
        img = self._current_image()
        if img is None:
            return
        if self._selftest:
            return
        names = {"智能（推荐）": "智能", "标准": "标准", "加强": "加强", "仅彩色": "仅彩色"}
        key = ["智能（推荐）", "标准", "加强", "仅彩色"][max(0, min(3, strength))]
        verb = "重新去手写" if self.step1_phase == "processed" else "去手写"
        self._busy(True, f"正在{verb}（{key}）并漂白页面…")
        try:
            semantic = None
            lines = None
            if strength in (0, 1, 2):
                try:
                    lines = self.ocr.recognize(img)
                    semantic = fillblank_handwriting_mask(img.shape, lines, img=img) if lines else None
                except Exception:
                    semantic = None
                    lines = None
            cleaned, mask = remove_handwriting(img, strength, extra_mask=semantic, bleach=True,
                                               ocr_lines=lines, protect_rects=self.bleach_protect_rects)
            cleaned = clean_scan_artifacts(cleaned)
            if strength in (0, 1, 2):
                cleaned, residue_cnt = cleanup_residue(cleaned, self.ocr)
            else:
                residue_cnt = 0
        except Exception as exc:
            QMessageBox.warning(self, "去手写失败", f"{type(exc).__name__}: {exc}")
            return
        finally:
            self._busy(False)
        self._push_undo(f"{verb}（{key}）")
        if self.processed is not None:
            self.processed.image = cleaned
            self.processed.handwriting_mask = mask
        else:
            self.page_image = cleaned
        self._invalidate_after_image_change(clear_regions=True)
        self.canvas.set_image(cleaned)
        self._sync_bleach_protect_canvas()
        n_prot = len(self.bleach_protect_rects)
        self.statusBar().showMessage(
            f"已{verb}（{key}，掩码 {int((mask > 0).sum())} 像素）"
            + (f" · 保护 {n_prot} 处区域" if n_prot else "")
            + " · 残留笔迹可用「涂抹擦除」补擦 · 可撤销")

    def _opt_deskew(self):
        """角度矫正：检测文字行倾斜角度并自动旋转纠偏（白底填充边角）。"""
        img = self._current_image()
        if img is None:
            return
        try:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
            angle = float(estimate_skew_angle(gray))
            if abs(angle) < 0.3:
                self.statusBar().showMessage("角度矫正：页面已基本水平（倾斜 < 0.3°），无需旋转纠偏")
                return
            out = rotate_image(img, angle)
        except Exception as exc:
            QMessageBox.warning(self, "角度矫正失败", f"{type(exc).__name__}: {exc}")
            return
        self._push_undo("角度矫正")
        self._reset_bleach_protect()
        if self.processed is not None and self.step1_phase == "processed":
            self.processed.image = out
        else:
            self.page_image = out
        self._invalidate_after_image_change(clear_regions=True)
        if self.step1_phase == "adjust":
            self._set_crop_mode(True)
        self.canvas.set_image(out)
        self.statusBar().showMessage(f"已完成角度矫正：自动纠偏 {angle:+.2f}°（再点左侧「角度矫正」可撤销）")

    def _opt_perspective(self):
        """透视矫正：检测纸张四边边框，把拍斜 / 拍歪的页面拉正为矩形。"""
        img = self._current_image()
        if img is None:
            return
        try:
            out, ok = rectify_perspective(img)
        except Exception as exc:
            QMessageBox.warning(self, "透视矫正失败", f"{type(exc).__name__}: {exc}")
            return
        if not ok or out is img:
            self.statusBar().showMessage("透视矫正：未检测到纸张四边边框，可先裁剪掉背景后再试")
            return
        self._push_undo("透视矫正")
        self._reset_bleach_protect()
        if self.processed is not None and self.step1_phase == "processed":
            self.processed.image = out
        else:
            self.page_image = out
        self._invalidate_after_image_change(clear_regions=True)
        if self.step1_phase == "adjust":
            self._set_crop_mode(True)
        self.canvas.set_image(out)
        self.statusBar().showMessage(
            f"已完成透视矫正：{img.shape[1]}×{img.shape[0]} → {out.shape[1]}×{out.shape[0]}（再点可撤销）")

    def _toggle_quad_mode(self):
        """选点透视矫正：在画布上自己点四角（适合几何题拍照弯曲 / 只校正局部）。"""
        if self._current_image() is None:
            QMessageBox.information(self, "提示", "请先导入试卷照片")
            return
        if self.step1_quad_mode:
            self._set_quad_mode(False)
            return
        self._set_quad_mode(True)

    def _set_quad_mode(self, on: bool):
        self.step1_quad_mode = bool(on)
        self.canvas.quad_mode = bool(on)
        self.canvas.quad_points = []
        if on:
            self.bleach_protect_mode = False
            self._sync_bleach_protect_canvas()
            self.canvas.crop_mode = False
            self.canvas.manual_mode = False
            self.canvas.erase_mode = False
            self.opt_erase = False
            self.step1_cropping = False
            self.statusBar().showMessage(
                "选点透视矫正：在图上依次点击要校正区域的四个角（左上→右上→右下→左下），点满 4 个自动拉正为矩形；右键取消")
        else:
            if self.step1_phase == "adjust":
                self.step1_cropping = True
                self.canvas.crop_mode = True
                self.canvas.manual_mode = True
            self.statusBar().showMessage("已退出选点透视矫正")
        self.canvas.update()
        self._rebuild_ops_list()
        self._update_step1_ui()

    def _on_quad_picked(self, pts):
        img = self._current_image()
        if img is None or not pts:
            return
        self.step1_quad_mode = False
        self.canvas.quad_mode = False
        try:
            out, ok = rectify_perspective_points(img, pts)
        except Exception as exc:
            QMessageBox.warning(self, "选点透视矫正失败", f"{type(exc).__name__}: {exc}")
            out, ok = img, False
        if not ok or out is img:
            self._set_quad_mode(True)
            self.statusBar().showMessage(
                "选点透视矫正：四点需围成有效的四边形（不要共线或点得太近），请重新点击四角；右键取消")
            return
        self._push_undo("选点透视矫正")
        self._reset_bleach_protect()
        if self.processed is not None and self.step1_phase == "processed":
            self.processed.image = out
        else:
            self.page_image = out
        self._invalidate_after_image_change(clear_regions=True)
        if self.step1_phase == "adjust":
            self._set_crop_mode(True)
        self.canvas.set_image(out)
        self.statusBar().showMessage(
            f"已完成选点透视矫正：{img.shape[1]}×{img.shape[0]} → {out.shape[1]}×{out.shape[0]}"
            "（已按所选四角拉正为矩形，可撤销）")

    def _sync_bleach_protect_canvas(self):
        if hasattr(self, "canvas"):
            self.canvas.protect_rects = list(self.bleach_protect_rects)
            self.canvas.protect_mode = bool(self.bleach_protect_mode)
            self.canvas.update()

    def _reset_bleach_protect(self):
        """几何变换 / 切换页面 / 重新导入后，原来的保护框坐标失效，清空保护区域。"""
        self.bleach_protect_rects = []
        self.bleach_protect_mode = False
        self._sync_bleach_protect_canvas()

    def _toggle_bleach_protect(self):
        """漂白保护：在图上框选不参与漂白的区域（可框选多处）。"""
        if self._current_image() is None:
            QMessageBox.information(self, "提示", "请先导入试卷照片")
            return
        on = not self.bleach_protect_mode
        self.bleach_protect_mode = bool(on)
        if on:
            self.opt_erase = False
            self.step1_quad_mode = False
            if hasattr(self, "canvas"):
                self.canvas.quad_mode = False
                self.canvas.quad_points = []
        self._sync_bleach_protect_canvas()
        self._update_step1_ui()
        self._rebuild_ops_list()
        self.statusBar().showMessage(
            ("漂白保护框选已开启：在图上按住拖拽框选不需要漂白的区域（可连续框选多处，右键退出）；"
             "之后点「页面漂白」，保护区域内保持原图不变") if on else "漂白保护框选已关闭（已框选的保护区域保留）")

    def _add_bleach_protect_rect(self, rect):
        img = self._current_image()
        if img is None:
            return
        h, w = img.shape[:2]
        x1, y1, x2, y2 = [int(v) for v in rect]
        x1, x2 = max(0, min(w - 1, x1)), max(0, min(w, x2))
        y1, y2 = max(0, min(h - 1, y1)), max(0, min(h, y2))
        if x2 - x1 < 8 or y2 - y1 < 8:
            self.statusBar().showMessage("漂白保护区域太小，请重新拖拽框选")
            return
        self._push_undo("框选漂白保护区域")
        self.bleach_protect_rects.append((x1, y1, x2, y2))
        self._sync_bleach_protect_canvas()
        self._rebuild_ops_list()
        self._update_step1_ui()
        self.statusBar().showMessage(
            f"已添加第 {len(self.bleach_protect_rects)} 处漂白保护区域（页面漂白时保持原图，不漂白；"
            "可继续拖拽添加，右键退出框选）")

    def _clear_bleach_protect(self, *_args):
        had_rects = bool(self.bleach_protect_rects)
        had_mode = bool(self.bleach_protect_mode)
        if not had_rects and not had_mode:
            return
        if had_rects:
            self._push_undo("清除漂白保护")
        self.bleach_protect_rects = []
        self.bleach_protect_mode = False
        self._sync_bleach_protect_canvas()
        self._update_step1_ui()
        self._rebuild_ops_list()
        self.statusBar().showMessage("已清除全部漂白保护区域" + ("（可撤销）" if had_rects else ""))

    def _opt_bleach(self):
        img = self._current_image()
        if img is None:
            return
        try:
            out = bleach_page(img, protect_rects=self.bleach_protect_rects)
        except Exception as exc:
            QMessageBox.warning(self, "漂白失败", f"{type(exc).__name__}: {exc}")
            return
        n_prot = len(self.bleach_protect_rects)
        self._push_undo("页面漂白")
        if self.processed is not None and self.step1_phase == "processed":
            self.processed.image = out
        else:
            self.page_image = out
        self._invalidate_after_image_change(clear_regions=True)
        if self.step1_phase == "adjust":
            if self.bleach_protect_mode:
                self.canvas.crop_mode = False
                self.canvas.manual_mode = True
            else:
                self._set_crop_mode(True)
        self.canvas.set_image(out)
        self._sync_bleach_protect_canvas()
        prot_txt = f"（已保护 {n_prot} 处区域不漂白）" if n_prot else ""
        self.statusBar().showMessage(
            f"已漂白页面{prot_txt}（再点可撤销）" if self.step1_phase == "processed"
            else f"已漂白页面{prot_txt}（再点左侧「页面漂白」可撤销，也可重做）")

    def _opt_enhance(self):
        img = self._current_image()
        if img is None:
            return
        try:
            out = enhance_document(img)
        except Exception as exc:
            QMessageBox.warning(self, "增强失败", f"{type(exc).__name__}: {exc}")
            return
        self._push_undo("清晰增强")
        if self.processed is not None and self.step1_phase == "processed":
            self.processed.image = out
        else:
            self.page_image = out
        self._invalidate_after_image_change(clear_regions=True)
        if self.step1_phase == "adjust":
            self._set_crop_mode(True)
        self.canvas.set_image(out)
        self.statusBar().showMessage("已做清晰增强（降噪 + 锐化；再点左侧「清晰增强」可撤销）")

    def _toggle_opt_erase(self):
        on = not self.opt_erase
        self.opt_erase = on
        self.canvas.erase_mode = on
        if on:
            self.bleach_protect_mode = False
            self._sync_bleach_protect_canvas()
            self.canvas.manual_mode = False
            self.canvas.crop_mode = False
            self.step1_cropping = False
        self._apply_erase_brush()
        self._rebuild_ops_list()
        self._update_step1_ui()
        self.statusBar().showMessage(
            (f"涂抹擦除已开启（{'白色覆盖' if self.erase_white else '智能修复'} · 笔刷{self._ERASE_BRUSH_NAMES[self.erase_brush]}）："
             "在要擦掉的手写 / 残留笔迹上按住拖动，屏幕上笔迹宽度即实际擦除范围（再点一次或右键退出）")
            if on else "涂抹擦除已关闭")

    def _on_erase_stroke(self, stroke: list[tuple[int, int]]):
        img = self._current_image()
        if img is None:
            return
        h, w = img.shape[:2]
        # 笔刷半径按“所见即所擦”换算：画布上显示的笔迹宽度(px) ÷ 当前缩放 = 原图像素半径
        scale = float(getattr(self.canvas, "_scale", 1.0) or 1.0)
        if not (0.01 <= scale <= 20.0):
            scale = 1.0
        brush_px = float(self._ERASE_BRUSH_PX[max(0, min(2, int(self.erase_brush)))])
        radius = max(6, int(round(brush_px * 0.5 / scale)))
        radius = min(radius, max(8, int(min(h, w) * 0.12)))
        mask = np.zeros((h, w), np.uint8)
        pts = [(int(x), int(y)) for x, y in stroke]
        if not pts:
            return
        # 逐点圆 + 相邻点粗连线：快速拖动也不会出现断点（原来只按稀疏采样点补圆，笔迹会断成点）
        for x, y in pts:
            cv2.circle(mask, (x, y), radius, 255, -1, lineType=cv2.LINE_8)
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            cv2.line(mask, (x1, y1), (x2, y2), 255, radius * 2, lineType=cv2.LINE_8)
        out = img.copy()
        if self.erase_white:
            # 白色覆盖：直接把涂抹区域覆盖成纯白（不看原底色，力度最大、最干净）
            out[mask > 0] = 255
            mode_name = "白色覆盖"
        else:
            # 智能修复：掩码外扩一圈再 inpaint，粗笔刷下不会留下字迹灰边
            ksz = max(3, (radius // 3) * 2 + 1)
            m2 = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (min(15, ksz), min(15, ksz))),
                            iterations=1)
            out = cv2.inpaint(out, m2, max(4, min(12, radius // 2)), cv2.INPAINT_TELEA)
            mode_name = "智能修复"
        self._push_undo("涂抹擦除")
        if self.processed is not None:
            self.processed.image = out
        else:
            self.page_image = out
        self.canvas.set_image(out)
        if self.page_stack.currentIndex() == 1:
            self._refresh_region_list()
        self._refresh_print_list()
        self._schedule_reflow_preview()
        self.statusBar().showMessage(
            f"已擦除涂抹区域（{mode_name} · 笔刷{self._ERASE_BRUSH_NAMES[self.erase_brush]} · 半径 {radius}px · 可撤销）")

    # =====================================================================
    # 第 2 步：智能分题框选 / 题框交互（手动框选、拼题、连图、公式框选）
    # =====================================================================
    def _off_manual_canvas(self):
        if hasattr(self, "btn_manual"):
            self.btn_manual.setChecked(False)
        if hasattr(self, "btn_erase"):
            self.btn_erase.setChecked(False)
        if hasattr(self, "btn_pure_fig"):
            self.btn_pure_fig.setChecked(False)
        if hasattr(self, "btn_fig_box"):
            self.btn_fig_box.setChecked(False)
        self.pure_figure_mode = False
        self.figure_box_mode = False
        self.canvas.manual_mode = False
        self.canvas.crop_mode = False
        self.canvas.erase_mode = False
        self.formula_box_mode = False

    def _cancel_modes(self):
        self.stitch_source = None
        self.link_figure_source = None
        self.formula_box_mode = False
        if getattr(self, "bleach_protect_mode", False):
            self.bleach_protect_mode = False
            self._sync_bleach_protect_canvas()
            self._off_manual_canvas()
            if self.page_stack.currentIndex() == 0:
                self._rebuild_ops_list()
                self._update_step1_ui()
            self.statusBar().showMessage("已退出漂白保护框选（已框选的保护区域仍保留，点「页面漂白」时生效）")
            return
        self._off_manual_canvas()
        if self.step1_quad_mode:
            self.step1_quad_mode = False
            self.canvas.quad_mode = False
            self.canvas.quad_points = []
            if self.page_stack.currentIndex() == 0:
                self._rebuild_ops_list()
                self._update_step1_ui()
            self.statusBar().showMessage("已取消选点透视矫正")
            return
        if self.page_stack.currentIndex() == 0:
            self.opt_erase = False
            self.step1_cropping = False
            self.canvas.manual_mode = False
            self.canvas.crop_mode = False
            self.canvas.erase_mode = False
            self._rebuild_ops_list()
            self._update_step1_ui()
        self.statusBar().showMessage("已取消当前操作")

    def _toggle_erase(self):
        on = self.btn_erase.isChecked()
        self.canvas.erase_mode = on
        if on:
            self.btn_manual.setChecked(False)
            if hasattr(self, "btn_pure_fig"):
                self.btn_pure_fig.setChecked(False)
            if hasattr(self, "btn_fig_box"):
                self.btn_fig_box.setChecked(False)
            self.pure_figure_mode = False
            self.figure_box_mode = False
            self.canvas.manual_mode = False
            self.canvas.crop_mode = False
            self.formula_box_mode = False
            self.stitch_source = None
            self.link_figure_source = None
        self._apply_erase_brush()
        self.statusBar().showMessage(
            (f"涂抹擦除已开启（{'白色覆盖' if self.erase_white else '智能修复'} · 笔刷{self._ERASE_BRUSH_NAMES[self.erase_brush]}）："
             "在要擦掉的手写 / 残留笔迹上按住拖动（右键退出）") if on else "涂抹擦除已关闭")

    def _toggle_manual(self):
        on = self.btn_manual.isChecked()
        self.formula_box_mode = False
        if hasattr(self, "btn_pure_fig") and on:
            self.btn_pure_fig.setChecked(False)
            self.pure_figure_mode = False
        if hasattr(self, "btn_fig_box") and on:
            self.btn_fig_box.setChecked(False)
            self.figure_box_mode = False
        self.canvas.manual_mode = on
        self.canvas.crop_mode = False
        if on:
            self.btn_erase.setChecked(False)
            self.canvas.erase_mode = False
        else:
            if self.link_figure_source is not None:
                self.link_figure_source = None
            if self.pure_figure_mode:
                self.pure_figure_mode = False
                if hasattr(self, "btn_pure_fig"):
                    self.btn_pure_fig.setChecked(False)
        self.statusBar().showMessage("手动框选已开启：在图上拖拽框选题目（跨列/跨页可框多段后勾选拼合；右键取消）"
                                     if on else "手动框选已关闭")

    def _toggle_pure_figure(self):
        """第②步：纯几何图入题 —— 拖拽框选图形区域，以第 1 步校正后的原图直接入题。"""
        on = self.btn_pure_fig.isChecked()
        self.pure_figure_mode = on
        if on:
            if self._current_image() is None:
                self.btn_pure_fig.setChecked(False)
                self.pure_figure_mode = False
                QMessageBox.information(self, "提示", "请先导入试卷照片并完成第 1 步调整")
                return
            self.formula_box_mode = False
            self.stitch_source = None
            self.link_figure_source = None
            self.btn_erase.setChecked(False)
            self.canvas.erase_mode = False
            if hasattr(self, "btn_fig_box"):
                self.btn_fig_box.setChecked(False)
            self.figure_box_mode = False
            self.btn_manual.setChecked(True)
            self.canvas.manual_mode = True
            self.canvas.crop_mode = False
            self.statusBar().showMessage(
                "纯几何图入题：在图上拖拽框选纯图形区域（如几何图形），松开即以第 1 步校正后的原图直接入题，"
                "无需 OCR 文字；第③步可补充说明（右键取消）")
        else:
            self.canvas.manual_mode = bool(self.btn_manual.isChecked())
            self.statusBar().showMessage("纯几何图入题已关闭")

    def _start_manual_box(self, msg: str):
        self.formula_box_mode = False
        self.figure_box_mode = False
        self.btn_erase.setChecked(False)
        if hasattr(self, "btn_pure_fig"):
            self.btn_pure_fig.setChecked(False)
        if hasattr(self, "btn_fig_box"):
            self.btn_fig_box.setChecked(False)
        self.pure_figure_mode = False
        self.canvas.erase_mode = False
        self.btn_manual.setChecked(True)
        self.canvas.manual_mode = True
        self.canvas.crop_mode = False
        self.statusBar().showMessage(msg)

    def _formula_box_mode(self):
        if self._current_image() is None:
            QMessageBox.information(self, "提示", "请先导入试卷照片")
            return
        self.formula_box_mode = True
        self.stitch_source = None
        self.link_figure_source = None
        self.btn_erase.setChecked(False)
        if hasattr(self, "btn_pure_fig"):
            self.btn_pure_fig.setChecked(False)
        if hasattr(self, "btn_fig_box"):
            self.btn_fig_box.setChecked(False)
        self.pure_figure_mode = False
        self.figure_box_mode = False
        self.canvas.erase_mode = False
        self.btn_manual.setChecked(True)
        self.canvas.manual_mode = True
        self.canvas.crop_mode = False
        self.statusBar().showMessage(f"公式识别模式（引擎：{self.formula.engine_name}）：在图上框选公式区域")

    def _auto_split(self, silent: bool = False) -> bool:
        img = self._current_image()
        if img is None:
            if not silent:
                QMessageBox.information(self, "提示", "请先导入照片并完成第 1 步预处理")
            return False
        if not silent:
            self._busy(True, "正在 OCR 识别题号、判断栏位并分题（PP-OCRv6）…")
        try:
            self.ocr._ensure()
            cols = {"自动检测": 0, "一页一列": 1, "一页两列": 2}[self.col_combo.currentText()]
            if len(self.page_docs) > 1:
                # 同屏多页：逐页 OCR 分题，框内保存页内坐标，显示坐标加上该页在长图中的偏移。
                self._sync_active_page()
                self._composite_pages()
                pages = [(pi, d["image"]) for pi, d in enumerate(self.page_docs)]
            else:
                pages = [(0, img)]
            regs: list[QuestionRegion] = []
            total_lines = 0
            for pi, pimg in pages:
                lines: list[OCRLine] = self.ocr.recognize(pimg)
                # 二次兜底：清理后图像若仍识别出悬浮手写标注/括号内 ×√，直接擦白后重识别
                if lines and pi == 0 and len(pages) == 1 and self.processed is not None and self.processed.image is pimg \
                        and self.settings.get("auto_remove_handwriting", True):
                    rmask, rcnt = residue_handwriting_mask(pimg.shape, lines, img=pimg)
                    if rcnt and np.any(rmask):
                        cleaned = pimg.copy()
                        cleaned[rmask > 0] = 255 if cleaned.ndim == 2 else (255, 255, 255)
                        self.processed.image = cleaned
                        pimg = cleaned
                        self.canvas.set_image(cleaned)
                        lines = self.ocr.recognize(pimg)
                if not lines:
                    continue
                total_lines += len(lines)
                pregs = split_questions(pimg, lines, cols)
                for reg in pregs:
                    reg.formulas = [self.formula.recognize(None, t) for t in detect_formulas(reg.text)]
                pregs = detect_figures(pimg, pregs, lines)
                dy = self._page_offset_for(pi) if len(pages) > 1 else 0
                for r in pregs:
                    r.page_idx = pi
                    r.page_rect = r.rect
                    if dy:
                        r.rect = (r.rect[0], r.rect[1] + dy, r.rect[2], r.rect[3] + dy)
                regs += pregs
            if not total_lines:
                if not silent:
                    QMessageBox.warning(self, "OCR 未就绪",
                                        "未能识别文字。请确认图片清晰，或检查 OCR 模型是否完整。\n"
                                        f"引擎状态：{self.ocr.status}")
                return False
            self._push_undo("智能分题（OCR 识别题号与配图）")
            self.regions = regs
            self.keep_ids = {id(r) for r in regs if r.kind == "question"}
            self.checked_regions.clear()
            self.stitch_source = None
            self.link_figure_source = None
            self.reflow_cache = {}
            self.reflow_current = None
            self._fig_current = None
            self._split_for = self._pipeline_token
            self._off_manual_canvas()
            self._refresh_region_list()
            self._refresh_reflow_list()
            self._refresh_commit_list()
            self._refresh_print_list()
            n_q = sum(1 for r in regs if r.kind == "question")
            n_f = len(regs) - n_q
            self.statusBar().showMessage(
                f"识别完成：{total_lines} 行文字 · 分出 {n_q} 道题" + (f" + {n_f} 张配图" if n_f else "")
                + (f" · 同屏 {len(pages)} 页" if len(pages) > 1 else "")
                + f" · {self.ocr.status} · 右侧勾选要整理的题目后点「下一步：识别排版与配图」")
            return True
        finally:
            if not silent:
                self._busy(False)

    def _next_number(self) -> str:
        nums = []
        for r in self.regions:
            if r.kind == "question":
                try:
                    nums.append(int(re.sub(r"\D", "", r.number) or 0))
                except Exception:
                    pass
        return str((max(nums) if nums else 0) + 1)

    def _set_all_keep(self, on: bool):
        qs = [r for r in self.regions if r.kind == "question"]
        if on:
            self.keep_ids |= {id(r) for r in qs}
        else:
            self.keep_ids -= {id(r) for r in qs}
        self._refresh_region_list()

    def _update_keep_count(self):
        qs = [r for r in self.regions if r.kind == "question"]
        n_keep = sum(1 for r in qs if id(r) in self.keep_ids)
        txt = f"已勾选 {n_keep} / {len(qs)} 道题纳入整理"
        if hasattr(self, "s2_count"):
            self.s2_count.setText(txt)
        if hasattr(self, "btn_s2_next"):
            self.btn_s2_next.setEnabled(n_keep > 0)

    def _select_only(self, reg: QuestionRegion):
        self.checked_regions = {self._idx(reg)} | set(self._figure_indices(reg))
        self._refresh_region_list()

    def _refresh_region_list(self):
        if not hasattr(self, "region_list"):
            return
        qs = [r for r in self.regions if r.kind == "question"]
        badge_map = {id(r): str(i + 1) for i, r in enumerate(qs)}
        boxes = []
        for r in self.regions:
            if r.kind == "figure":
                parent_no = badge_map.get(id(r.bound_to), "?") if r.bound_to is not None else "?"
                badge = f"图{parent_no}"
            else:
                badge = badge_map.get(id(r), "?")
            boxes.append({"rect": self._display_rect(r), "badge": badge, "kind": r.kind,
                          "selected": self._idx(r) in self.checked_regions})
        self.canvas.set_boxes(boxes)

        self.region_list.blockSignals(True)
        self.region_list.clear()
        for i, r in enumerate(self.regions):
            if r.kind == "figure":
                parent_no = badge_map.get(id(r.bound_to), "?") if r.bound_to is not None else "?"
                txt = f"[附图] 绑定第 {parent_no} 题的配图（第③步可点击搜图替换）"
                item = QListWidgetItem(txt)
                item.setFlags(item.flags() & ~Qt.ItemIsUserCheckable)
            else:
                if getattr(r, "image_only", False):
                    preview = (r.text or "纯几何图 · 原图校正后入题").replace("\n", " ")[:30]
                    txt = f"[{badge_map.get(id(r), '?')}] 第 {r.number or '?'} 题 [纯图]  {preview}"
                else:
                    preview = (r.text or "（未识别出文字）").replace("\n", " ")[:30]
                    txt = f"[{badge_map.get(id(r), '?')}] 第 {r.number or '?'} 题  {preview}"
                item = QListWidgetItem(txt)
                item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
                item.setCheckState(Qt.Checked if id(r) in self.keep_ids else Qt.Unchecked)
            item.setData(Qt.UserRole, i)
            self.region_list.addItem(item)
        self.region_list.blockSignals(False)
        self._update_keep_count()

    def _on_region_clicked(self, item: QListWidgetItem):
        idx = item.data(Qt.UserRole)
        if idx is None or idx >= len(self.regions):
            return
        reg = self.regions[idx]
        if reg.kind == "question":
            self.checked_regions = {idx} | set(self._figure_indices(reg))
        elif reg.bound_to is not None:
            pi = self._idx(reg.bound_to)
            self.checked_regions = {idx} | ({pi} if pi >= 0 else set())
        self._refresh_region_list()

    def _on_region_checked(self, item: QListWidgetItem):
        idx = item.data(Qt.UserRole)
        if idx is None or idx >= len(self.regions):
            return
        reg = self.regions[idx]
        if reg.kind != "question":
            QTimer.singleShot(0, self._refresh_region_list)
            return
        if item.checkState() == Qt.Checked:
            self.keep_ids.add(id(reg))
        else:
            self.keep_ids.discard(id(reg))
        # 勾选状态由列表项自带的复选框显示，不必重建列表（避免打断当前点击）
        self._update_keep_count()

    def _on_region_clicked_old(self, item: QListWidgetItem):  # pragma: no cover - 保留兼容占位
        pass

    def _on_box_clicked(self, idx: int):
        if self.stitch_source is not None:
            if idx < 0:
                self.stitch_source = None
                self.statusBar().showMessage("已取消拼合")
                return
            if idx == self.stitch_source:
                return
            if self.regions[idx].kind == "figure":
                self.statusBar().showMessage("拼题请点另一块「题目框」（不是配图框）")
                return
            src = self.stitch_source
            self.stitch_source = None
            self._merge_question_regions([self.regions[src], self.regions[idx]], title="已接上",
                                         note="两块已接成同一道题，可继续处理或点「下一步」去识别排版。")
            return
        if self.link_figure_source is not None:
            src_i = self.link_figure_source
            if 0 <= idx < len(self.regions) and self.regions[idx].kind == "figure" and 0 <= src_i < len(self.regions):
                fig = self.regions[idx]
                self._push_undo("连图：绑定配图到题目")
                fig.bound_to = self.regions[src_i]
                self.link_figure_source = None
                self._off_manual_canvas()
                self._select_only(self.regions[src_i])
                self._refresh_commit_list()
                self.statusBar().showMessage(f"已连图：配图已绑定到第 {self.regions[src_i].number or '?'} 题")
                return
            if idx >= 0:
                self.link_figure_source = idx
                self.statusBar().showMessage("连图中：在图上拖拽框选配图区域（或点已有配图框）")
            return
        if idx < 0 or idx >= len(self.regions):
            if self.checked_regions:
                self.checked_regions.clear()
                self._refresh_region_list()
            return
        reg = self.regions[idx]
        if reg.kind == "figure" and reg.bound_to is not None:
            pi = self._idx(reg.bound_to)
            self.checked_regions = {i for i in (idx, pi) if i >= 0} | set(self._figure_indices(reg.bound_to))
        else:
            self.checked_regions = {idx} | set(self._figure_indices(reg))
        self._refresh_region_list()

    def _on_box_plus(self, idx: int, global_pos):
        if idx < 0 or idx >= len(self.regions):
            return
        reg = self.regions[idx]
        menu = QMenu(self)
        act_box = menu.addAction("定框 / 补框（拖拽框选新题目区域）")
        act_link = menu.addAction("连图（框选/指定配图并绑定到本题）")
        act_figbox = menu.addAction("框选为附图（本题绑定一块自定义附图区域）")
        act_stitch = menu.addAction("拼题（再点另一块题目，把跨栏/跨页接上）")
        act_pure = menu.addAction("纯几何图入题（原图校正后直接入题）" if reg.kind == "figure"
                                  else "设为纯几何图题（清空文字，以原图入题）")
        menu.addSeparator()
        act_del = menu.addAction("删除配图" if reg.kind == "figure" else "删除此题")
        act_cancel = menu.addAction("取消拼合") if self.stitch_source is not None else None
        chosen = menu.exec(global_pos)
        if chosen is None:
            return
        if chosen == act_box:
            self._start_manual_box("定框：在图上拖拽框选补充题目区域（框完自动 OCR 识别）")
        elif chosen == act_link:
            src_i = idx if reg.kind == "question" else self._idx(reg.bound_to)
            if src_i < 0:
                QMessageBox.information(self, "提示", "请先选中一道题目，再使用「连图」")
                return
            self.link_figure_source = src_i
            self._start_manual_box(
                f"连图中：拖拽框选配图区域，或点已有配图框 → 绑定到第 {self.regions[src_i].number or '?'} 题")
        elif chosen == act_figbox:
            self.checked_regions = {idx} | set(self._figure_indices(self.regions[idx]))
            self.btn_fig_box.setChecked(True)
            self._toggle_figure_box()
        elif chosen == act_stitch:
            if reg.kind != "question":
                QMessageBox.information(self, "提示", "配图不能单独拼题，请点题目框上的 ＋ 选择「拼题」")
                return
            self.stitch_source = idx
            self._off_manual_canvas()
            self._select_only(reg)
            self.statusBar().showMessage(
                f"拼合中：再点另一块题目即可「已接上」（当前：第 {reg.number or '?'} 题；右键取消）")
        elif chosen == act_pure:
            self._promote_to_pure_figure(idx)
        elif chosen == act_del:
            self._delete_region(idx)
        elif act_cancel is not None and chosen == act_cancel:
            self._cancel_modes()

    def _delete_region(self, idx: int):
        if idx < 0 or idx >= len(self.regions):
            return
        self._push_undo("删除题目/配图")
        reg = self.regions[idx]
        targets = {id(reg)} | {id(self.regions[j]) for j in self._figure_indices(reg)}
        self.regions = [r for r in self.regions if id(r) not in targets]
        self.keep_ids -= targets
        self.checked_regions.clear()
        self.stitch_source = None
        self.link_figure_source = None
        self._off_manual_canvas()
        self._refresh_region_list()
        self._refresh_reflow_list()
        self._refresh_commit_list()
        self._refresh_print_list()
        self.statusBar().showMessage("已删除所选题目 / 配图（可撤销）")

    def _remove_selected_regions(self):
        if not self.checked_regions:
            QMessageBox.information(self, "提示", "请先点击题框或勾选要删除的题目")
            return
        if QMessageBox.question(self, "确认删除", f"删除选中的 {len(self.checked_regions)} 个框（连同其绑定配图）？") != QMessageBox.Yes:
            return
        target_ids = set()
        for i in sorted(self.checked_regions):
            if i >= len(self.regions):
                continue
            r = self.regions[i]
            target_ids.add(id(r))
            if r.kind == "question":
                target_ids.update(id(self.regions[j]) for j in self._figure_indices(r))
        self._push_undo("删除选中的题目/配图")
        self.regions = [r for r in self.regions if id(r) not in target_ids]
        self.keep_ids -= target_ids
        self.checked_regions.clear()
        self.stitch_source = None
        self.link_figure_source = None
        self._off_manual_canvas()
        self._refresh_region_list()
        self._refresh_reflow_list()
        self._refresh_commit_list()
        self._refresh_print_list()
        self.statusBar().showMessage("已删除选中题框（可撤销）")

    def _on_box_drawn(self, rect):
        page = self.page_stack.currentIndex()
        if page == 0:
            if self.bleach_protect_mode:
                self._add_bleach_protect_rect(rect)
            else:
                self._on_step1_crop_drawn(rect)
            return
        if page != 1:
            return
        img = self._current_image()
        if img is None:
            return
        rect = tuple(int(v) for v in rect)
        pi, local_rect = self._map_box_to_page(rect)
        page_img = self._region_page_image(pi)
        if page_img is None:
            return
        dy = self._page_offset_for(pi) if len(self.page_docs) > 1 else 0
        disp_rect = (local_rect[0], local_rect[1] + dy, local_rect[2], local_rect[3] + dy)
        if self.pure_figure_mode:
            self._add_pure_figure_region(local_rect, page_idx=pi)
            return
        if self.figure_box_mode:
            self._add_drawn_figure(local_rect, disp_rect, pi)
            return
        if self.formula_box_mode:
            self._busy(True, "正在调用公式工具生成 LaTeX…")
            try:
                crop = crop_rect(page_img, local_rect)
                ocr_text = "\n".join(l.text for l in self.ocr.recognize(crop))
                latex = self.formula.recognize(crop, ocr_text)
                target = None
                for i in sorted(self.checked_regions):
                    if 0 <= i < len(self.regions) and self.regions[i].kind == "question":
                        target = self.regions[i]
                        break
                if target is None:
                    qs = [r for r in self.regions if r.kind == "question"]
                    target = qs[-1] if qs else None
                if target is not None:
                    self._push_undo("框选公式转 LaTeX")
                    target.formulas.append(latex)
                    self._refresh_region_list()
                    self._refresh_print_list()
                    self._schedule_reflow_preview()
                QMessageBox.information(self, "公式识别",
                                        f"识别结果：{latex or '（未识别到公式）'}\n\n"
                                        f"引擎：{self.formula.engine_name}\nOCR 原文：{ocr_text[:100]}\n\n"
                                        + ("已附加到所选题目，并同步到打印版。" if target else "当前还没有题目框，公式未保存。"))
            finally:
                self._busy(False)
                self.formula_box_mode = False
                self._off_manual_canvas()
            return

        if self.link_figure_source is not None:
            src_i = self.link_figure_source
            if 0 <= src_i < len(self.regions):
                q = self.regions[src_i]
                self._push_undo("连图：新框选配图绑定到题目")
                fig = QuestionRegion(number="", rect=disp_rect, text="", kind="figure",
                                     bound_to=q, page_idx=pi, page_rect=local_rect)
                self.regions.append(fig)
                self.link_figure_source = None
                self._off_manual_canvas()
                self.checked_regions = {self._idx(q), self._idx(fig)} | set(self._figure_indices(q))
                self._refresh_region_list()
                self._refresh_commit_list()
                self.statusBar().showMessage(f"已连图：配图已绑定到第 {q.number or '?'} 题")
            else:
                self.link_figure_source = None
            return

        # 手动框选一道新题
        self._busy(True, "正在 OCR 识别框选区域…")
        try:
            lines = self.ocr.recognize(crop_rect(page_img, local_rect))
            text = "\n".join(l.text for l in lines)
            formulas = [self.formula.recognize(None, t) for t in detect_formulas(text)] if text else []
            num = None
            if text:
                m = re.match(r"^\s*(?:第\s*)?(\d{1,2})\s*[.、．)）]", text) or re.match(r"^\s*[（(]\s*(\d{1,2})\s*[)）]", text)
                if m:
                    num = m.group(1)
            reg = QuestionRegion(number=num or self._next_number(), rect=disp_rect, text=text,
                                 lines=lines, formulas=formulas, page_idx=pi, page_rect=local_rect)
        finally:
            self._busy(False)
        self._push_undo("手动框选题目")
        self.regions.append(reg)
        self.keep_ids.add(id(reg))
        self._off_manual_canvas()
        self._select_only(reg)
        self._refresh_reflow_list()
        self._refresh_commit_list()
        self._refresh_print_list()
        self.statusBar().showMessage(f"已手动框选第 {reg.number} 题，识别 {len(reg.lines)} 行文字并纳入整理（可撤销）")

    def _new_pure_figure_region(self, rect: tuple[int, int, int, int],
                                page_idx: int = 0, display_rect=None) -> QuestionRegion:
        """纯几何图题：不做 OCR 文字，第③步 / 打印 / 入库均以校正后的原图作为题面。"""
        return QuestionRegion(number=self._next_number(), rect=display_rect or rect, text="", lines=[], formulas=[],
                              image_only=True, page_idx=page_idx, page_rect=rect)

    def _add_pure_figure_region(self, rect, page_idx: int = 0):
        x1, y1, x2, y2 = [int(v) for v in rect]
        if x2 - x1 < 24 or y2 - y1 < 24:
            self.statusBar().showMessage("纯几何图区域太小（至少 24×24 像素），请重新拖拽框选")
            return
        self._push_undo("纯几何图入题（原图校正后）")
        dy = self._page_offset_for(page_idx) if len(self.page_docs) > 1 else 0
        reg = self._new_pure_figure_region((x1, y1, x2, y2), page_idx=page_idx,
                                           display_rect=(x1, y1 + dy, x2, y2 + dy))
        self.regions.append(reg)
        self.keep_ids.add(id(reg))
        self._off_manual_canvas()
        self._select_only(reg)
        self._refresh_reflow_list()
        self._refresh_commit_list()
        self._refresh_print_list()
        self.statusBar().showMessage(
            f"已添加第 {reg.number} 题（纯几何图）：以第 1 步校正后的原图直接入题，第③步可补充说明；"
            "打印 / 入库均使用校正后的原图（可撤销）")

    def _promote_to_pure_figure(self, idx: int):
        """把已有配图或题目转为纯几何图题（以校正后的原图直接入题）。"""
        if idx < 0 or idx >= len(self.regions):
            return
        reg = self.regions[idx]
        if reg.kind == "figure":
            self._push_undo("纯几何图入题（原图校正后）")
            new = self._new_pure_figure_region(tuple(int(v) for v in reg.rect))
            pos = self.regions.index(reg)
            for r in self.regions:
                if r.kind == "figure" and r is not reg and r.bound_to is reg:
                    r.bound_to = new
            self.regions[pos] = new
            self.keep_ids.add(id(new))
            self._off_manual_canvas()
            self._select_only(new)
            self._refresh_reflow_list()
            self._refresh_commit_list()
            self._refresh_print_list()
            self.statusBar().showMessage(
                f"已将配图转为第 {new.number} 题（纯几何图）：以校正后的原图直接入题（可撤销）")
            return
        self._push_undo("设为纯几何图题")
        reg.image_only = True
        reg.text = ""
        reg.lines = []
        reg.formulas = []
        self.reflow_cache.pop(id(reg), None)
        self._refresh_region_list()
        self._refresh_reflow_list()
        self._refresh_commit_list()
        self._refresh_print_list()
        self.statusBar().showMessage(
            f"已将第 {reg.number or '?'} 题设为纯几何图题：清空识别文字，以校正后的原图作为题面（可撤销）")

    def _merge_question_regions(self, qs: list[QuestionRegion], title: str = "拼合完成", note: str = ""):
        """把多块题目区域按阅读顺序拼成一道题（跨栏/跨页），并迁移绑定配图。"""
        uniq = []
        for q in qs:
            if q is not None and q.kind == "question" and self._idx(q) >= 0 and all(q is not u for u in uniq):
                uniq.append(q)
        if len(uniq) < 2:
            QMessageBox.information(self, "提示", "需要至少两块题目区域才能拼合")
            return
        def order_key(r: QuestionRegion):
            pidx = getattr(r, "page_idx", 0)
            pimg = self._region_page_image(pidx)
            w = pimg.shape[1] if pimg is not None else 1
            x1, y1, x2, y2 = self._region_bounds(r)
            col = 0 if (x1 + x2) / 2 < w / 2 else 1
            return (pidx, col if abs((x1 + x2) / 2 - w / 2) > w * 0.12 else 0, y1, x1)

        uniq.sort(key=order_key)
        figs_of = []
        for q in uniq:
            figs_of += [self.regions[j] for j in self._figure_indices(q)]
        merged_text = uniq[0].text.strip()
        for q in uniq[1:]:
            t = q.text.strip()
            if not t:
                continue
            if merged_text.endswith(("（", "(", "向", "到", "是", "在", "为", "的")) or t.startswith(("）", ")", "，", "。", "、", "；")):
                merged_text += t
            else:
                merged_text = (merged_text + "\n" + t) if merged_text else t
        rects = [self._display_rect(q) for q in uniq]
        ux1, uy1 = min(r[0] for r in rects), min(r[1] for r in rects)
        ux2, uy2 = max(r[2] for r in rects), max(r[3] for r in rects)
        # 跨页 / 跨栏拼合：把每块题面原图按页序上下拼接，供第③步原题展示、纯图题与打印使用。
        crops = [c for q in uniq if (c := self._region_crop(q)) is not None and getattr(c, "size", 0) > 0]
        stitched = None
        if len(crops) > 1:
            try:
                bgr = [cv2.cvtColor(c, cv2.COLOR_GRAY2BGR) if c.ndim == 2 else c for c in crops]
                mw = max(c.shape[1] for c in bgr)
                gap = 12
                aligned = []
                for c in bgr:
                    band = np.full((c.shape[0], mw, 3), 255, dtype=np.uint8)
                    band[:, 0:c.shape[1]] = c
                    aligned.append(band)
                parts = []
                for k, band in enumerate(aligned):
                    if k:
                        parts.append(np.full((gap, mw, 3), 255, dtype=np.uint8))
                    parts.append(band)
                stitched = np.vstack(parts)
            except Exception:
                stitched = None
        merged = QuestionRegion(
            number=uniq[0].number or next((q.number for q in uniq if q.number), "") or self._next_number(),
            rect=(ux1, uy1, ux2, uy2), text=merged_text,
            lines=[ln for q in uniq for ln in q.lines],
            formulas=[f for q in uniq for f in q.formulas],
            saved_id=uniq[0].saved_id,
            image_only=any(getattr(q, "image_only", False) for q in uniq),
            page_idx=getattr(uniq[0], "page_idx", 0),
            page_rect=None,
            merged_image=stitched,
        )
        self._push_undo("拼合题目")
        was_kept = any(id(q) in self.keep_ids for q in uniq)
        old_ids = {id(q) for q in uniq}
        new_regions: list[QuestionRegion] = []
        inserted = False
        for r in self.regions:
            if id(r) in old_ids:
                if not inserted:
                    new_regions.append(merged)
                    inserted = True
                continue
            new_regions.append(r)
        for fig in figs_of:
            fig.bound_to = merged
        self.regions = new_regions
        self.keep_ids -= old_ids
        if was_kept:
            self.keep_ids.add(id(merged))
        self._off_manual_canvas()
        self.stitch_source = None
        self.link_figure_source = None
        self.reflow_cache = {}
        self.checked_regions = {self._idx(merged)} | set(self._figure_indices(merged))
        self._refresh_region_list()
        self._refresh_reflow_list()
        self._refresh_commit_list()
        self._refresh_print_list()
        self._schedule_reflow_preview()
        if not self._selftest:
            QMessageBox.information(self, title, (note or f"已把 {len(uniq)} 块区域拼成 1 道题。")
                                    + " 第③步的排好版文字会同步更新。")

    def _merge_selected(self):
        qs = [self.regions[i] for i in sorted(self.checked_regions)
              if 0 <= i < len(self.regions) and self.regions[i].kind == "question"]
        if len(qs) < 2:
            QMessageBox.information(self, "提示",
                                    "请先勾选至少 2 个题目框；或直接点题框上的 ＋ 选择「拼题」，再点另一块题目。")
            return
        self._merge_question_regions(qs, title="拼合完成",
                                     note=f"已将 {len(qs)} 块区域拼合成 1 道完整题目。")

    def _cross_page_merge(self):
        """第②步：把勾选的不同页 / 不同块题目按页序拼成一道完整题目。"""
        qs = [self.regions[i] for i in sorted(self.checked_regions)
              if 0 <= i < len(self.regions) and self.regions[i].kind == "question"]
        if len(qs) < 2:
            QMessageBox.information(self, "提示",
                                    "请先勾选至少 2 个题目块（可分别在不同页上框选同一道题的前后部分），再点「跨页拼合」。")
            return
        pages = sorted({getattr(q, "page_idx", 0) + 1 for q in qs})
        note = (f"已将 {len(qs)} 块区域（第 {'、'.join(str(p) for p in pages)} 页）按页序拼合成 1 道完整题目；"
                "题干文字与题面原图均已合并。")
        self._merge_question_regions(qs, title="跨页拼合完成", note=note)

    def _find_target_question_for_figure(self) -> QuestionRegion | None:
        qs = [r for r in self.regions if r.kind == "question"]
        if not qs:
            return None
        for i in sorted(self.checked_regions):
            if 0 <= i < len(self.regions) and self.regions[i].kind == "question":
                return self.regions[i]
        return qs[-1]

    def _toggle_figure_box(self):
        """第②步：自定义框选一块区域直接作为附图（不 OCR），绑定到当前选中的题目。"""
        on = bool(self.btn_fig_box.isChecked())
        self.figure_box_mode = on
        if on:
            if self._current_image() is None:
                self.btn_fig_box.setChecked(False)
                self.figure_box_mode = False
                QMessageBox.information(self, "提示", "请先导入试卷照片并完成第 1 步调整")
                return
            self.formula_box_mode = False
            self.stitch_source = None
            self.link_figure_source = None
            self.btn_erase.setChecked(False)
            self.canvas.erase_mode = False
            if hasattr(self, "btn_pure_fig"):
                self.btn_pure_fig.setChecked(False)
            self.pure_figure_mode = False
            self.btn_manual.setChecked(True)
            self.canvas.manual_mode = True
            self.canvas.crop_mode = False
            target = self._find_target_question_for_figure()
            self.statusBar().showMessage(
                "框选为附图：在图上拖拽框选要作为附图的区域（不 OCR）"
                + (f" → 绑定到第 {target.number or '?'} 题" if target else "（当前无题目，请先框选题目）")
                + "；右键取消")
        else:
            self.canvas.manual_mode = bool(self.btn_manual.isChecked())
            self.statusBar().showMessage("框选为附图已关闭")

    def _add_drawn_figure(self, local_rect: tuple[int, int, int, int],
                          disp_rect: tuple[int, int, int, int], page_idx: int):
        x1, y1, x2, y2 = local_rect
        if x2 - x1 < 16 or y2 - y1 < 16:
            self.statusBar().showMessage("附图区域太小（至少 16×16 像素），请重新拖拽框选")
            return
        target = self._find_target_question_for_figure()
        if target is None:
            QMessageBox.information(self, "提示", "请先框选 / 勾选一道题目，再框选附图绑定到该题")
            return
        self._push_undo("框选为附图")
        fig = QuestionRegion(number="", rect=disp_rect, text="", kind="figure",
                             bound_to=target, page_idx=page_idx, page_rect=local_rect)
        self.regions.append(fig)
        self.figure_box_mode = False
        if hasattr(self, "btn_fig_box"):
            self.btn_fig_box.setChecked(False)
        self.canvas.manual_mode = False
        self.checked_regions = {self._idx(target), self._idx(fig)} | set(self._figure_indices(target))
        self._refresh_region_list()
        self._refresh_commit_list()
        self._refresh_print_list()
        self.statusBar().showMessage(f"已自定义框选附图并绑定到第 {target.number or '?'} 题（第③步可选用/搜图替换，可撤销）")

    # =====================================================================
    # 第 3 步：识别排版（重排稿编辑）与所选配图
    # =====================================================================
    def _reflow_options(self) -> ReflowOptions:
        return ReflowOptions(**{k: cb.isChecked() for k, cb in self.rf_opts.items()})

    def _set_reflow_edit(self, text: str):
        self._reflow_loading = True
        try:
            self.reflow_edit.setPlainText(text or "")
        finally:
            self._reflow_loading = False

    def _reflow_effective_text(self, reg: QuestionRegion) -> str:
        """该题当前生效的“排好版”文本：优先取编辑稿（未应用也生效），否则按规则自动重排。

        纯几何图题（image_only）不做文字重排：生效文字即其补充说明（可为空），题面使用原图。
        """
        if getattr(reg, "image_only", False):
            txt = self.reflow_cache.get(id(reg))
            if txt is None:
                txt = reg.text or ""
                self.reflow_cache[id(reg)] = txt
            return (txt or "").strip()
        if not (reg.text or "").strip():
            return ""
        txt = self.reflow_cache.get(id(reg))
        if txt is None:
            txt = reflow_text(reg.text or "", reg.number, self._reflow_options())
            self.reflow_cache[id(reg)] = txt
        return (txt or "").strip()

    def _refresh_reflow_list(self, prefer: QuestionRegion | None = None):
        if not hasattr(self, "reflow_list"):
            return
        qs = self._chosen_questions()
        alive = {id(r) for r in qs}
        self.reflow_cache = {k: v for k, v in self.reflow_cache.items() if k in alive}
        cur = prefer if prefer is not None else self.reflow_current
        self.reflow_list.blockSignals(True)
        self.reflow_list.clear()
        sel = -1
        for i, reg in enumerate(qs):
            txt = self.reflow_cache.get(id(reg))
            if txt is None:
                if getattr(reg, "image_only", False):
                    txt = reg.text or ""
                    self.reflow_cache[id(reg)] = txt
                else:
                    txt = reflow_text(reg.text or "", reg.number, self._reflow_options())
                    if reg.text:
                        self.reflow_cache[id(reg)] = txt
            item = QListWidgetItem(self._reflow_item_text(reg, i))
            item.setData(Qt.UserRole, reg)
            self.reflow_list.addItem(item)
            if reg is cur:
                sel = i
        self.reflow_list.blockSignals(False)
        if sel >= 0:
            self.reflow_list.setCurrentRow(sel)
        elif qs:
            self.reflow_list.setCurrentRow(0)
        else:
            self.reflow_current = None
            self._set_reflow_edit("")
            self.reflow_info.setText("")
            self.reflow_preview.setPixmap(QPixmap())
            self.reflow_preview.setText("还没有纳入整理的题目：请回到第②步勾选题目")
            self.reflow_preview.resize(340, 120)
            self._refresh_figure_list()
        self._schedule_reflow_preview()

    def _on_reflow_selected(self, row: int):
        if row < 0 or row >= self.reflow_list.count():
            return
        reg = self.reflow_list.item(row).data(Qt.UserRole)
        if reg is None or self._idx(reg) < 0 or reg.kind != "question":
            return
        self.reflow_current = reg
        key = id(reg)
        txt = self.reflow_cache.get(key)
        if getattr(reg, "image_only", False):
            if txt is None:
                txt = reg.text or ""
                self.reflow_cache[key] = txt
            self.reflow_edit.setPlaceholderText(
                "纯几何图题：以第 1 步校正后的原图直接入题；这里可补充说明文字（选填，会排在原图上方）")
        else:
            if txt is None:
                txt = reflow_text(reg.text or "", reg.number, self._reflow_options())
                self.reflow_cache[key] = txt
            self.reflow_edit.setPlaceholderText("识别并重新排版后的题面会显示在这里；每段一行，可直接逐行修改。")
        self._set_reflow_edit(txt)
        self._rescale_reflow_preview()
        self._refresh_figure_list()
        self._update_reflow_info(reg)
        self._schedule_reflow_preview()
        self._schedule_question_search()

    def _rescale_reflow_preview(self):
        """按原题画面框的当前视口宽度重新缩放当前题的原题图片（拖动框体高度 / 切换题目 / 调整窗口后调用）。"""
        reg = self.reflow_current
        img = self._current_image()
        if reg is None or img is None or self._idx(reg) < 0 or self.reflow_preview is None:
            return
        try:
            crop = crop_rect(img, reg.rect)
            if crop is not None and getattr(crop, "size", 0):
                pm = qpixmap(crop)
                if pm.isNull():
                    return
                vw = self.reflow_scroll.viewport().width()
                vh = self.reflow_scroll.viewport().height()
                # 先按框体宽度适配（小图可放大，最多 2.5 倍，避免模糊巨字；大图缩小并滚动查看）
                scale = min(max(320, (vw if vw > 50 else 620) - 16) / max(1, pm.width()), 2.5)
                # 框体被拖高后：若图片能完整放进框内，再按高度等比放大，方便观察原题文字
                if vh > 80:
                    hscale = (vh - 12) / max(1, pm.height())
                    if hscale > 1.0:
                        scale = min(scale, hscale, 2.5)
                width = max(160, int(pm.width() * max(scale, 0.05)))
                scaled = pm.scaledToWidth(width, Qt.SmoothTransformation)
                self.reflow_preview.setPixmap(scaled)
                self.reflow_preview.resize(scaled.size())
                self.reflow_preview.setText("")
            else:
                self.reflow_preview.setPixmap(QPixmap())
                self.reflow_preview.setText("（无原题图片）")
                self.reflow_preview.resize(340, 120)
        except Exception:
            pass

    def _resize_reflow_view(self, delta: int):
        """用按钮微调原题画面框体高度（正数放大、负数缩小），也可以直接拖动分隔条。"""
        sp = getattr(self, "reflow_vsplit", None)
        if sp is None:
            return
        sizes = sp.sizes()
        if len(sizes) != 2:
            return
        total = sum(sizes)
        top = max(120, min(int(sizes[0]) + int(delta), max(140, total - 200)))
        sp.setSizes([top, max(140, total - top)])
        self._rescale_reflow_preview()

    def _update_reflow_info(self, reg: QuestionRegion):
        src = (reg.text or "").strip()
        new = self.reflow_edit.toPlainText().strip()
        if getattr(reg, "image_only", False):
            crop = self._region_crop(reg)
            dims = f"{crop.shape[1]}×{crop.shape[0]}" if crop is not None and getattr(crop, "size", 0) else "—"
            self.reflow_info.setText(
                f"第 {reg.number or '?'} 题 · 纯几何图题（原图 {dims}，已按第 1 步校正结果入题）· "
                f"补充说明 {len(new)} 字（可留空，点「应用到文字」保存）")
            return
        self.reflow_info.setText(
            f"第 {reg.number or '?'} 题 · 原 OCR {len(src.splitlines())} 行/{len(src)} 字 → "
            f"重排版 {len(new.splitlines())} 行/{len(new)} 字 · 改完点「应用到文字」写回；未应用也会实时进入右侧预览")

    def _on_reflow_text_changed(self):
        if self._reflow_loading or self.reflow_current is None:
            return
        self.reflow_cache[id(self.reflow_current)] = self.reflow_edit.toPlainText()
        self._update_reflow_info(self.reflow_current)
        self._schedule_reflow_preview()

    def _reflow_auto_current(self):
        reg = self.reflow_current
        if reg is None or self._idx(reg) < 0:
            QMessageBox.information(self, "提示", "请先导入并识别题目")
            return
        if getattr(reg, "image_only", False) and not (reg.text or "").strip():
            self.statusBar().showMessage(
                f"第 {reg.number or '?'} 题是纯几何图题：以校正后的原图直接入题，无需文字重排；可在下方补充说明文字")
            return
        if not (reg.text or "").strip():
            QMessageBox.information(self, "提示", "这道题还没有识别文字，可直接在下方输入题面后再重排")
            return
        new = reflow_text(reg.text or "", reg.number, self._reflow_options())
        self.reflow_cache[id(reg)] = new
        self._set_reflow_edit(new)
        self._update_reflow_info(reg)
        self.statusBar().showMessage(
            f"已重新排版第 {reg.number or '?'} 题：{len((reg.text or '').splitlines())} 行 → {len(new.splitlines())} 行"
            "（尚未写回，点「应用到文字」生效）")
        self._schedule_reflow_preview()
        self._schedule_question_search(400)

    def _reflow_auto_all(self):
        qs = self._chosen_questions()
        if not qs:
            QMessageBox.information(self, "提示", "还没有纳入整理的题目，请先在第②步智能分题并勾选题目")
            return
        n = 0
        for reg in qs:
            if (reg.text or "").strip():
                self.reflow_cache[id(reg)] = reflow_text(reg.text or "", reg.number, self._reflow_options())
                n += 1
        self._refresh_reflow_list(prefer=self.reflow_current)
        self.statusBar().showMessage(f"已为 {n} 道题重新生成排版稿；逐题核对后点「应用到文字」或「应用并下一题」")
        self._schedule_question_search(400)

    def _reflow_options_changed(self):
        self.reflow_cache = {}
        for k, cb in self.rf_opts.items():
            self.settings[f"reflow_{k}"] = cb.isChecked()
        try:
            save_settings({f"reflow_{k}": cb.isChecked() for k, cb in self.rf_opts.items()})
        except Exception:
            pass
        cur = self.reflow_current
        self._refresh_reflow_list(prefer=cur)
        self._schedule_reflow_preview()

    @staticmethod
    def _reflow_item_text(reg: QuestionRegion, i: int) -> str:
        """第 3 步左侧题目列表的短标题（限宽，避免出现横向滚动条）。"""
        lines = (reg.text or "").strip().splitlines()
        if getattr(reg, "image_only", False):
            return f"第{reg.number or i + 1}题 [纯几何图]" + (f" {lines[0][:8]}" if lines else " 原图入题")
        head = lines[0] if lines else "（未识别到文字，可直接补录）"
        return f"第{reg.number or i + 1}题 {head[:9]}"

    def _sync_region_text(self, reg: QuestionRegion):
        for i in range(self.reflow_list.count()):
            it = self.reflow_list.item(i)
            if it.data(Qt.UserRole) is reg:
                self.reflow_list.blockSignals(True)
                it.setText(self._reflow_item_text(reg, i))
                self.reflow_list.blockSignals(False)
                break
        self._refresh_region_list()
        self._refresh_commit_list()
        self._refresh_print_list()
        self._schedule_reflow_preview()

    def _reflow_apply(self, silent: bool = False, advance: bool = False) -> bool:
        reg = self.reflow_current
        if reg is None or self._idx(reg) < 0:
            if not silent:
                QMessageBox.information(self, "提示", "请先选择一道题")
            return False
        new = self.reflow_edit.toPlainText().strip()
        changed = new != (reg.text or "").strip()
        if changed:
            self._push_undo(f"应用第 {reg.number or '?'} 题重排文字")
            reg.text = new
            self.reflow_cache[id(reg)] = new
            self._sync_region_text(reg)
            self._schedule_question_search(300)
        self._schedule_reflow_preview()
        if advance:
            row = self.reflow_list.currentRow()
            if row + 1 < self.reflow_list.count():
                self.reflow_list.setCurrentRow(row + 1)
            self.statusBar().showMessage(f"第 {reg.number or '?'} 题的重排文字已写回题目，继续下一题")
            return changed
        if not silent:
            self.statusBar().showMessage(
                f"已把第 {reg.number or '?'} 题的重排文字写回题目并同步打印版" if changed else "文字没有变化")
        return changed

    def _insert_reflow(self, s: str):
        self.reflow_edit.textCursor().insertText(s)
        self.reflow_edit.setFocus()

    def _reflow_delete_line(self):
        cur = self.reflow_edit.textCursor()
        lines = self.reflow_edit.toPlainText().split("\n")
        idx = cur.blockNumber()
        if 0 <= idx < len(lines) and len(lines) > 1:
            del lines[idx]
            self.reflow_edit.setPlainText("\n".join(lines))
            c = self.reflow_edit.textCursor()
            c.setPosition(min(len(self.reflow_edit.toPlainText()), sum(len(l) + 1 for l in lines[:idx])))
            self.reflow_edit.setTextCursor(c)

    def _reflow_merge_prev(self):
        cur = self.reflow_edit.textCursor()
        lines = self.reflow_edit.toPlainText().split("\n")
        idx = cur.blockNumber()
        if 0 < idx < len(lines):
            lines[idx - 1] = lines[idx - 1].rstrip() + lines[idx].lstrip()
            del lines[idx]
            self.reflow_edit.setPlainText("\n".join(lines))

    def _reflow_new_line(self):
        self.reflow_edit.textCursor().insertText("\n")
        self.reflow_edit.setFocus()

    def _apply_all_reflow(self, silent: bool = True) -> int:
        """把重排稿写回各题 reg.text（导出 / 入库 / 预览前调用），返回变更题数。"""
        changed = 0
        for reg in self._chosen_questions():
            if not (reg.text or "").strip():
                continue
            old = (reg.text or "").strip()
            new = self._reflow_effective_text(reg)
            if new and new != old:
                reg.text = new
                changed += 1
        if changed:
            self.reflow_list.blockSignals(True)
            for i in range(self.reflow_list.count()):
                it = self.reflow_list.item(i)
                reg = it.data(Qt.UserRole)
                if reg is not None:
                    it.setText(self._reflow_item_text(reg, i))
            self.reflow_list.blockSignals(False)
            self._refresh_region_list()
            self._refresh_commit_list()
            self._refresh_print_list()
            self._schedule_reflow_preview()
            if not silent:
                self.statusBar().showMessage(f"已把 {changed} 道题的重排文字写回题目与打印版")
        return changed

    # ---------- 配图列表（点击配图选择搜图） ----------
    def _region_bounds(self, reg: QuestionRegion) -> tuple[int, int, int, int]:
        return getattr(reg, "page_rect", None) or reg.rect

    def _figure_crop(self, fig: QuestionRegion):
        """取一张绑定配图的图像（搜图替换过则用替换后的清晰图；支持同屏多页页内坐标）。"""
        sp = getattr(fig, "_search_image", None)
        if sp is not None:
            return sp
        img = self._region_page_image(getattr(fig, "page_idx", 0))
        if img is None:
            return None
        try:
            return crop_rect(img, self._region_bounds(fig))
        except Exception:
            return None

    def _figure_paths_for(self, reg: QuestionRegion) -> list[str]:
        """本题所选（已绑定且未删除）的附图，保存到 fig_cache 并返回路径列表（供预览/打印/入库）。"""
        paths: list[str] = []
        for j in self._figure_indices(reg):
            crop = self._figure_crop(self.regions[j])
            if crop is None or getattr(crop, "size", 0) == 0:
                continue
            try:
                key = hashlib.md5(crop.tobytes()).hexdigest()[:14]
            except Exception:
                key = f"{id(crop):x}"
            d = images_dir() / "fig_cache"
            try:
                d.mkdir(parents=True, exist_ok=True)
                fp = d / f"fig_{key}.png"
                if not fp.exists():
                    save_image(crop, str(fp))
                if fp.exists():
                    paths.append(str(fp))
            except Exception:
                continue
        return paths

    def _region_crop(self, reg: QuestionRegion) -> np.ndarray | None:
        """当前题的原题图片（跨页拼合题优先用合并图；否则按所属页局部坐标裁切）。"""
        merged = getattr(reg, "merged_image", None)
        if merged is not None and getattr(merged, "size", 0) > 0:
            return merged
        img = self._region_page_image(getattr(reg, "page_idx", 0))
        if img is None:
            return None
        try:
            return crop_rect(img, self._region_bounds(reg))
        except Exception:
            return None

    def _region_image_path(self, reg: QuestionRegion) -> str:
        """把本题区域截图（第 1 步校正后的原图区域）存到 fig_cache 并返回路径（纯几何图题作题面用）。"""
        crop = self._region_crop(reg)
        if crop is None or getattr(crop, "size", 0) == 0:
            return ""
        try:
            key = hashlib.md5(crop.tobytes()).hexdigest()[:14]
        except Exception:
            key = f"{id(crop):x}"
        d = images_dir() / "fig_cache"
        try:
            d.mkdir(parents=True, exist_ok=True)
            fp = d / f"q_{key}.png"
            if not fp.exists():
                save_image(crop, str(fp))
            return str(fp) if fp.exists() else ""
        except Exception:
            return ""

    def _refresh_figure_list(self):
        if not hasattr(self, "fig_list"):
            return
        reg = self.reflow_current if (self.reflow_current is not None and self._idx(self.reflow_current) >= 0) else None
        self.fig_list.blockSignals(True)
        self.fig_list.clear()
        self._fig_current = None
        n = 0
        if reg is not None:
            for j in self._figure_indices(reg):
                fig = self.regions[j]
                crop = self._figure_crop(fig)
                icon = QIcon()
                if crop is not None and getattr(crop, "size", 0):
                    icon = QIcon(qpixmap(crop).scaled(112, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                it = QListWidgetItem(icon, f"配图{n + 1}")
                it.setData(Qt.UserRole, fig)
                src = getattr(fig, "_image_source", "")
                it.setToolTip(("来源：" + src + " · ") if src else ""
                              + "点击配图可选择：以图搜图（全网）/ 按题干搜学习网站 / 删除配图")
                self.fig_list.addItem(it)
                n += 1
        self.fig_list.blockSignals(False)
        self._fig_current = None
        if reg is not None and n:
            self.fig_list.setCurrentRow(0)
        self._update_fig_buttons()
        if reg is None:
            self.fig_hint.setText("所选配图")
        elif n:
            self.fig_hint.setText(f"配图 {n} 张（点击可搜图）")
        else:
            self.fig_hint.setText("所选配图：暂无（可点右侧按钮搜图添加）")

    def _on_fig_current_changed(self, cur, prev=None):
        self._fig_current = cur.data(Qt.UserRole) if cur is not None else None
        self._update_fig_buttons()

    def _update_fig_buttons(self):
        if not hasattr(self, "btn_fig_reverse"):
            return
        reg = self.reflow_current
        has_reg = reg is not None and self._idx(reg) >= 0
        has_fig = self._fig_current is not None and self._idx(self._fig_current) >= 0
        self.btn_fig_reverse.setEnabled(bool(has_reg))
        self.btn_fig_text.setEnabled(bool(has_reg))
        self.btn_fig_delete.setEnabled(bool(has_fig))

    def _on_fig_clicked(self, item: QListWidgetItem):
        self.fig_list.setCurrentItem(item)
        reg = self.reflow_current
        if reg is None or self._idx(reg) < 0:
            return
        menu = QMenu(self)
        act_rev = menu.addAction("以图搜图（全网搜图）")
        act_all = menu.addAction("按题干搜学习网站（学科网/小猿搜题/作业帮）")
        act_zxxk = menu.addAction("按题干搜：仅学科网")
        act_yf = menu.addAction("按题干搜：仅小猿搜题")
        act_zyb = menu.addAction("按题干搜：仅作业帮")
        menu.addSeparator()
        act_del = menu.addAction("删除此配图")
        chosen = menu.exec(QCursor.pos())
        if chosen is None:
            return
        if chosen == act_rev:
            self._search_fig_action("reverse")
        elif chosen == act_all:
            self._search_fig_action("study_all")
        elif chosen == act_zxxk:
            self._search_fig_action("zxxk")
        elif chosen == act_yf:
            self._search_fig_action("yuanfudao")
        elif chosen == act_zyb:
            self._search_fig_action("zuoyebang")
        elif chosen == act_del:
            self._delete_current_figure()

    # =====================================================================
    # 第 3 步：题干出现后自动去 作业帮 / 小猿搜题 尝试搜题
    # =====================================================================
    @staticmethod
    def _qs_normalize(text: str) -> str:
        return " ".join((text or "").split())[:120]

    def _schedule_question_search(self, delay: int = 700):
        """题干出现 / 切换题目 / 重排完成后，稍等片刻自动去 作业帮 + 小猿搜题 搜题。"""
        if getattr(self, "_selftest", False) or not getattr(self, "_qs_enabled", True):
            return
        t = getattr(self, "_qs_timer", None)
        if t is None or not hasattr(self, "page_stack") or self.page_stack.currentIndex() != 2:
            return
        t.start(max(0, int(delay)))

    def _auto_search_current_question(self):
        if getattr(self, "_selftest", False) or not getattr(self, "_qs_enabled", True):
            return
        if not hasattr(self, "page_stack") or self.page_stack.currentIndex() != 2:
            return
        self._search_current_question(["zuoyebang", "yuanfudao"], manual=False)

    def _search_current_question(self, sites=("zuoyebang", "yuanfudao"), manual: bool = False):
        """用当前题排好版的题干去 作业帮 / 小猿搜题 搜同题（后台线程，不阻塞界面）。"""
        if not hasattr(self, "qs_status"):
            return
        reg = self.reflow_current
        if reg is None or self._idx(reg) < 0:
            if manual:
                QMessageBox.information(self, "提示", "请先在第 3 步左侧选择一道题，再搜题")
            return
        stem = self._reflow_effective_text(reg) or ""
        key = self._qs_normalize(stem)
        compact = "".join(ch for ch in key if ch.isalnum() or 0x4E00 <= ord(ch) <= 0x9FFF)
        if len(compact) < 4:
            self.qs_status.setText("当前题题干文字太少（纯几何图可先在下方补充说明文字），暂不能按题干搜题；可先用「以图搜图」")
            self._show_qs_candidates([])
            return
        sites = tuple(sites)
        cache_key = key + "|" + ",".join(sites)
        self._qs_key = key
        if not manual and cache_key in self._qs_cache:
            self._apply_qs_result(self._qs_cache[cache_key], from_cache=True)
            return
        if self._qs_loading_key == cache_key and not manual:
            return
        self._qs_loading_key = cache_key
        names = " / ".join("作业帮" if s == "zuoyebang" else "小猿搜题" for s in sites)
        self.qs_status.setText(f"正在去 {names} 尝试搜索题干…（{key[:34]}）")
        self.qs_list.setVisible(False)
        self.qs_detail.setVisible(False)
        self.btn_qs_open.setEnabled(False)
        worker_stem = stem

        def _worker():
            try:
                res = search_question_sources(worker_stem, sites=sites, top_n=4)
            except Exception as exc:
                res = {"query": worker_stem, "sites": list(sites), "zuoyebang": [], "yuanfudao": [],
                       "notes": {"all": f"搜索出错：{type(exc).__name__}: {exc}"}}
            try:
                self.qsearch_done.emit(cache_key, res)
            except Exception:
                pass

        try:
            threading.Thread(target=_worker, daemon=True, name="cuoti-qsearch").start()
        except Exception as exc:
            self._qs_loading_key = ""
            self.qs_status.setText(f"搜题启动失败：{type(exc).__name__}")

    def _on_qsearch_done(self, cache_key: str, res: dict):
        self._qs_cache[cache_key] = res
        if len(self._qs_cache) > 40:
            for k in list(self._qs_cache.keys())[:-40]:
                self._qs_cache.pop(k, None)
        if cache_key != self._qs_loading_key:
            return
        self._qs_loading_key = ""
        if not hasattr(self, "page_stack") or self.page_stack.currentIndex() != 2:
            return
        self._apply_qs_result(res, from_cache=False)

    def _apply_qs_result(self, res: dict, from_cache: bool = False):
        if not hasattr(self, "qs_status"):
            return
        zb = list(res.get("zuoyebang") or [])
        yf = list(res.get("yuanfudao") or [])
        sites = list(res.get("sites") or [])
        notes = res.get("notes") or {}
        parts: list[str] = []
        if not sites or "zuoyebang" in sites:
            parts.append(f"作业帮 {len(zb)} 条同题" if zb else "作业帮：未找到同题")
        if not sites or "yuanfudao" in sites:
            yf_direct = [c for c in yf if c.source == "小猿搜题"]
            yf_pub = [c for c in yf if c.source != "小猿搜题"]
            if yf_direct:
                parts.append(f"小猿搜题 {len(yf_direct)} 条")
            elif yf_pub:
                parts.append(f"小猿搜题：官网无公开网页题库，已匹配 {len(yf_pub)} 条公开同题（来源见列表）")
            else:
                parts.append("小猿搜题：未找到（其题库主要在 App 内，官网无公开网页检索）")
        if notes:
            parts.append("；".join(str(v) for v in notes.values()))
        prefix = "（缓存）" if from_cache else ""
        self.qs_status.setText(f"{prefix}搜题完成：" + " ｜ ".join(parts))
        self._show_qs_candidates(zb + yf)

    def _show_qs_candidates(self, cands: list[SearchCandidate]):
        if not hasattr(self, "qs_list"):
            return
        self.qs_list.blockSignals(True)
        self.qs_list.clear()
        for c in cands:
            extra = " · 含答案解析" if (c.answer or c.analysis) else ""
            title = (c.title or c.snippet or "（无标题）").replace("\n", " ")[:38]
            it = QListWidgetItem(f"[{c.source}] {title} · 匹配 {c.score:.0f}%{extra}")
            it.setData(Qt.UserRole, c)
            it.setToolTip(f"{c.source} · 匹配度 {c.score:.0f}%\n{(c.snippet or c.title or '')[:160]}\n"
                          f"{c.page_url or c.url}")
            self.qs_list.addItem(it)
        self.qs_list.blockSignals(False)
        show = bool(cands)
        self.qs_list.setVisible(show)
        self.qs_detail.setVisible(show)
        self.btn_qs_open.setEnabled(show)
        if show:
            self.qs_list.setCurrentRow(0)
            self._on_qs_selected(self.qs_list.item(0))
        else:
            self._qs_cur = None
            self.qs_detail.setPlainText("")

    def _on_qs_selected(self, cur, prev=None):
        c = cur.data(Qt.UserRole) if cur is not None else None
        if c is None:
            self._qs_cur = None
            self.btn_qs_open.setEnabled(False)
            return
        self._qs_cur = c
        self.btn_qs_open.setEnabled(True)
        lines = [f"【{c.source} · 匹配度 {c.score:.0f}%】{c.title[:70]}"]
        if c.snippet and c.snippet[:24] != (c.title or "")[:24]:
            lines.append("题干：" + c.snippet[:200].replace("\n", " "))
        if c.answer:
            lines.append("答案：" + c.answer[:360].replace("\n", "  "))
        if c.analysis:
            lines.append("解析：" + c.analysis[:300].replace("\n", " "))
        if not (c.answer or c.analysis):
            lines.append("该来源未提供答案/解析：双击结果或点「浏览器打开」查看原页面。")
        lines.append("原页面：" + (c.page_url or c.url)[:110])
        self.qs_detail.setPlainText("\n".join(lines))

    def _open_qs_result(self):
        c = self._qs_cur
        if c is None:
            it = self.qs_list.currentItem() if hasattr(self, "qs_list") else None
            c = it.data(Qt.UserRole) if it is not None else None
        if c is not None:
            QDesktopServices.openUrl(QUrl(c.page_url or c.url))

    def _search_fig_action(self, engine: str):
        reg = self.reflow_current
        if reg is None or self._idx(reg) < 0:
            QMessageBox.information(self, "提示", "请先在左侧选择一道题")
            return
        fig = self._fig_current if (self._fig_current is not None and self._idx(self._fig_current) >= 0) else None
        if engine == "reverse" and fig is None and self._region_crop(reg) is None:
            QMessageBox.information(self, "提示", "当前题没有可用的图片，无法以图搜图")
            return
        self._open_search_for_figure(fig, reg, engine)

    def _delete_current_figure(self):
        fig = self._fig_current
        if fig is None or self._idx(fig) < 0:
            QMessageBox.information(self, "提示", "请先点击要删除的配图")
            return
        self._delete_region(self._idx(fig))
        self._refresh_figure_list()
        self.statusBar().showMessage("已删除该配图（可撤销）")

    def _region_print_media(self, reg: QuestionRegion) -> tuple[str, list[str]]:
        """打印 / 预览用图片：普通题 = 所选附图；纯几何图题 = 校正后原图区域（无说明文字时作整题题面）。"""
        figs = self._figure_paths_for(reg)
        if not getattr(reg, "image_only", False):
            return "", figs
        img = self._region_image_path(reg)
        if img and figs:
            return "", [img] + figs
        return img, figs

    # ---------- 第 3 步：打印效果实时预览 ----------
    def _recognized_print_rows(self) -> list[dict]:
        """纳入整理的题目：只用“排好版”的题目文字 / 纯几何图原图 + 所选附图（不输出整题截图）。"""
        rows: list[dict] = []
        subject = (self.current_nb or {}).get("subject") or "数学"
        for reg in self._chosen_questions():
            img_path, fig_paths = self._region_print_media(reg)
            rows.append({
                "number": reg.number or "",
                "title_text": self._reflow_effective_text(reg),
                "latex_text": "\n".join(reg.formulas),
                "image_path": img_path,
                "figure_paths": fig_paths,
                "date": datetime.now().strftime("%Y.%m.%d"),
                "subject": subject,
                "source": "拍照识别（重排）",
                "tags": "",
                "reg": reg,
            })
        return rows

    def _preview_print_items(self) -> list[PrintItem]:
        extra_reason = self._export_reason_string()
        items: list[PrintItem] = []
        for row in self._recognized_print_rows():
            tags = (row.get("tags") or "").strip()
            reason = " ".join(x for x in [tags, extra_reason] if x)
            items.append(PrintItem(number=str(row.get("number", "")), text=row.get("title_text", ""),
                                   latex_text=row.get("latex_text", ""),
                                   image_path=row.get("image_path", ""),
                                   figure_paths=list(row.get("figure_paths") or []),
                                   blank_lines=int(self.spin_blank.value()),
                                   date=row.get("date", ""), subject=row.get("subject", ""),
                                   source=row.get("source", ""), wrong_reason=reason))
        return items

    def _schedule_reflow_preview(self, *_):
        t = getattr(self, "_preview_timer", None)
        if t is not None and hasattr(self, "page_stack") and self.page_stack.currentIndex() == 2:
            t.start()

    def _preview_page(self, delta: int):
        if not self._preview_pages:
            return
        self._preview_page_idx = max(0, min(len(self._preview_pages) - 1, self._preview_page_idx + delta))
        self._show_preview_page()

    def _show_preview_page(self):
        if not self._preview_pages:
            self.preview_label.setText("第 0/0 页")
            return
        idx = max(0, min(len(self._preview_pages) - 1, self._preview_page_idx))
        pix = QPixmap(self._preview_pages[idx])
        if pix.isNull():
            return
        vw = max(300, self.page_preview_scroll.viewport().width() - 16)
        scaled = pix.scaledToWidth(min(vw, 2600), Qt.SmoothTransformation)
        self.page_preview.setPixmap(scaled)
        self.page_preview.resize(scaled.size())
        self.page_preview.setText("")
        self.preview_label.setText(f"第 {idx + 1}/{len(self._preview_pages)} 页")

    def _render_reflow_preview(self):
        """实时生成第 3 步打印版预览：按当前重排稿 / 所选附图 / 打印设置渲染并转成页面图。"""
        if not hasattr(self, "page_preview"):
            return
        try:
            items = self._preview_print_items()
            if not items:
                self._preview_pages = []
                self._preview_page_idx = 0
                self.page_preview.setPixmap(QPixmap())
                self.page_preview.setText("识别并重排后，这里实时显示「要生成的打印页面」样子\n（纸张 / 分栏 / 题卡 / 附图随设置变化）")
                self.page_preview.resize(360, 220)
                self.preview_label.setText("第 0/0 页")
                self.preview_hint.setText("暂无纳入整理的题目可预览")
                return
            opts = self._print_options(items)
            d = Path(self._preview_tmp)
            d.mkdir(parents=True, exist_ok=True)
            pdf = d / "preview.pdf"
            build_pdf(items, str(pdf), opts)
            pages = export_png_pages(str(pdf), str(d), prefix="pv", dpi=144)
            self._preview_pages = pages
            self._preview_page_idx = max(0, min(len(pages) - 1, self._preview_page_idx))
            self._show_preview_page()
            cols_txt = "单页（一页一列）" if opts.columns == 1 else "分栏（一页两列）"
            self.preview_hint.setText(
                f"实时预览 · 共 {len(items)} 题 / {len(pages)} 页 · {opts.page_size} · {cols_txt}"
                + (" · 题卡版" if opts.show_cards else "")
                + (" · 含附图" if opts.show_image else " · 无附图"))
        except Exception as exc:
            self.page_preview.setPixmap(QPixmap())
            self.page_preview.setText(f"预览生成失败：{type(exc).__name__}: {exc}")

    # =====================================================================
    # 电子文本导出（Word / TXT / 剪贴板）
    # =====================================================================
    def _etext_blocks(self, with_images: bool = False, image_dir: str = "") -> list[dict]:
        blocks = []
        subject = (self.current_nb or {}).get("subject") or "数学"
        for reg in self._chosen_questions():
            b = {"number": reg.number, "text": self._reflow_effective_text(reg) or reg.text,
                 "formulas": list(reg.formulas), "date": datetime.now().strftime("%Y.%m.%d"),
                 "subject": subject, "source": "向导整理（识别重排）"}
            if reg.saved_id:
                q = db.get_question(reg.saved_id)
                if q:
                    b.update({"date": (q.get("created_at") or "")[:10].replace("-", "."),
                              "subject": subject, "source": q.get("source") or b["source"],
                              "wrong_reason": q.get("tags") or ""})
            if with_images and image_dir:
                try:
                    crop = self._region_crop(reg)
                    if crop is not None and getattr(crop, "size", 0):
                        p = Path(image_dir) / f"etext_{len(blocks) + 1}.png"
                        save_image(crop, str(p))
                        b["image_paths"] = [str(p)]
                except Exception:
                    pass
            blocks.append(b)
        return blocks

    def _export_etext_docx(self):
        if not self._chosen_questions():
            QMessageBox.information(self, "提示", "当前还没有纳入整理的题目，请先完成前两步")
            return
        self._apply_all_reflow(silent=True)
        d = str(images_dir())
        default = str(Path(d) / f"错题电子文本_{datetime.now().strftime('%Y%m%d_%H%M')}.docx")
        p, _ = QFileDialog.getSaveFileName(self, "导出可编辑电子文本 Word", default, "Word 文档 (*.docx)")
        if not p:
            return
        tmp = tempfile.mkdtemp(prefix="cuoti_docx_")
        try:
            blocks = self._etext_blocks(with_images=True, image_dir=tmp)
            subject = (self.current_nb or {}).get("subject") or ""
            export_docx(blocks, p, title="错题整理电子文本",
                        subtitle=f"{subject + ' · ' if subject else ''}共 {len(blocks)} 题 · 由 CuotiStudio 识别重排生成")
        except Exception as exc:
            QMessageBox.warning(self, "导出失败", f"{type(exc).__name__}: {exc}")
            return
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        self.statusBar().showMessage(f"电子文本已导出 Word：{p}")
        if not self._selftest:
            QMessageBox.information(self, "导出成功",
                                    f"已生成可继续编辑的 Word 文档：\n{p}\n\n共 {len(blocks)} 题（含公式与原题图片）。")

    def _export_etext_txt(self):
        if not self._chosen_questions():
            QMessageBox.information(self, "提示", "当前还没有纳入整理的题目，请先完成前两步")
            return
        self._apply_all_reflow(silent=True)
        default = str(images_dir() / f"错题电子文本_{datetime.now().strftime('%Y%m%d_%H%M')}.txt")
        p, _ = QFileDialog.getSaveFileName(self, "导出电子文本 TXT", default, "文本文件 (*.txt)")
        if not p:
            return
        export_txt(self._etext_blocks(), p, title="错题整理电子文本")
        self.statusBar().showMessage(f"电子文本已导出 TXT：{p}")
        if not self._selftest:
            QMessageBox.information(self, "导出成功", f"已生成文本文件：\n{p}")

    def _copy_etext(self):
        blocks = self._etext_blocks()
        if not blocks:
            QMessageBox.information(self, "提示", "当前还没有电子文本")
            return
        QApplication.clipboard().setText(blocks_to_plain_text(blocks, "错题整理电子文本"))
        self.statusBar().showMessage(f"已复制 {len(blocks)} 道题的电子文本到剪贴板")

    # =====================================================================
    # 右侧搜图停靠栏：以图搜图（全网）/ 按题干搜学习网站 → 右侧预览 → 选用
    # =====================================================================
    def _find_search_mode(self, engine: str) -> int:
        for i, (_text, eng) in enumerate(SEARCH_MODES):
            if eng == engine:
                return i
        return 0

    def _present_search_dock(self):
        """显示右侧搜图预览栏：窗口右边放得下就停靠在右侧；小屏/窄窗口改为浮动在屏幕右侧，避免把主窗口撑出屏幕。"""
        dock = self.search_dock
        need = 384
        scr = self.screen() or QApplication.primaryScreen()
        avail = scr.availableGeometry() if scr is not None else None
        central_min = self.centralWidget().minimumSizeHint().width() if self.centralWidget() is not None else 0
        # 屏幕宽度足够容纳“主窗口最小宽度 + 右侧栏”时停靠，否则浮动，绝不把主窗口撑出屏幕
        floating = bool(avail is not None and central_min + need + 24 > avail.width())
        if dock.isFloating() != floating:
            dock.setFloating(floating)
        if floating and avail is not None:
            h = max(420, min(760, avail.height() - 60))
            dock.resize(need, h)
            x = max(avail.left() + 8, avail.right() - need - 8)
            y = max(avail.top() + 8, min(self.y() + 30, avail.bottom() - h - 8))
            dock.move(x, y)
        dock.show()
        dock.raise_()

    def _open_search_for_figure(self, fig: QuestionRegion | None, reg: QuestionRegion, engine: str = "study_all"):
        self._search_ctx = {"kind": "figure", "fig": fig, "reg": reg}
        query = self._reflow_effective_text(reg) or reg.text or reg.number or ""
        self.search_edit.setText(query.replace("\n", " ")[:100])
        self.search_mode.blockSignals(True)
        self.search_mode.setCurrentIndex(self._find_search_mode(engine))
        self.search_mode.blockSignals(False)
        self._present_search_dock()
        self._run_search()

    def _run_search(self):
        engine = SEARCH_MODES[max(0, self.search_mode.currentIndex())][1]
        mode_text = self.search_mode.currentText()
        query = self.search_edit.text().strip()
        ctx = self._search_ctx or {}
        reg = ctx.get("reg")
        fig = ctx.get("fig")
        top_n = int(self.settings.get("search_top_n", 8) or 8)
        self.search_list.clear()
        self.search_candidates = []
        self._search_cur = None
        self.search_preview.setPixmap(QPixmap())
        self.search_preview.resize(360, 160)
        self.search_preview.setText("正在搜索，请稍候…")
        self.search_meta.setText("")
        self.btn_use_search.setEnabled(False)
        self.btn_open_search.setEnabled(False)
        self.search_info.setText(f"正在「{mode_text}」检索…")
        QApplication.processEvents()
        cands: list[SearchCandidate] = []
        if engine == "reverse":
            base_img = None
            if fig is not None and self._idx(fig) >= 0:
                base_img = self._figure_crop(fig)
            if base_img is None and reg is not None and self._idx(reg) >= 0:
                base_img = self._region_crop(reg)
            if base_img is None:
                self.search_info.setText("以图搜图失败：当前没有可用的配图或原题图片")
                self.search_preview.setText("")
                return
            hint = query or (self._reflow_effective_text(reg) if reg is not None and self._idx(reg) >= 0 else "")
            self.search_info.setText("正在以图搜图（全网）：先尝试识图上传（搜狗识图 / 百度识图），"
                                     "无命中时自动用图像与题干 OCR 关键词做全网图片检索…")
            QApplication.processEvents()
            try:
                cands = reverse_image_search(base_img, top_n, query_hint=hint, ocr_engine=self.ocr)
            except Exception as exc:
                cands = []
                self.search_info.setText(f"以图搜图失败：{type(exc).__name__}: {exc}")
        elif engine == "bank_q":
            # 错题本换图：仍走文字检索（仅支持学习网站 / 图片站）
            engine = "study_all"
        else:
            if not query:
                self.search_info.setText("请先输入检索词（默认取排好版的题干）")
                self.search_preview.setText("")
                return
            self.search_info.setText(f"正在「{mode_text}」检索原题配图并按清晰度评分（约需数秒）…")
            QApplication.processEvents()
            try:
                cands = search_question(query, engine, top_n, bank_dir=self.settings.get("bank_dir"))
            except Exception as exc:
                cands = []
                self.search_info.setText(f"搜索失败：{type(exc).__name__}: {exc}")
        self.search_candidates = cands
        self._fill_search_results(cands, mode_text)

    def _fill_search_results(self, cands: list[SearchCandidate], mode_text: str):
        self.search_list.blockSignals(True)
        self.search_list.clear()
        for c in cands:
            if c.image is not None:
                pix = qpixmap(c.image).scaled(96, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                icon = QIcon(pix)
                text = f"{c.source} · 清晰度 {c.score:.0f} · {c.title[:24]}\n{c.url[:64]}"
            else:
                icon = QIcon()
                text = f"[学习网站题目页] {c.source} · {c.title[:34]}\n双击在浏览器打开原页面"
            item = QListWidgetItem(icon, text)
            item.setData(Qt.UserRole, c)
            self.search_list.addItem(item)
        self.search_list.blockSignals(False)
        img_n = sum(1 for c in cands if c.image is not None)
        if cands:
            srcs = "、".join(dict.fromkeys(c.source for c in cands))
            extra = "；学习网站返回的是题目页链接，可双击在浏览器打开核对" if img_n == 0 else ""
            self.search_info.setText(
                f"「{mode_text}」找到 {len(cands)} 条结果（{img_n} 张图片；来源：{srcs}）。"
                f"点击结果在下方大图预览，确认后点「选用为配图」。{extra}")
            self.search_list.setCurrentRow(0)
        else:
            self.search_info.setText(
                f"「{mode_text}」未检索到结果：学习网站 / 识图服务可能有登录、动态渲染或反爬限制；"
                "可换个检索方式，或点「在浏览器打开学习网站搜索页」核对原题。")
            self.search_preview.setPixmap(QPixmap())
            self.search_preview.resize(360, 160)
            self.search_preview.setText("暂无预览")

    def _on_search_selected(self, cur, prev=None):
        if cur is None:
            self._search_cur = None
            self.btn_use_search.setEnabled(False)
            self.btn_open_search.setEnabled(False)
            return
        c: SearchCandidate = cur.data(Qt.UserRole)
        if c is None:
            return
        self._search_cur = c
        self.btn_open_search.setEnabled(bool(c.page_url or c.url))
        if c.image is not None:
            pm = qpixmap(c.image)
            target_w = min(max(300, self.search_preview_scroll.viewport().width() - 16), 520)
            if pm.width() > target_w:
                pm = pm.scaledToWidth(target_w, Qt.SmoothTransformation)
            if pm.height() > 560:
                pm = pm.scaledToHeight(560, Qt.SmoothTransformation)
            self.search_preview.setPixmap(pm)
            self.search_preview.resize(pm.size())
            self.search_preview.setText("")
            self.search_meta.setText(
                f"来源：{c.source} · 清晰度评分 {c.score:.0f} · 原图 {c.image.shape[1]}×{c.image.shape[0]}\n"
                f"{c.title[:56]}\n{c.url[:110]}")
            self.btn_use_search.setEnabled(True)
        else:
            self.search_preview.setPixmap(QPixmap())
            self.search_preview.resize(360, 130)
            self.search_preview.setText("该结果是学习网站题目页链接\n双击列表条目或点「浏览器打开原页面」查看原题")
            self.search_meta.setText(f"[题目页] {c.source} · {c.title[:50]}\n{c.url[:110]}")
            self.btn_use_search.setEnabled(False)

    def _use_search_result(self):
        c = getattr(self, "_search_cur", None)
        if c is None:
            it = self.search_list.currentItem()
            c = it.data(Qt.UserRole) if it is not None else None
        if c is None:
            self.search_info.setText("请先在结果列表中选择一张图片")
            return
        if c.image is None:
            QDesktopServices.openUrl(QUrl(c.page_url or c.url))
            return
        self._apply_search_candidate(c)

    def _apply_search_candidate(self, c: SearchCandidate):
        """把搜到的清晰图片选用为当前题配图（或替换错题本题目图片）。"""
        ctx = self._search_ctx or {}
        kind = ctx.get("kind")
        if kind == "bank_q":
            q = db.get_question(ctx.get("qid", ""))
            if q is None:
                self.search_info.setText("原题目已不存在，无法更换配图")
                return
            path = save_image(c.image, str(images_dir() / f"{db.new_id()}.png"))
            db.update_question(q["id"], {"image_path": path, "enhanced_path": path, "image_url": c.url,
                                         "source": (q.get("source") or "") + f" / {c.source}清晰配图"})
            self._refresh_questions()
            self._show_question_detail()
            self.search_info.setText(f"已用「{c.source}」的清晰图片替换该错题图片（清晰度评分 {c.score:.0f}）")
            if not self._selftest:
                QMessageBox.information(self, "已更换配图", f"已替换为更清晰的配图（来源：{c.source}，清晰度评分 {c.score:.0f}）。")
            return
        reg: QuestionRegion | None = ctx.get("reg")
        fig: QuestionRegion | None = ctx.get("fig")
        if reg is None or self._idx(reg) < 0:
            self.search_info.setText("当前题目已不存在，无法选用配图")
            return
        self._push_undo("选用搜到的配图")
        if fig is None or self._idx(fig) < 0:
            x1, y1, x2, y2 = reg.rect
            fw = max(48, (x2 - x1) // 3)
            fh = max(36, (y2 - y1) // 4)
            fig = QuestionRegion(number="", rect=(max(x1, x2 - fw), max(y1, y2 - fh), x2, y2),
                                 text="", kind="figure", bound_to=reg)
            self.regions.append(fig)
            ctx["fig"] = fig
            self._search_ctx = ctx
        fig.bound_to = reg
        fig._search_image = c.image.copy()   # type: ignore[attr-defined]
        fig._image_url = c.url               # type: ignore[attr-defined]
        fig._image_source = c.source         # type: ignore[attr-defined]
        self._refresh_figure_list()
        self._refresh_region_list()
        self._refresh_commit_list()
        self._refresh_print_list()
        self._schedule_reflow_preview()
        self.search_info.setText(
            f"已选用「{c.source}」的图片作为第 {reg.number or '?'} 题配图（清晰度评分 {c.score:.0f}）；"
            "点击配图可继续更换或重新搜图，打印/入库会带上这张图。")
        self.statusBar().showMessage(f"第 {reg.number or '?'} 题配图已更新（来源：{c.source}，可撤销）")

    def _open_search_page(self):
        c = getattr(self, "_search_cur", None)
        if c is None:
            it = self.search_list.currentItem()
            c = it.data(Qt.UserRole) if it is not None else None
        if c is not None:
            QDesktopServices.openUrl(QUrl(c.page_url or c.url))

    def _open_site_search(self, name: str):
        q = self.search_edit.text().strip()
        if not q and self.reflow_current is not None:
            q = self._reflow_effective_text(self.reflow_current)
        urls = site_search_urls(q)
        for nm, url in urls:
            if nm == name:
                QDesktopServices.openUrl(QUrl(url))
                self.search_info.setText(f"已在浏览器打开「{name}」搜索页，可核对原题；也可回到这里选用检索到的清晰配图。")
                return
        if urls:
            QDesktopServices.openUrl(QUrl(urls[0][1]))

    # =====================================================================
    # 第 4 步：加入题库（查重提示 + 附图绑定入库）
    # =====================================================================
    def _commit_regs(self) -> list[QuestionRegion]:
        out = []
        for i in range(self.commit_list.count()):
            it = self.commit_list.item(i)
            reg = it.data(Qt.UserRole)
            if it.checkState() == Qt.Checked and reg is not None and self._idx(reg) >= 0:
                out.append(reg)
        return out

    def _refresh_commit_list(self):
        if not hasattr(self, "commit_list"):
            return
        unchecked = set()
        for i in range(self.commit_list.count()):
            it = self.commit_list.item(i)
            reg = it.data(Qt.UserRole)
            if reg is not None and it.checkState() != Qt.Checked:
                unchecked.add(id(reg))
        qs = self._chosen_questions()
        self.commit_list.blockSignals(True)
        self.commit_list.clear()
        for i, reg in enumerate(qs):
            if getattr(reg, "image_only", False):
                txt = (self._reflow_effective_text(reg) or "").replace("\n", " ")[:46] or "纯几何图 · 原图校正后入题"
                txt = "[纯几何图] " + txt
            else:
                txt = (self._reflow_effective_text(reg) or reg.text or "（未识别到文字，入库后可补录）").replace("\n", " ")[:46]
            figs = len(self._figure_indices(reg))
            suffix = f"  [附图×{figs}]" if figs else ""
            it = QListWidgetItem(f"第 {reg.number or i + 1} 题  {txt}{suffix}")
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Unchecked if id(reg) in unchecked else Qt.Checked)
            it.setData(Qt.UserRole, reg)
            self.commit_list.addItem(it)
        self.commit_list.blockSignals(False)
        self._update_commit_count()
        if hasattr(self, "s4_nb_label"):
            self.s4_nb_label.setText(f"目标错题本：{(self.current_nb or {}).get('name', '—')}")

    def _update_commit_count(self):
        if not hasattr(self, "s4_count"):
            return
        total = self.commit_list.count()
        n = len(self._commit_regs())
        self.s4_count.setText(f"本次将入库：{n} / {total} 道题（取消勾选的暂不入库）；题目与绑定附图一起入库")

    def _find_dups_for(self, regs: list[QuestionRegion]) -> list[dict]:
        nb_id = self.nb_selector.currentData()
        dups: list[dict] = []
        batch: list[tuple[QuestionRegion, str]] = []
        for reg in regs:
            text = self._reflow_effective_text(reg) or reg.text
            matches = db.find_duplicates(nb_id, text) if nb_id else []
            if matches:
                dups.append({"reg": reg, "number": reg.number, "text": text,
                             "match": matches[0]["q"], "score": matches[0]["score"]})
                batch.append((reg, text))
                continue
            for prev, t in batch:
                sc = db.text_similarity(text, t)
                if sc >= 0.84:
                    dups.append({"reg": reg, "number": reg.number, "text": text,
                                 "match": {"number": prev.number, "title_text": t}, "score": sc})
                    break
            else:
                batch.append((reg, text))
        return dups

    def _run_step4_dups(self):
        if not hasattr(self, "s4_dup_label"):
            return []
        regs = self._chosen_questions()
        ok_css = "color:#166534; background:#f0fdf4; border:1px solid #bbf7d0; padding:6px; border-radius:4px;"
        warn_css = "color:#b45309; background:#fffbeb; border:1px solid #fde68a; padding:6px; border-radius:4px;"
        if not regs:
            self.s4_dup_label.setStyleSheet(ok_css)
            self.s4_dup_label.setText("暂无可入库的题目：请先在第②步勾选题目。")
            return []
        dups = self._find_dups_for(regs)
        if not dups:
            self.s4_dup_label.setStyleSheet(ok_css)
            self.s4_dup_label.setText(f"查重通过：本次 {len(regs)} 道题与当前错题本已有题目、本批题目均不重复。")
        else:
            lines = []
            for d in dups[:5]:
                m = d.get("match") or {}
                exist = (m.get("title_text") or "（图片题）").replace("\n", " ")[:26]
                lines.append(f"· 第 {d.get('number') or '?'} 题 与第 {m.get('number') or '?'} 题 重复"
                             f"（相似度 {int(round(float(d.get('score', 0)) * 100))}%）：{exist}")
            more = f"\n· …… 另有 {len(dups) - 5} 道重复题目" if len(dups) > 5 else ""
            self.s4_dup_label.setStyleSheet(warn_css)
            self.s4_dup_label.setText(
                f"查重提示：检测到 {len(dups)} 道题目与已有题目 / 本批题目重复（加入时会弹窗让你选择是否跳过）：\n"
                + "\n".join(lines) + more)
        return dups

    def _confirm_duplicates(self, dups: list[dict], total: int | None = None) -> str:
        """重复录入提示：返回 'skip'（跳过重复）/ 'import'（仍然全部导入）/ 'cancel'（取消）。"""
        lines = []
        for d in dups[:6]:
            m = d.get("match") or {}
            sc = int(round(float(d.get("score", 0)) * 100))
            exist_txt = (m.get("title_text") or "（图片题）").replace("\n", " ")[:34]
            lines.append(f"· 第 {d.get('number') or '?'} 题 与已有第 {m.get('number') or '?'} 题 重复"
                         f"（相似度 {sc}%）：{exist_txt}")
        if len(dups) > 6:
            lines.append(f"· …… 另有 {len(dups) - 6} 道重复题目")
        box = QMessageBox(self)
        box.setWindowTitle("重复录入提示")
        box.setIcon(QMessageBox.Warning)
        box.setText(f"检测到 {len(dups)} 道题目与当前错题本中已有题目重复：")
        box.setInformativeText("\n".join(lines) + "\n\n是否跳过这些重复题目（不重复录入）？")
        b_skip = box.addButton("跳过重复（推荐）", QMessageBox.AcceptRole)
        b_all = box.addButton("仍然全部导入", QMessageBox.DestructiveRole)
        b_cancel = box.addButton("取消", QMessageBox.RejectRole)
        box.setDefaultButton(b_skip)
        box.exec()
        clicked = box.clickedButton()
        if clicked is b_skip:
            return "skip"
        if clicked is b_all:
            return "import"
        return "cancel"

    def _save_regions_to_bank(self, regs: list[QuestionRegion], dup_idx: set[int], dup_match: dict[int, dict]):
        """把 regs 存入当前错题本（题目 + 绑定附图一起入库），返回 (新增, 更新, 跳过重复, 关联题目id列表, 附图总数)。"""
        img = self._current_image()
        nb_id = self.nb_selector.currentData()
        if img is None or not nb_id:
            return 0, 0, 0, [], 0
        tags = self._export_reason_string()
        src_text = self.s4_source_edit.text().strip() if hasattr(self, "s4_source_edit") else ""
        category = (self.s4_category_combo.currentText().strip() if hasattr(self, "s4_category_combo") else "") or "未分类"
        if category != "未分类":
            self._remember_category(category)
        sel_tags = [t for t, cb in getattr(self, "s4_tag_checks", {}).items() if cb.isChecked()]
        fig_dir = images_dir() / "figures"
        added = updated = skipped = fig_total = 0
        saved_ids: list[str] = []
        for reg in regs:
            try:
                crop = crop_rect(img, reg.rect)
            except Exception:
                crop = None
            if crop is None:
                continue
            try:
                path = save_image(crop, str(images_dir() / f"{db.new_id()}.png"))
            except Exception:
                continue
            figs: list[str] = []
            for j in self._figure_indices(reg):
                fc = self._figure_crop(self.regions[j])
                if fc is None or not getattr(fc, "size", 0):
                    continue
                try:
                    fig_dir.mkdir(parents=True, exist_ok=True)
                    fp = fig_dir / f"{db.new_id()}.png"
                    save_image(fc, str(fp))
                    figs.append(str(fp))
                except Exception:
                    continue
            fig_total += len(figs)
            is_pure = bool(getattr(reg, "image_only", False))
            q_tags = list(sel_tags)
            if is_pure and "几何" not in q_tags:
                q_tags.append("几何")
            fields = {"number": reg.number,
                      "title_text": (self._reflow_effective_text(reg) or reg.text) if not is_pure
                      else (self._reflow_effective_text(reg) or "").strip(),
                      "latex_text": "\n".join(reg.formulas),
                      "image_path": path, "enhanced_path": path,
                      "figure_paths": figs,
                      "source": src_text or "向导整理（识别重排）",
                      "category": category,
                      "question_tags": db.join_question_tags(q_tags),
                      "image_only": 1 if is_pure else 0}
            if tags:
                fields["tags"] = tags
            if reg.saved_id and db.get_question(reg.saved_id):
                db.update_question(reg.saved_id, fields)
                saved_ids.append(reg.saved_id)
                updated += 1
            elif id(reg) in dup_idx:
                m = dup_match.get(id(reg))
                if m and m.get("id") and db.get_question(m["id"]):
                    reg.saved_id = m["id"]
                    db.update_question(m["id"], fields)
                    saved_ids.append(m["id"])
                skipped += 1
            else:
                q = db.add_question({"notebook_id": nb_id, "blank_lines": int(self.spin_blank.value()),
                                     "tags": "", **fields})
                reg.saved_id = q["id"]
                saved_ids.append(q["id"])
                added += 1
        return added, updated, skipped, saved_ids, fig_total

    def _commit_step4(self):
        regs = self._commit_regs()
        if not regs:
            QMessageBox.information(self, "提示", "请至少勾选一道要入库的题目")
            return
        if not self.nb_selector.currentData():
            QMessageBox.information(self, "提示", "请先创建 / 选择一个错题本")
            return
        self._apply_all_reflow(silent=True)
        dups = self._find_dups_for(regs)
        policy = "import"
        dup_idx: set[int] = set()
        dup_match: dict[int, dict] = {}
        if dups:
            policy = self._confirm_duplicates(dups)
            if policy == "cancel":
                self.statusBar().showMessage("已取消本次入库（未写入任何题目）")
                return
            if policy == "skip":
                dup_idx = {id(d["reg"]) for d in dups}
                dup_match = {id(d["reg"]): d["match"] for d in dups}
        try:
            added, updated, skipped, saved_ids, fig_total = self._save_regions_to_bank(regs, dup_idx, dup_match)
        except Exception as exc:
            QMessageBox.warning(self, "入库失败", f"{type(exc).__name__}: {exc}")
            return
        nb_name = (self.current_nb or {}).get("name", "")
        self._refresh_notebooks()
        self._add_qids_to_paper(saved_ids)
        self._refresh_commit_list()
        self._run_step4_dups()
        msg = ["本次题目整理完成！",
               f"已加入错题本「{nb_name}」：新增 {added} 题，更新 {updated} 题"
               + (f"，题目绑定附图 {fig_total} 张一并入库" if fig_total else "")]
        if skipped:
            msg.append(f"查重提示：检测到 {skipped} 道重复题目，已按你的选择跳过（未重复录入）。")
        elif dups and policy == "import":
            msg.append(f"查重提示：{len(dups)} 道疑似重复题目已按你的选择全部录入。")
        msg.append(f"已把 {len(saved_ids)} 道题加入「组卷打印」列表，可继续分栏 / 单页排版并导出 PDF、图片或直接打印。")
        QMessageBox.information(self, "整理完成", "\n".join(msg))
        if self.batch_queue:
            self._update_queue_label()
            self.statusBar().showMessage(
                f"整理完成并入库 {len(saved_ids)} 题 · 队列还有 {len(self.batch_queue)} 张，点「下一张」继续")
        else:
            self._show_page(4)
            self.statusBar().showMessage(f"整理完成：新增 {added} 题，已进入组卷打印")

    # =====================================================================
    # 错题本管理
    # =====================================================================
    def _refresh_notebooks(self):
        prev_id = self.current_nb["id"] if self.current_nb else None
        nbs = db.list_notebooks()
        if not nbs:
            db.create_notebook("默认错题本", "数学", "")
            nbs = db.list_notebooks()
        self.nb_selector.blockSignals(True)
        self.nb_selector.clear()
        for nb in nbs:
            self.nb_selector.addItem(f"{nb['name']}（{nb.get('count', 0)} 题）", nb["id"])
        row = 0
        if prev_id:
            for i, nb in enumerate(nbs):
                if nb["id"] == prev_id:
                    row = i
                    break
        self.nb_selector.setCurrentIndex(row)
        self.nb_selector.blockSignals(False)
        self.current_nb = nbs[row]
        self._on_nb_changed(row)

    def _on_nb_changed(self, idx: int):
        nb_id = self.nb_selector.itemData(idx) if idx is not None and idx >= 0 else None
        if not nb_id:
            return
        for nb in db.list_notebooks():
            if nb["id"] == nb_id:
                self.current_nb = nb
                break
        nb = self.current_nb or {}
        if hasattr(self, "nb_page_label"):
            self.nb_page_label.setText(f"当前错题本：{nb.get('name', '—')}")
        if hasattr(self, "s4_nb_label"):
            self.s4_nb_label.setText(f"目标错题本：{nb.get('name', '—')}")
        if hasattr(self, "q_list"):
            self._refresh_questions()
        if hasattr(self, "commit_list"):
            self._refresh_commit_list()
        if hasattr(self, "s4_dup_label"):
            self._run_step4_dups()

    # =====================================================================
    # 题目分类（自定义）/ 题型标签
    # =====================================================================
    def _categories(self) -> list[str]:
        """全部可用题目分类：「未分类」固定第一，其后为设置中的分类 + 题库里已出现的分类。"""
        cats = [str(c).strip() for c in (self.settings.get("question_categories") or []) if str(c).strip()]
        try:
            for q in db.list_questions():
                c = str(q.get("category") or "").strip()
                if c:
                    cats.append(c)
        except Exception:
            pass
        cats = [c for c in dict.fromkeys(cats) if c and c != "未分类"]
        return ["未分类"] + cats

    def _category_usage(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        try:
            for q in db.list_questions():
                c = str(q.get("category") or "").strip() or "未分类"
                counts[c] = counts.get(c, 0) + 1
        except Exception:
            pass
        return counts

    def _top_categories(self, limit: int = 4) -> list[str]:
        """按题目数量取最常用的 N 个分类（数量相同按分类列表顺序），用于错题本右侧外显。"""
        cats = self._categories()
        counts = self._category_usage()
        order = {c: i for i, c in enumerate(cats)}
        ranked = sorted(cats, key=lambda c: (-int(counts.get(c, 0)), order.get(c, 999)))
        return ranked[:max(1, int(limit))]

    def _store_categories(self, cats: list[str]) -> list[str]:
        clean = [c for c in dict.fromkeys(str(x).strip() for x in cats) if c and c != "未分类"]
        full = ["未分类"] + clean
        self.settings["question_categories"] = full
        try:
            save_settings({"question_categories": full})
        except Exception:
            pass
        return full

    def _add_category(self, name: str, refresh: bool = True) -> bool:
        name = str(name or "").strip()[:24]
        if not name or name == "未分类":
            return False
        cats = self._categories()
        if name in cats:
            return False
        self._store_categories(cats + [name])
        if refresh:
            self._refresh_category_combos()
        return True

    def _rename_category(self, old: str, new: str, refresh: bool = True) -> bool:
        old = str(old or "").strip()
        new = str(new or "").strip()[:24]
        if not old or old == "未分类" or not new or new == old:
            return False
        cats = self._categories()
        if old not in cats or new in cats:
            return False
        self._store_categories([new if c == old else c for c in cats])
        try:
            for q in db.list_questions():
                if (str(q.get("category") or "").strip() or "未分类") == old:
                    db.update_question(q["id"], {"category": new})
        except Exception:
            pass
        if refresh:
            self._after_category_change()
        return True

    def _delete_category(self, name: str, refresh: bool = True) -> bool:
        name = str(name or "").strip()
        if not name or name == "未分类":
            return False
        cats = self._categories()
        if name not in cats:
            return False
        self._store_categories([c for c in cats if c != name])
        try:
            for q in db.list_questions():
                if (str(q.get("category") or "").strip() or "未分类") == name:
                    db.update_question(q["id"], {"category": "未分类"})
        except Exception:
            pass
        if refresh:
            self._after_category_change()
        return True

    def _after_category_change(self):
        self._refresh_category_combos()
        if hasattr(self, "q_list"):
            self._refresh_questions()
        if hasattr(self, "print_list"):
            self._refresh_print_list()

    def _remember_category(self, name: str) -> None:
        self._add_category(name)

    def _all_question_tags(self) -> list[str]:
        """全部可用题型标签：预设 + 用户自定义 + 题库中已出现的标签。"""
        out = list(db.QUESTION_TAG_PRESETS)
        for t in (self.settings.get("question_tags_custom") or []):
            s = str(t).strip()
            if s and s not in out:
                out.append(s)
        try:
            for q in db.list_questions():
                for t in db.parse_question_tags(q.get("question_tags", "")):
                    if t and t not in out:
                        out.append(t)
        except Exception:
            pass
        return out

    def _remember_question_tag(self, name: str) -> str:
        """把自定义题型标签记入全局设置（预设与已有标签不重复添加）。"""
        s = str(name or "").strip()[:16]
        if not s:
            return ""
        if s not in self._all_question_tags():
            custom = [str(x).strip() for x in (self.settings.get("question_tags_custom") or []) if str(x).strip()]
            if s not in custom:
                custom.append(s)
            self.settings["question_tags_custom"] = custom
            try:
                save_settings({"question_tags_custom": custom})
            except Exception:
                pass
            self._refresh_category_combos()
        return s

    def _add_custom_question_tag(self, apply_to: str = "") -> str:
        """新增自定义题型标签；apply_to='bank' 同时给当前错题打标，'step4' 同步第④步勾选。"""
        name, ok = QInputDialog.getText(self, "自定义题型标签", "输入新标签（如：应用题、易错）：")
        if not ok:
            return ""
        tag = self._remember_question_tag(name)
        if not tag:
            return ""
        if apply_to == "bank" and hasattr(self, "q_list") and self.q_list.currentItem():
            q = self.q_list.currentItem().data(Qt.UserRole)
            cur = set(db.parse_question_tags(q.get("question_tags", "")))
            cur.add(tag)
            db.update_question(q["id"], {"question_tags": db.join_question_tags(cur)})
            self._refresh_questions(select_id=q["id"])
            self._refresh_print_list()
            self._update_print_count()
            self.statusBar().showMessage(f"已新增题型标签「{tag}」并应用到当前题")
        elif apply_to == "step4" and hasattr(self, "s4_tag_layout"):
            self._rebuild_s4_tag_checks(select={tag})
            self.statusBar().showMessage(f"已新增题型标签「{tag}」")
        else:
            self.statusBar().showMessage(f"已新增题型标签「{tag}」")
        return tag

    def _rebuild_s4_tag_checks(self, select: set[str] | None = None):
        lay = getattr(self, "s4_tag_layout", None)
        if lay is None:
            return
        while lay.count():
            w = lay.takeAt(0).widget()
            if w:
                w.deleteLater()
        self.s4_tag_checks = {}
        for tag in self._all_question_tags():
            cb = QCheckBox(tag)
            cb.setChecked(bool(select and tag in select))
            self.s4_tag_checks[tag] = cb
            lay.addWidget(cb)
        btn = QPushButton("＋自定义")
        btn.setFixedWidth(78)
        btn.clicked.connect(lambda: self._add_custom_question_tag("step4"))
        lay.addWidget(btn)
        lay.addStretch()

    def _refresh_category_combos(self) -> None:
        """把分类 / 题型标签同步到所有下拉列表：第④步分类、组卷分类 / 标签筛选、错题本详情。"""
        cats = self._categories()
        if hasattr(self, "s4_category_combo"):
            cb = self.s4_category_combo
            cur = cb.currentText().strip()
            cb.blockSignals(True)
            cb.clear()
            cb.addItems(cats)
            idx = cb.findText(cur)
            cb.setCurrentIndex(idx if idx >= 0 else 0)
            cb.blockSignals(False)
        if hasattr(self, "bank_cat_filter"):
            fc = self.bank_cat_filter
            cur = fc.currentText()
            fc.blockSignals(True)
            fc.clear()
            fc.addItems(["全部分类"] + cats)
            idx = fc.findText(cur)
            fc.setCurrentIndex(idx if idx >= 0 else 0)
            fc.blockSignals(False)
        if hasattr(self, "bank_tag_filter"):
            ft = self.bank_tag_filter
            cur = ft.currentText()
            ft.blockSignals(True)
            ft.clear()
            ft.addItems(["全部标签"] + self._all_question_tags())
            idx = ft.findText(cur)
            ft.setCurrentIndex(idx if idx >= 0 else 0)
            ft.blockSignals(False)
        if hasattr(self, "q_cat_filter"):
            qc = self.q_cat_filter
            cur = qc.currentText()
            qc.blockSignals(True)
            qc.clear()
            qc.addItems(["全部分类"] + cats)
            idx = qc.findText(cur)
            qc.setCurrentIndex(idx if idx >= 0 else 0)
            qc.blockSignals(False)
        if hasattr(self, "q_tag_filter"):
            qt = self.q_tag_filter
            cur = qt.currentText()
            qt.blockSignals(True)
            qt.clear()
            qt.addItems(["全部题型"] + self._all_question_tags())
            idx = qt.findText(cur)
            qt.setCurrentIndex(idx if idx >= 0 else 0)
            qt.blockSignals(False)

    # ---------- 题型自定义排序（v4.2.0） ----------
    def _tag_order(self) -> list[str]:
        """题型自定义排序顺序：设置里的 question_tag_order 优先，其余题型追加在后。"""
        pref = [str(t).strip() for t in (self.settings.get("question_tag_order") or []) if str(t).strip()]
        return _ordered_tags(pref, self._all_question_tags())

    def _apply_tag_order(self, order: list[str]) -> None:
        """保存题型排序顺序并刷新错题本列表 / 组卷列表 / 预览。"""
        clean: list[str] = []
        for t in order:
            t = str(t).strip()
            if t and t not in clean:
                clean.append(t)
        for t in self._all_question_tags():
            if t not in clean:
                clean.append(t)
        self.settings["question_tag_order"] = clean
        try:
            save_settings({"question_tag_order": clean})
        except Exception:
            pass
        if hasattr(self, "q_list"):
            self._refresh_questions()
        if hasattr(self, "bank_pick_list"):
            self._refresh_bank_pick()
        if hasattr(self, "print_list"):
            self._refresh_print_list()
        self.statusBar().showMessage("已更新题型排序：" + " → ".join(clean))

    def _tag_order_dialog(self, *_args):
        """题型排序对话框：上移 / 下移 / 恢复默认后保存并立即生效。"""
        dlg = QDialog(self)
        dlg.setWindowTitle("题型排序（自定义顺序）")
        dlg.resize(400, 430)
        lay = QVBoxLayout(dlg)
        tip = QLabel("按「按题型分组」排序时，题目按下面的顺序一种题型排在一起；可用「上移 / 下移」调整。\n"
                     "默认顺序：填空 → 判断 → 选择 → 计算 → 操作 → 解决问题 → 几何")
        tip.setWordWrap(True)
        lay.addWidget(tip)
        lst = QListWidget()
        lay.addWidget(lst, 1)
        btns = QHBoxLayout()
        b_default = QPushButton("恢复默认")
        b_up = QPushButton("上移")
        b_down = QPushButton("下移")
        b_done = QPushButton("保存并关闭")
        b_done.setObjectName("primary")
        for b in (b_default, b_up, b_down):
            btns.addWidget(b)
        btns.addStretch()
        btns.addWidget(b_done)
        lay.addLayout(btns)
        state = {"order": self._tag_order()}

        def reload(sel: int = 0):
            lst.clear()
            for t in state["order"]:
                lst.addItem(t)
            if lst.count():
                lst.setCurrentRow(max(0, min(sel, lst.count() - 1)))

        def move(delta: int):
            i = lst.currentRow()
            j = i + delta
            if i < 0 or j < 0 or j >= len(state["order"]):
                return
            state["order"][i], state["order"][j] = state["order"][j], state["order"][i]
            reload(j)

        def reset_default():
            state["order"] = _ordered_tags(list(DEFAULT_TAG_ORDER), self._all_question_tags())
            reload(0)

        b_up.clicked.connect(lambda _=False: move(-1))
        b_down.clicked.connect(lambda _=False: move(1))
        b_default.clicked.connect(lambda _=False: reset_default())

        def close_dlg():
            self._apply_tag_order(state["order"])
            dlg.accept()

        b_done.clicked.connect(lambda _=False: close_dlg())
        reload(0)
        dlg.exec()

    def _manage_categories(self, *_args):
        """分类管理：新增 / 编辑 / 删除（立即生效；删除分类后该分类下题目改为「未分类」，题目不删除）。"""
        dlg = QDialog(self)
        dlg.setWindowTitle("分类管理（新增 / 编辑 / 删除）")
        dlg.resize(440, 430)
        lay = QVBoxLayout(dlg)
        tip = QLabel("题目分类支持新增、编辑、删除；所有分类都出现在下拉列表中，错题本右侧只外显最常用的 4 个。\n"
                     "「未分类」为默认分类，不可编辑或删除；删除某分类后，该分类下的题目自动改为「未分类」（题目本身不删除）。")
        tip.setWordWrap(True)
        lay.addWidget(tip)
        lst = QListWidget()
        lay.addWidget(lst, 1)
        info = QLabel("")
        info.setObjectName("hint")
        lay.addWidget(info)

        def reload(select: str = ""):
            lst.clear()
            cats = self._categories()
            usage = self._category_usage()
            for c in cats:
                if c != "未分类":
                    lst.addItem(f"{c}（{int(usage.get(c, 0))} 题）")
                    lst.item(lst.count() - 1).setData(Qt.UserRole, c)
            if lst.count():
                row = 0
                if select:
                    for i in range(lst.count()):
                        if lst.item(i).data(Qt.UserRole) == select:
                            row = i
                            break
                lst.setCurrentRow(max(0, min(row, lst.count() - 1)))
            info.setText(f"当前共 {max(0, len(cats) - 1)} 个自定义分类；右侧外显最常用 4 个："
                         + "、".join(self._top_categories(4)))

        def add_cat():
            name, ok = QInputDialog.getText(dlg, "新增分类", "新分类名称：")
            name = (name or "").strip()
            if not ok or not name:
                return
            if name == "未分类" or name in self._categories():
                QMessageBox.information(dlg, "提示", f"分类「{name}」已存在")
                return
            self._add_category(name, refresh=True)
            reload(name)

        def rename_cat():
            it = lst.currentItem()
            if it is None:
                QMessageBox.information(dlg, "提示", "请先选择要编辑的分类")
                return
            old = it.data(Qt.UserRole)
            name, ok = QInputDialog.getText(dlg, "编辑分类", "分类名称：", text=old)
            name = (name or "").strip()
            if not ok or not name or name == old:
                return
            if name == "未分类" or name in self._categories():
                QMessageBox.information(dlg, "提示", f"分类「{name}」已存在")
                return
            self._rename_category(old, name, refresh=True)
            reload(name)

        def del_cat():
            it = lst.currentItem()
            if it is None:
                QMessageBox.information(dlg, "提示", "请先选择要删除的分类")
                return
            old = it.data(Qt.UserRole)
            if QMessageBox.question(dlg, "确认删除",
                                    f"删除分类「{old}」？\n该分类下的题目会改为「未分类」（题目本身不删除）。") != QMessageBox.Yes:
                return
            self._delete_category(old, refresh=True)
            reload()

        lst.itemDoubleClicked.connect(lambda *_: rename_cat())
        brow = QHBoxLayout()
        for text, slot in [("新增分类", add_cat), ("编辑分类", rename_cat), ("删除分类", del_cat)]:
            b = QPushButton(text)
            b.clicked.connect(slot)
            brow.addWidget(b)
        lay.addLayout(brow)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        bb.button(QDialogButtonBox.StandardButton.Close).setText("完成")
        bb.rejected.connect(dlg.reject)
        bb.accepted.connect(dlg.accept)
        lay.addWidget(bb)
        reload()
        if dlg.exec() == QDialog.Accepted:
            pass
        self._after_category_change()

    @staticmethod
    def _q_tooltip(q: dict) -> str:
        tags = "、".join(db.parse_question_tags(q.get("question_tags", ""))) or "未填"
        return (f"编号：No.{q.get('seq') or '?'}（按入库时间自动编号）\n"
                f"原题号：第 {q.get('number') or '?'} 题\n"
                f"来源：{q.get('source') or '拍照识别'}\n"
                f"分类：{q.get('category') or '未分类'}\n"
                f"题型标签：{tags}\n"
                f"错因标签：{q.get('tags') or '未标注'}\n"
                f"入库时间：{q.get('created_at') or ''}")

    def _new_notebook(self):
        name, ok = QInputDialog.getText(self, "新建错题本", "错题本名称：")
        if not ok or not name.strip():
            return
        subj, _ = QInputDialog.getText(self, "新建错题本", "学科（可留空）：")
        db.create_notebook(name.strip(), subj or "")
        self._refresh_notebooks()
        self.statusBar().showMessage(f"已创建错题本：{name}")

    def _rename_notebook(self):
        if not self.current_nb:
            return
        name, ok = QInputDialog.getText(self, "重命名错题本", "名称：", text=self.current_nb["name"])
        if ok and name.strip():
            db.rename_notebook(self.current_nb["id"], name.strip())
            self._refresh_notebooks()

    def _delete_notebook(self):
        if not self.current_nb or len(db.list_notebooks()) <= 1:
            QMessageBox.information(self, "提示", "至少保留一个错题本")
            return
        if QMessageBox.question(self, "确认删除",
                                f"删除「{self.current_nb['name']}」及其全部题目？") == QMessageBox.Yes:
            db.delete_notebook(self.current_nb["id"])
            self.current_nb = None
            self._refresh_notebooks()
            self.statusBar().showMessage("已删除错题本")

    def _refresh_questions(self, *_, select_id: str | None = None):
        if not hasattr(self, "q_list"):
            return
        prev = (self.q_list.currentItem().data(Qt.UserRole) or {}).get("id") if self.q_list.currentItem() else None
        keep_id = select_id or prev
        self.q_list.blockSignals(True)
        self.q_list.clear()
        nb_id = self.nb_selector.currentData()
        target_row = 0
        shown = total = 0
        if nb_id:
            all_qs = db.list_questions(nb_id)
            total = len(all_qs)
            qs = all_qs
            cat_f = self.q_cat_filter.currentText() if hasattr(self, "q_cat_filter") else "全部分类"
            tag_f = self.q_tag_filter.currentText() if hasattr(self, "q_tag_filter") else "全部题型"
            if cat_f and cat_f not in ("", "全部分类"):
                qs = [q for q in qs if (q.get("category") or "未分类") == cat_f]
            if tag_f and tag_f not in ("", "全部题型"):
                qs = [q for q in qs if tag_f in db.parse_question_tags(q.get("question_tags", ""))]
            mode = self.q_sort_combo.currentIndex() if hasattr(self, "q_sort_combo") else 0
            tag_order = self._tag_order() if hasattr(self, "_tag_order") else []
            qs = _sort_bank_questions(qs, mode, tag_order=tag_order, cat_order=self._categories())
            shown = len(qs)
            for q in qs:
                txt = (q["title_text"] or "（图片/纯几何图题）").replace("\n", " ")[:46]
                suffix = ""
                if mode == 3:
                    tags = db.parse_question_tags(q.get("question_tags", ""))
                    if tags:
                        tags = sorted(tags, key=lambda t: tag_order.index(t) if t in tag_order else 10 ** 6)
                        suffix = f"  【{'/'.join(tags)}】"
                item = QListWidgetItem(f"No.{q.get('seq') or '?'} · 第 {q['number'] or '?'} 题  {txt}{suffix}")
                item.setToolTip(self._q_tooltip(q))
                item.setData(Qt.UserRole, q)
                self.q_list.addItem(item)
                if keep_id and q["id"] == keep_id:
                    target_row = self.q_list.count() - 1
            if hasattr(self, "q_count_label"):
                if shown == 0 and total > 0:
                    self.q_count_label.setText("当前筛选条件下没有题目：可切换上方分类 / 题型筛选")
                else:
                    extra = []
                    if cat_f and cat_f not in ("", "全部分类"):
                        extra.append(f"分类「{cat_f}」")
                    if tag_f and tag_f not in ("", "全部题型"):
                        extra.append(f"题型「{tag_f}」")
                    mode_txt = {0: "编号升序", 1: "编号降序", 2: "最新入库",
                                3: "按题型分组", 4: "按分类分组"}.get(mode, "编号升序")
                    self.q_count_label.setText(f"显示 {shown} / {total} 道 · {mode_txt}"
                                               + (" · " + "、".join(extra) if extra else ""))
        self.q_list.blockSignals(False)
        if self.q_list.count() > 0:
            # 刷新后仍选中刚才那道题（编辑 / 删除后不会跳回第 1 题）
            self.q_list.setCurrentRow(max(0, min(target_row, self.q_list.count() - 1)))
            self._show_question_detail()
        else:
            self._clear_detail()
            self._show_question_detail()
        self._refresh_bank_pick()

    def _clear_detail(self):
        self.detail_cat_combo = None

        def _wipe(lay):
            while lay.count():
                it = lay.takeAt(0)
                sub = it.layout()
                if sub is not None:
                    _wipe(sub)
                w = it.widget()
                if w:
                    w.deleteLater()
        _wipe(self.detail_layout)

    @staticmethod
    def _chip_button(text: str, checked: bool) -> QPushButton:
        b = QPushButton(text)
        b.setCheckable(True)
        b.setChecked(checked)
        b.setCursor(Qt.PointingHandCursor)
        b.setStyleSheet(
            "QPushButton{padding:3px 9px;border-radius:10px;border:1px solid #cbd5e1;"
            "background:#f8fafc;color:#334155;}"
            "QPushButton:checked{background:#2563eb;border-color:#2563eb;color:#ffffff;}"
            "QPushButton:hover{border-color:#2563eb;}"
        )
        return b

    def _add_quick_group_row(self, title: str, items: list[str], active: set[str],
                             on_pick, add_text: str = "", on_add=None, max_w: int = 620):
        """在详情区添加一行自动换行的可点击分组标签（点击即保存）。"""
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        lbl = QLabel(title)
        lbl.setStyleSheet("font-weight:600; color:#334155;")
        lbl.setAlignment(Qt.AlignTop)
        row.addWidget(lbl)
        flow = QGridLayout()
        flow.setContentsMargins(0, 0, 0, 0)
        flow.setHorizontalSpacing(5)
        flow.setVerticalSpacing(5)
        line, col, used = 0, 0, 0
        for text in items:
            b = self._chip_button(text, text in active)
            w = max(46, len(text) * 14 + 24)
            if used + w > max_w and col > 0:
                line += 1
                col, used = 0, 0
            b.clicked.connect(lambda *_, t=text: on_pick(t))
            flow.addWidget(b, line, col)
            col += 1
            used += w
        if add_text and on_add:
            btn = QPushButton(add_text)
            btn.setFixedWidth(84)
            btn.setStyleSheet("QPushButton{padding:3px 6px;border:1px dashed #94a3b8;color:#1d4ed8;}")
            btn.clicked.connect(on_add)
            if used + 84 > max_w and col > 0:
                line += 1
                col, used = 0, 0
            flow.addWidget(btn, line, col)
        row.addLayout(flow, 1)
        self.detail_layout.addLayout(row)

    def _quick_set_category(self, cat: str):
        item = self.q_list.currentItem() if hasattr(self, "q_list") else None
        if not item:
            return
        q = item.data(Qt.UserRole)
        cat = (cat or "").strip() or "未分类"
        if cat != "未分类":
            self._remember_category(cat)
        db.update_question(q["id"], {"category": cat})
        self._refresh_questions(select_id=q["id"])
        self._refresh_print_list()
        self.statusBar().showMessage(f"已把当前题分类设为：{cat}")

    def _quick_add_category(self):
        name, ok = QInputDialog.getText(self, "新增题目分类", "分类名称：")
        if ok and name.strip():
            self._quick_set_category(name.strip())

    def _quick_toggle_question_tag(self, tag: str):
        item = self.q_list.currentItem() if hasattr(self, "q_list") else None
        if not item:
            return
        q = item.data(Qt.UserRole)
        cur = set(db.parse_question_tags(q.get("question_tags", "")))
        if tag in cur:
            cur.remove(tag)
        else:
            cur.add(tag)
        db.update_question(q["id"], {"question_tags": db.join_question_tags(cur)})
        self._refresh_questions(select_id=q["id"])
        self._refresh_print_list()
        self.statusBar().showMessage(f"已更新题型标签：{'、'.join(sorted(cur)) or '无'}")

    def _add_category_quick_group(self, q: dict):
        """错题本详情：分类改为「常用 4 个外显 + 全部分类下拉 + 新增/编辑/删除」。"""
        active = (q.get("category") or "未分类").strip() or "未分类"
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        lbl = QLabel("分类：")
        lbl.setStyleSheet("font-weight:600; color:#334155;")
        lbl.setAlignment(Qt.AlignTop)
        row.addWidget(lbl)
        flow = QGridLayout()
        flow.setContentsMargins(0, 0, 0, 0)
        flow.setHorizontalSpacing(5)
        flow.setVerticalSpacing(5)
        top = self._top_categories(4)
        for col, text in enumerate(top):
            b = self._chip_button(text, text == active)
            b.setToolTip("最常用分类（按题目数量排序）：点击即把当前题归入该分类")
            b.clicked.connect(lambda *_, t=text: self._quick_set_category(t))
            flow.addWidget(b, 0, col)
        btn_new = QPushButton("＋新分类")
        btn_new.setStyleSheet("QPushButton{padding:3px 6px;border:1px dashed #94a3b8;color:#1d4ed8;}")
        btn_new.clicked.connect(lambda *_: self._quick_add_category())
        flow.addWidget(btn_new, 0, len(top))
        btn_mng = QPushButton("编辑/删除分类…")
        btn_mng.setToolTip("打开分类管理：新增、编辑（重命名）、删除分类")
        btn_mng.clicked.connect(lambda *_: self._manage_categories())
        flow.addWidget(btn_mng, 0, len(top) + 1)
        flow.setColumnStretch(len(top) + 2, 1)
        row.addLayout(flow, 1)
        self.detail_layout.addLayout(row)
        tip = QLabel("外显最常用 4 个：「" + "」「".join(top) + "」；其余分类可在下方下拉列表选择（点选即保存）：")
        tip.setObjectName("hint")
        tip.setWordWrap(True)
        self.detail_layout.addWidget(tip)
        row2 = QHBoxLayout()
        row2.setContentsMargins(0, 0, 0, 0)
        row2.addWidget(QLabel("全部分类："))
        cb = QComboBox()
        cb.setEditable(False)
        cb.addItems(self._categories())
        idx = cb.findText(active)
        cb.setCurrentIndex(idx if idx >= 0 else 0)
        cb.setToolTip("全部题目分类（下拉选择，点选即保存到当前题）")
        cb.currentTextChanged.connect(lambda text, _cb=cb: self._quick_set_category(text) if text else None)
        self.detail_cat_combo = cb
        row2.addWidget(cb, 1)
        self.detail_layout.addLayout(row2)

    def _show_question_detail(self):
        if not hasattr(self, "detail_layout"):
            return
        self._clear_detail()
        item = self.q_list.currentItem()
        if not item:
            return
        q = item.data(Qt.UserRole)
        path = q["enhanced_path"] or q["image_path"]
        if path and os.path.exists(path):
            lbl = QLabel()
            pix = QPixmap(path)
            if not pix.isNull():
                lbl.setPixmap(pix.scaledToWidth(min(540, max(200, pix.width())), Qt.SmoothTransformation))
            self.detail_layout.addWidget(lbl)
        info = QLabel(f"编号：No.{q.get('seq') or '?'}    原题号：第 {q['number']} 题\n"
                      f"来源：{q['source'] or '拍照识别'}    错因：{q['tags'] or '未标注'}    "
                      f"入库时间：{(q.get('created_at') or '')[:19]}")
        info.setWordWrap(True)
        self.detail_layout.addWidget(info)
        self.detail_layout.addWidget(QLabel("快速分组（点选即时保存，无需打开「编辑题目」）："))
        self._add_category_quick_group(q)
        self._add_quick_group_row("题型标签：", self._all_question_tags(),
                                  set(db.parse_question_tags(q.get("question_tags", ""))),
                                  self._quick_toggle_question_tag, "＋自定义",
                                  lambda: self._add_custom_question_tag("bank"))
        self.detail_layout.addWidget(QLabel("识别并重排后的题目文字 / LaTeX："))
        te = QTextEdit()
        body = format_choices(q["title_text"] or "", line_units=112)
        te.setPlainText((body + ("\n" + q["latex_text"] if q["latex_text"] else "")).strip())
        te.setReadOnly(True)
        te.setMinimumHeight(110)
        self.detail_layout.addWidget(te)
        # v4.1.1：附图置于题干文字下方
        figs = [fp for fp in db.load_figure_paths(q) if fp and os.path.exists(fp)]
        if figs:
            self.detail_layout.addWidget(QLabel(f"绑定附图（{len(figs)} 张，位于题干下方；生成打印版 / 导出时默认带图）："))
            for fp in figs:
                fl = QLabel()
                fpix = QPixmap(fp)
                if not fpix.isNull():
                    fl.setPixmap(fpix.scaledToWidth(min(440, max(160, fpix.width())), Qt.SmoothTransformation))
                    self.detail_layout.addWidget(fl)
                frow = QHBoxLayout()
                frow.addWidget(QLabel(Path(fp).name))
                frow.addStretch()
                b_rm = QPushButton("移除此图")
                b_rm.clicked.connect(lambda _=False, qid=q["id"], path=fp: self._remove_question_figure(qid, path))
                frow.addWidget(b_rm)
                self.detail_layout.addLayout(frow)
        self.detail_layout.addStretch()

    def _edit_question(self):
        item = self.q_list.currentItem()
        if not item:
            QMessageBox.information(self, "提示", "请先在列表中选择一道题目")
            return
        q = item.data(Qt.UserRole)
        dlg = QDialog(self)
        dlg.setWindowTitle(f"编辑题目 · 第 {q.get('number') or '?'} 题")
        dlg.resize(640, 560)
        dlg.setMinimumSize(520, 460)
        f = QFormLayout(dlg)
        f.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        img_p = q["enhanced_path"] or q["image_path"]
        if img_p and os.path.exists(img_p):
            pix = QPixmap(img_p)
            if not pix.isNull():
                il = QLabel()
                il.setPixmap(pix.scaledToWidth(min(360, max(180, pix.width())), Qt.SmoothTransformation))
                f.addRow("原题图片", il)
        e_num = QLineEdit(str(q["number"] or ""))
        e_text = QTextEdit(str(q["title_text"] or ""))
        e_text.setMinimumHeight(160)
        e_text.setAcceptRichText(False)
        e_latex = QTextEdit(str(q["latex_text"] or ""))
        e_latex.setMinimumHeight(70)
        e_latex.setAcceptRichText(False)
        e_src = QLineEdit(str(q["source"] or ""))
        e_src.setPlaceholderText("选填，如：2026 秋 期末试卷 / 数学练习册 P12")
        e_cat = QComboBox()
        e_cat.setEditable(False)
        e_cat.addItems(self._categories())
        _ec_idx = e_cat.findText(str(q.get("category") or "未分类"))
        e_cat.setCurrentIndex(_ec_idx if _ec_idx >= 0 else 0)
        e_cat.setToolTip("从下拉列表选择分类（新增 / 编辑 / 删除分类请在错题本右侧点「编辑/删除分类…」或第④步「管理分类…」）")
        cur_qtags = set(db.parse_question_tags(q.get("question_tags", "")))
        tag_w = QWidget()
        tag_lay = QHBoxLayout(tag_w)
        tag_lay.setContentsMargins(0, 0, 0, 0)
        tag_lay.setSpacing(5)
        e_tag_checks: dict[str, QCheckBox] = {}
        for tag in self._all_question_tags():
            cb = QCheckBox(tag)
            cb.setChecked(tag in cur_qtags)
            e_tag_checks[tag] = cb
            tag_lay.addWidget(cb)

        def _add_tag_in_edit():
            t = self._add_custom_question_tag("")
            if t and t not in e_tag_checks:
                cb = QCheckBox(t)
                cb.setChecked(True)
                e_tag_checks[t] = cb
                tag_lay.insertWidget(tag_lay.count() - 1, cb)

        btn_e_tag = QPushButton("＋自定义")
        btn_e_tag.setFixedWidth(78)
        btn_e_tag.clicked.connect(_add_tag_in_edit)
        tag_lay.addWidget(btn_e_tag)
        tag_lay.addStretch()
        e_tag = QLineEdit(str(q["tags"] or ""))
        f.addRow("题号", e_num)
        f.addRow("题干文字", e_text)
        f.addRow("LaTeX 公式", e_latex)
        f.addRow("来源", e_src)
        f.addRow("分类", e_cat)
        f.addRow("题型标签", tag_w)
        f.addRow("错因标签", e_tag)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.button(QDialogButtonBox.StandardButton.Ok).setText("保存修改")
        bb.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")
        bb.accepted.connect(dlg.accept)
        bb.rejected.connect(dlg.reject)
        f.addRow(bb)
        e_text.setFocus()
        if dlg.exec() == QDialog.Accepted:
            cat = e_cat.currentText().strip() or "未分类"
            if cat != "未分类":
                self._remember_category(cat)
            new_fields = {"number": e_num.text().strip(),
                          "title_text": e_text.toPlainText().strip(),
                          "latex_text": e_latex.toPlainText().strip(),
                          "source": e_src.text().strip(),
                          "category": cat,
                          "question_tags": db.join_question_tags(
                              [t for t, cb in e_tag_checks.items() if cb.isChecked()]),
                          "tags": e_tag.text().strip()}
            db.update_question(q["id"], new_fields)
            self._refresh_questions(select_id=q["id"])
            self._refresh_print_list()
            self._update_print_count()
            self.statusBar().showMessage(f"已保存第 {new_fields['number'] or '?'} 题的修改")

    def _delete_question(self):
        item = self.q_list.currentItem()
        if item and QMessageBox.question(self, "确认", "删除这道错题？\n删除后同错题本中后续题目编号自动往前递补。") == QMessageBox.Yes:
            q = item.data(Qt.UserRole)
            seq = q.get("seq")
            db.delete_question(q["id"])
            self._refresh_notebooks()
            self.statusBar().showMessage(f"已删除 No.{seq or '?'} 错题，同错题本后续编号已自动往前递补")

    # ---------- v4.4.0 错题移动：把一个错题本里的题目（可批量）移动到另一个错题本 ----------
    def _q_list_menu(self, pos):
        """错题本管理页题目列表右键菜单。"""
        if not hasattr(self, "q_list"):
            return
        it = self.q_list.itemAt(pos)
        if it is not None:
            self.q_list.setCurrentItem(it)
        menu = QMenu(self)
        menu.addAction("编辑题目…", lambda: self._edit_question())
        menu.addAction("移动到其他错题本…", lambda: self._move_question_dialog())
        menu.addAction("增加附图…", lambda: self._add_question_figures())
        menu.addAction("加入组卷", lambda: self._add_current_q_to_paper())
        menu.addSeparator()
        menu.addAction("删除题目", lambda: self._delete_question())
        menu.exec(self.q_list.viewport().mapToGlobal(pos))

    def _build_move_dialog(self):
        """构建「移动题目到其他错题本」对话框；来源 = 当前错题本，默认勾选列表里当前选中的题目。"""
        nb_id = self.nb_selector.currentData() if hasattr(self, "nb_selector") else None
        cur_nb = self.current_nb or {}
        if not nb_id:
            return None
        qs = db.list_questions(nb_id)
        others = [nb for nb in db.list_notebooks() if nb["id"] != nb_id]
        if not qs or not others:
            return None
        cur_item = self.q_list.currentItem() if hasattr(self, "q_list") else None
        cur_q = cur_item.data(Qt.UserRole) if cur_item else None
        cur_qid = (cur_q or {}).get("id") or ""
        dlg = QDialog(self)
        dlg.setWindowTitle("移动题目到其他错题本")
        dlg.resize(600, 540)
        dlg.setMinimumSize(480, 420)
        v = QVBoxLayout(dlg)
        head = QLabel(f"来源错题本：{cur_nb.get('name', '')}（共 {len(qs)} 题）\n"
                      "勾选要移动的题目 → 选择目标错题本 → 点「移动」。")
        head.setWordWrap(True)
        v.addWidget(head)
        sel_bar = QHBoxLayout()
        btn_all = QPushButton("全选")
        btn_none = QPushButton("全不选")
        sel_bar.addWidget(btn_all)
        sel_bar.addWidget(btn_none)
        sel_label = QLabel("")
        sel_label.setObjectName("hint")
        sel_bar.addWidget(sel_label)
        sel_bar.addStretch()
        v.addLayout(sel_bar)
        qlist = QListWidget()
        for q in qs:
            txt = (q["title_text"] or "（图片/纯几何图题）").replace("\n", " ")[:46]
            it = QListWidgetItem(f"No.{q.get('seq') or '?'} · 第 {q['number'] or '?'} 题  {txt}")
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked if q["id"] == cur_qid else Qt.Unchecked)
            it.setData(Qt.UserRole, q)
            qlist.addItem(it)
        v.addWidget(qlist, 1)
        trow = QHBoxLayout()
        trow.addWidget(QLabel("移动到："))
        combo = QComboBox()
        for nb in others:
            combo.addItem(f"{nb['name']}（{nb.get('count', 0)} 题）", nb["id"])
        trow.addWidget(combo, 1)
        v.addLayout(trow)
        tip = QLabel("移动后：题目内容、分类、题型标签、错因、附图随题一起走；在目标错题本末尾按原顺序连续编号，"
                     "来源错题本中后续题目编号自动往前递补。")
        tip.setObjectName("hint")
        tip.setWordWrap(True)
        v.addWidget(tip)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.button(QDialogButtonBox.StandardButton.Ok).setText("移动")
        bb.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")
        bb.accepted.connect(self._on_move_dialog_accept)
        bb.rejected.connect(dlg.reject)
        v.addWidget(bb)
        # 保存引用，供确认逻辑与回归测试使用
        self.move_dlg = dlg
        self.move_list = qlist
        self.move_target_combo = combo
        self.move_sel_label = sel_label
        self.move_btn_all = btn_all
        self.move_btn_none = btn_none
        self.move_btn_ok = bb.button(QDialogButtonBox.StandardButton.Ok)
        self.move_btn_cancel = bb.button(QDialogButtonBox.StandardButton.Cancel)

        def _refresh_sel(*_a):
            n = sum(1 for i in range(qlist.count()) if qlist.item(i).checkState() == Qt.Checked)
            sel_label.setText(f"已勾选 {n} / {qlist.count()} 道")

        def _set_all(state):
            qlist.blockSignals(True)
            for i in range(qlist.count()):
                qlist.item(i).setCheckState(state)
            qlist.blockSignals(False)
            _refresh_sel()

        btn_all.clicked.connect(lambda *_: _set_all(Qt.Checked))
        btn_none.clicked.connect(lambda *_: _set_all(Qt.Unchecked))
        qlist.itemChanged.connect(_refresh_sel)
        _refresh_sel()
        return dlg

    def _move_question_dialog(self):
        """错题本管理页「移动题目」入口：弹出对话框选择题目与目标错题本。"""
        nb_id = self.nb_selector.currentData() if hasattr(self, "nb_selector") else None
        if not nb_id:
            return
        if not db.list_questions(nb_id):
            QMessageBox.information(self, "提示", "当前错题本还没有题目，无法移动。")
            return
        if not [nb for nb in db.list_notebooks() if nb["id"] != nb_id]:
            QMessageBox.information(self, "提示", "还没有其他错题本。\n请先点「新建」创建一个错题本，再回来移动题目。")
            return
        dlg = self._build_move_dialog()
        if dlg is None:
            return
        try:
            dlg.exec()
        finally:
            self.move_dlg = None

    def _on_move_dialog_accept(self):
        """对话框点「移动」：收集勾选的题目，调用 _move_questions_to 执行。"""
        dlg = getattr(self, "move_dlg", None)
        if dlg is None:
            return
        qids = []
        for i in range(self.move_list.count()):
            it = self.move_list.item(i)
            if it.checkState() == Qt.Checked:
                qids.append((it.data(Qt.UserRole) or {}).get("id"))
        qids = [x for x in qids if x]
        if not qids:
            QMessageBox.information(self, "提示", "请至少勾选一道要移动的题目。")
            return
        tid = self.move_target_combo.currentData()
        res = self._move_questions_to(tid, qids)
        if res is not None and res.get("moved", 0):
            dlg.accept()

    def _move_questions_to(self, target_nb_id: str, qids: list[str]):
        """执行移动：写库 → 刷新错题本计数 / 题目列表 / 组卷列表 → 提示结果。"""
        qids = [x for x in (qids or []) if x]
        if not qids:
            return None
        src_nb = dict(self.current_nb or {})
        try:
            res = db.move_questions(qids, target_nb_id)
        except Exception as exc:
            QMessageBox.warning(self, "移动失败", str(exc))
            return None
        moved = int(res.get("moved") or 0)
        tgt = db.get_notebook(target_nb_id) or {}
        tgt_name = tgt.get("name", "")
        self._refresh_notebooks()
        self._refresh_print_list()
        self._update_print_count()
        if not moved:
            QMessageBox.information(self, "提示", "没有可移动的题目（勾选的题目已经在该错题本中）。")
            return res
        src_left = len(db.list_questions(src_nb.get("id") or "")) if src_nb.get("id") else 0
        tgt_total = len(db.list_questions(target_nb_id))
        self.statusBar().showMessage(
            f"已移动 {moved} 道题到「{tgt_name}」；来源错题本剩余 {src_left} 题，编号已自动往前递补")
        QMessageBox.information(
            self, "移动完成",
            f"已将 {moved} 道题移动到「{tgt_name}」，在目标错题本末尾连续编号（现共 {tgt_total} 题）。\n"
            f"来源错题本「{src_nb.get('name', '')}」剩余 {src_left} 题，编号已自动往前递补。")
        return res

    def _resequence_current_notebook(self):
        """按当前顺序重新给当前错题本连续编号 1..N（补齐删除后的空号 / 修正导入造成的跳号）。"""
        nb_id = self.nb_selector.currentData() if hasattr(self, "nb_selector") else None
        if not nb_id and getattr(self, "current_nb", None):
            nb_id = self.current_nb.get("id")
        if not nb_id:
            return
        changed = db.resequence_questions(nb_id)
        self._refresh_notebooks()
        self.statusBar().showMessage(
            f"已重新排序：当前错题本 {len(db.list_questions(nb_id))} 道题按 1..N 连续编号"
            + (f"（调整了 {changed} 道题的编号）" if changed else "（编号本来就是连续的）"))

    def _resequence_bank_pick(self):
        """组卷页左侧「重新排序」：重排编号并刷新左侧题库列表（保持当前勾选）。"""
        self._resequence_current_notebook()
        if hasattr(self, "bank_pick_list"):
            self._refresh_bank_pick()

    def _export_backup(self):
        p, _ = QFileDialog.getSaveFileName(self, "导出错题本备份", "cuoti_backup.json", "JSON (*.json)")
        if p:
            db.export_backup(p)
            QMessageBox.information(self, "完成", "备份已导出")

    def _import_backup(self):
        p, _ = QFileDialog.getOpenFileName(self, "导入备份", "", "JSON (*.json)")
        if not p:
            return
        import json
        try:
            total = len(json.loads(Path(p).read_text(encoding="utf-8")).get("questions", []))
        except Exception:
            total = 0
        n1, n2, n3 = db.import_backup(p)
        self._refresh_notebooks()
        msg = f"备份中共有 {total} 道题目；本次导入 {n1} 个错题本、{n2} 道题目"
        if n3:
            msg += f"\n查重提示：有 {n3} 道题目与错题本中已有题目重复，已自动跳过（未重复录入）。"
        if total and n2 == 0 and not n3:
            msg += "\n（这些题目可能此前已导入，请确认备份内容。）"
        QMessageBox.information(self, "导入完成", msg)

    # ===================== v4.3.0 坚果云备份（WebDAV） =====================
    def _cloud_ensure_device(self) -> str:
        """本机设备标识：首次使用时生成 8 位十六进制并保存到设置。"""
        did = str(self.settings.get("jianguoyun_device_id") or "").strip()
        if not did or not all(c.isalnum() or c in "-_" for c in did):
            did = uuid.uuid4().hex[:8]
            self.settings["jianguoyun_device_id"] = did
            try:
                save_settings({"jianguoyun_device_id": did})
            except Exception:
                pass
        return did

    def _cloud_collect_settings(self) -> dict:
        """从云备份对话框输入框收集设置（应用密码加密成 settings.json 存储格式）。"""
        if not hasattr(self, "cloud_edit_url"):
            keys = ("jianguoyun_url", "jianguoyun_user", "jianguoyun_app_pwd", "jianguoyun_dir",
                    "jianguoyun_keep", "jianguoyun_auto_backup")
            return {k: self.settings.get(k) for k in keys}
        return {
            "jianguoyun_url": self.cloud_edit_url.text().strip() or cloud_backup.DEFAULT_BASE_URL,
            "jianguoyun_user": self.cloud_edit_user.text().strip(),
            "jianguoyun_app_pwd": cloud_backup.encode_secret(self.cloud_edit_pwd.text().strip()),
            "jianguoyun_dir": cloud_backup.normalize_remote_dir(self.cloud_edit_dir.text()),
            "jianguoyun_keep": max(1, min(200, int(self.cloud_spin_keep.value()))),
            "jianguoyun_auto_backup": bool(self.cloud_chk_auto.isChecked()),
        }

    def _cloud_apply_settings(self, show_msg: bool = False) -> dict:
        """把云备份对话框当前内容写入设置（含加密密码），返回可直接交给 cloud_backup 的设置字典。"""
        data = self._cloud_collect_settings()
        data["jianguoyun_device_id"] = self._cloud_ensure_device()
        self.settings.update(data)
        try:
            save_settings(data)
        except Exception:
            pass
        if show_msg:
            self._cloud_status("✅ 设置已保存（应用密码用本机 Windows 凭据加密存储，不会明文写入配置文件）")
        self._cloud_update_last_label()
        return data

    def _cloud_update_last_label(self):
        did = self._cloud_ensure_device()
        remote = f"{cloud_backup.normalize_remote_dir(self.settings.get('jianguoyun_dir'))}/devices/{did}/"
        last = str(self.settings.get("jianguoyun_last_backup") or "").strip()
        for name, text in (
            ("cloud_device_label", f"设备标识：{did}（主机 {socket.gethostname()}）　远端目录：{remote}"),
            ("cloud_last_label", f"上次备份：{last or '尚未备份'}"),
        ):
            w = getattr(self, name, None)
            if w is not None:
                try:
                    w.setText(text)
                except Exception:
                    pass

    def _cloud_status(self, text: str, error: bool = False):
        lbl = getattr(self, "cloud_status_label", None)
        if lbl is not None:
            try:
                lbl.setStyleSheet("color:#b91c1c; font-weight:600;" if error else "color:#166534;")
                lbl.setText(text)
            except Exception:
                pass
        try:
            self.statusBar().showMessage(text.replace("\n", " ")[:220])
        except Exception:
            pass

    def _cloud_set_busy(self, busy: bool, msg: str = ""):
        for name in ("btn_cloud_test", "btn_cloud_save", "btn_cloud_upload", "btn_cloud_restore"):
            b = getattr(self, name, None)
            if b is not None:
                try:
                    b.setEnabled(not busy)
                except Exception:
                    pass
        if msg:
            self._cloud_status(msg)

    def _run_cloud_task(self, label: str, fn, on_ok):
        """后台线程执行坚果云操作，完成后在主线程回调 on_ok(结果)；失败弹窗提示。"""
        self._cloud_set_busy(True, f"⏳ {label}中，请稍候…")
        task = CloudTask(fn, self)
        self._cloud_tasks = [t for t in getattr(self, "_cloud_tasks", []) if t.isRunning()]
        self._cloud_tasks.append(task)

        def _done(ok, err, res):
            self._cloud_set_busy(False)
            if ok:
                try:
                    on_ok(res)
                except Exception as exc:  # noqa: BLE001
                    self._cloud_task_failed(label, f"{type(exc).__name__}: {exc}")
            else:
                self._cloud_task_failed(label, err)

        task.done.connect(_done)
        task.start()

    def _cloud_task_failed(self, label: str, err: str):
        msg = f"❌ {label}失败：{err}"
        self._cloud_status(msg, error=True)
        QMessageBox.warning(self, f"坚果云备份 · {label}失败", str(err))

    def _cloud_open_site(self, *_args):
        QDesktopServices.openUrl(QUrl("https://www.jianguoyun.com/"))

    def _cloud_test(self, *_args):
        cfg = self._cloud_apply_settings()
        self._run_cloud_task(
            "测试连接", lambda: cloud_backup.test_connection(cfg),
            lambda res: self._cloud_status(f"✅ {res}"))

    def _cloud_save(self, *_args):
        self._cloud_apply_settings(show_msg=True)

    def _cloud_upload(self, *_args):
        cfg = self._cloud_apply_settings()
        keep = int(cfg.get("jianguoyun_keep") or cloud_backup.DEFAULT_KEEP)
        self._run_cloud_task(
            "上传备份", lambda: cloud_backup.upload_backup(cfg, keep=keep), self._cloud_on_upload_ok)

    def _cloud_on_upload_ok(self, res: dict):
        last = str(res.get("uploaded_at") or "")
        self.settings["jianguoyun_last_backup"] = last
        try:
            save_settings({"jianguoyun_last_backup": last})
        except Exception:
            pass
        self._cloud_update_last_label()
        mb = (res.get("size") or 0) / 1024 / 1024
        msg = (f"已备份到坚果云：{res.get('notebooks', 0)} 个错题本 / {res.get('questions', 0)} 道题"
               f"（{mb:.2f} MB，{last}）")
        if res.get("pruned"):
            msg += f"；已自动清理 {res['pruned']} 份旧备份"
        self._cloud_status(f"✅ {msg}\n远端路径：{res.get('path', '')}")
        QMessageBox.information(self, "坚果云备份完成",
                                f"{msg}\n\n远端路径：{res.get('path', '')}\n"
                                "换电脑 / 重装后在「从云端恢复…」里选这份备份即可找回题库。")

    def _cloud_restore(self, *_args):
        cfg = self._cloud_apply_settings()
        self._run_cloud_task("读取云端备份列表", lambda: cloud_backup.list_remote_backups(cfg),
                             self._cloud_on_list_ok)

    def _cloud_on_list_ok(self, entries: list):
        entries = list(entries or [])
        if not entries:
            self._cloud_status("云端还没有备份：请先点「立即上传备份」创建第一份云端备份。")
            QMessageBox.information(self, "从云端恢复", "云端还没有找到备份文件。\n请先点「立即上传备份」创建第一份云端备份。")
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("从坚果云恢复备份")
        dlg.setMinimumWidth(560)
        v = QVBoxLayout(dlg)
        tip = QLabel(f"云端共找到 {len(entries)} 份备份（最新在前）。选择一份恢复到本地题库："
                     "与本地合并，已存在的题目自动跳过，不覆盖本地修改。")
        tip.setWordWrap(True)
        tip.setObjectName("hint")
        v.addWidget(tip)
        lst = QListWidget()
        for e in entries:
            tag = "本机" if e.get("is_current") else "其他设备"
            mb = (e.get("size") or 0) / 1024 / 1024
            it = QListWidgetItem(f"{e.get('time_text') or e.get('name')}　|　{tag} {e.get('device')}　|　{mb:.2f} MB")
            it.setData(Qt.UserRole, e)
            lst.addItem(it)
        lst.setCurrentRow(0)
        v.addWidget(lst, 1)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.button(QDialogButtonBox.StandardButton.Ok).setText("恢复所选备份")
        bb.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")
        bb.accepted.connect(dlg.accept)
        bb.rejected.connect(dlg.reject)
        v.addWidget(bb)
        if dlg.exec() != QDialog.Accepted or not lst.currentItem():
            return
        entry = lst.currentItem().data(Qt.UserRole)
        if QMessageBox.question(
                self, "确认从云端恢复",
                f"将把云端备份恢复到本地题库：\n{entry.get('path')}\n\n"
                "恢复方式为「合并」：同一错题本里没有的题目才会新增，已存在的题目自动跳过（不会覆盖本地修改）。\n继续？"
        ) != QMessageBox.Yes:
            return
        cfg = self._cloud_apply_settings()
        path = entry.get("path", "")
        self._run_cloud_task("下载并恢复备份", lambda: cloud_backup.restore_backup(cfg, path),
                             self._cloud_on_restore_ok)

    def _cloud_on_restore_ok(self, res: dict):
        try:
            self._refresh_notebooks()
        except Exception:
            pass
        msg = (f"已从坚果云恢复：备份共 {res.get('total', 0)} 道题；本次新增 {res.get('notebooks', 0)} 个错题本、"
               f"{res.get('questions', 0)} 道题目")
        if res.get("duplicates"):
            msg += f"\n查重提示：有 {res['duplicates']} 道题与本地已有题目重复，已自动跳过。"
        self._cloud_status("✅ " + msg.replace("\n", " "))
        QMessageBox.information(self, "恢复完成", msg)

    def _cloud_backup_dialog(self, *_args):
        dlg = self._cloud_build_dialog()
        dlg.exec()

    def _cloud_build_dialog(self) -> QDialog:
        """构建坚果云备份对话框（独立函数便于无头测试检查控件与默认值）。"""
        did = self._cloud_ensure_device()
        s = self.settings
        dlg = QDialog(self)
        dlg.setWindowTitle("坚果云备份（WebDAV）")
        dlg.setMinimumWidth(620)
        self._cloud_dlg = dlg
        v = QVBoxLayout(dlg)
        tip = QLabel(
            "把整个题库（错题本 + 题目 + 题干 / 附图）备份到自己的坚果云。\n"
            "应用密码获取：浏览器登录坚果云 → 账户信息 → 安全选项 → 第三方应用管理 →「添加应用密码」，"
            "把生成的密码填在下面（不是坚果云登录密码）。")
        tip.setWordWrap(True)
        tip.setObjectName("hint")
        v.addWidget(tip)

        f = QFormLayout()
        self.cloud_edit_url = QLineEdit(str(s.get("jianguoyun_url") or cloud_backup.DEFAULT_BASE_URL))
        self.cloud_edit_url.setPlaceholderText(cloud_backup.DEFAULT_BASE_URL)
        f.addRow("服务器地址", self.cloud_edit_url)
        self.cloud_edit_user = QLineEdit(str(s.get("jianguoyun_user") or ""))
        self.cloud_edit_user.setPlaceholderText("坚果云账号（邮箱）")
        f.addRow("账号（邮箱）", self.cloud_edit_user)
        pwd_row = QHBoxLayout()
        self.cloud_edit_pwd = QLineEdit(cloud_backup.decode_secret(str(s.get("jianguoyun_app_pwd") or "")))
        self.cloud_edit_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        self.cloud_edit_pwd.setPlaceholderText("坚果云「应用密码」（非登录密码）")
        pwd_row.addWidget(self.cloud_edit_pwd, 1)
        self.cloud_chk_show_pwd = QCheckBox("显示密码")
        self.cloud_chk_show_pwd.toggled.connect(lambda on: self.cloud_edit_pwd.setEchoMode(
            QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password))
        pwd_row.addWidget(self.cloud_chk_show_pwd)
        f.addRow("应用密码", pwd_row)
        self.cloud_edit_dir = QLineEdit(cloud_backup.normalize_remote_dir(
            s.get("jianguoyun_dir") or cloud_backup.DEFAULT_REMOTE_DIR))
        self.cloud_edit_dir.setToolTip("坚果云 dav 根下的备份目录；每台设备的备份分别存放在「该目录/devices/<设备标识>/」下")
        f.addRow("远端目录", self.cloud_edit_dir)
        opt_row = QHBoxLayout()
        opt_row.addWidget(QLabel("保留份数"))
        self.cloud_spin_keep = QSpinBox()
        self.cloud_spin_keep.setRange(1, 200)
        self.cloud_spin_keep.setValue(max(1, min(200, int(s.get("jianguoyun_keep") or cloud_backup.DEFAULT_KEEP))))
        self.cloud_spin_keep.setToolTip("云端每台设备最多保留多少份历史备份，上传新备份后自动清理更旧的")
        opt_row.addWidget(self.cloud_spin_keep)
        self.cloud_chk_auto = QCheckBox("退出程序时自动备份")
        self.cloud_chk_auto.setChecked(bool(s.get("jianguoyun_auto_backup")))
        self.cloud_chk_auto.setToolTip("关闭程序时自动上传一份最新备份（网络失败不影响退出；需先填好账号与应用密码）")
        opt_row.addWidget(self.cloud_chk_auto)
        opt_row.addStretch()
        f.addRow("自动备份", opt_row)
        v.addLayout(f)

        self.cloud_device_label = QLabel("")
        self.cloud_device_label.setObjectName("hint")
        self.cloud_device_label.setWordWrap(True)
        v.addWidget(self.cloud_device_label)

        row = QHBoxLayout()
        self.btn_cloud_test = QPushButton("测试连接")
        self.btn_cloud_test.clicked.connect(self._cloud_test)
        row.addWidget(self.btn_cloud_test)
        self.btn_cloud_save = QPushButton("保存设置")
        self.btn_cloud_save.clicked.connect(self._cloud_save)
        row.addWidget(self.btn_cloud_save)
        self.btn_cloud_open = QPushButton("打开坚果云（获取应用密码）")
        self.btn_cloud_open.clicked.connect(self._cloud_open_site)
        row.addWidget(self.btn_cloud_open)
        row.addStretch()
        v.addLayout(row)

        row2 = QHBoxLayout()
        self.btn_cloud_upload = QPushButton("立即上传备份")
        self.btn_cloud_upload.setObjectName("primary")
        self.btn_cloud_upload.setToolTip("导出整库备份（内嵌图片）并上传到坚果云；远端保留最新 N 份，旧备份自动清理")
        self.btn_cloud_upload.clicked.connect(self._cloud_upload)
        row2.addWidget(self.btn_cloud_upload)
        self.btn_cloud_restore = QPushButton("从云端恢复…")
        self.btn_cloud_restore.setToolTip("列出本机与其他设备上传到坚果云的备份，选择一份合并恢复到本地题库")
        self.btn_cloud_restore.clicked.connect(self._cloud_restore)
        row2.addWidget(self.btn_cloud_restore)
        row2.addStretch()
        v.addLayout(row2)

        self.cloud_last_label = QLabel("")
        self.cloud_last_label.setStyleSheet("color:#334155;")
        v.addWidget(self.cloud_last_label)
        self.cloud_status_label = QLabel(
            "就绪：先点「测试连接」，成功后点「立即上传备份」；换电脑 / 重装后用「从云端恢复…」找回题库。")
        self.cloud_status_label.setWordWrap(True)
        self.cloud_status_label.setStyleSheet("color:#166534;")
        v.addWidget(self.cloud_status_label)

        self._cloud_update_last_label()

        def _on_closed(*_a):
            # 关闭对话框时自动保存当前填写的连接设置，避免忘记点「保存设置」丢失
            try:
                if getattr(self, "_cloud_dlg", None) is dlg:
                    self._cloud_apply_settings(show_msg=False)
                    self._cloud_dlg = None
            except Exception:
                pass

        dlg.finished.connect(_on_closed)
        return dlg

    def _cloud_auto_backup_on_exit(self, timeout: float = 25.0):
        """退出程序时的自动云备份：后台线程上传并等待至多 timeout 秒，失败静默不影响退出。"""
        cfg = dict(self.settings)
        if not str(cfg.get("jianguoyun_user") or "").strip() or not str(cfg.get("jianguoyun_app_pwd") or "").strip():
            return
        self.statusBar().showMessage("正在自动备份到坚果云，请稍候…")
        try:
            QApplication.processEvents()
        except Exception:
            pass
        box: dict = {}

        def _job():
            try:
                box["res"] = cloud_backup.upload_backup(cfg, keep=int(cfg.get("jianguoyun_keep") or cloud_backup.DEFAULT_KEEP))
            except Exception as exc:  # noqa: BLE001
                box["err"] = str(exc)

        t = threading.Thread(target=_job, daemon=True)
        t.start()
        t.join(timeout)
        if "res" in box:
            self.settings["jianguoyun_last_backup"] = box["res"].get("uploaded_at", "")
            try:
                save_settings({"jianguoyun_last_backup": self.settings["jianguoyun_last_backup"]})
            except Exception:
                pass
        elif "err" in box:
            try:
                self.statusBar().showMessage(f"自动备份失败：{box['err']}")
            except Exception:
                pass

    def closeEvent(self, event):
        try:
            if (not self._closing and not self._selftest and self.settings.get("jianguoyun_auto_backup")
                    and not os.environ.get("CUOTI_DISABLE_AUTO_CLOUD")):
                self._cloud_auto_backup_on_exit()
        except Exception:
            pass
        super().closeEvent(event)

    def _add_question_figures(self, *_args):
        """错题本管理：选中题目后点「增加附图」→ 进入导入照片页制作附图 → 完成后绑定回本题。"""
        item = self.q_list.currentItem()
        if not item:
            QMessageBox.information(self, "提示", "请先在列表中选择一道题目")
            return
        q = item.data(Qt.UserRole)
        if not q or not q.get("id"):
            return
        self.bank_figure_qid = q["id"]
        self.bank_figure_mode = True
        # 保存当前向导工作区，附图制作结束后恢复，避免丢失正在处理的试卷
        try:
            self._wizard_snapshot = copy.deepcopy(self._snapshot())
        except Exception:
            self._wizard_snapshot = None
        self.history.clear()
        self.original_image = None
        self.page_image = None
        self.processed = None
        self.page_docs = []
        self.active_page = 0
        self.regions = []
        self.keep_ids = set()
        self.checked_regions = set()
        self.step1_phase = "adjust"
        self.step1_cropping = True
        self.step1_quad_mode = False
        self.figure_box_mode = False
        self.pure_figure_mode = False
        self.formula_box_mode = False
        self.opt_erase = False
        self._composite_cache = None
        self.canvas.set_image(None)
        self._show_page(0)
        self.statusBar().showMessage(
            f"正在为 No.{q.get('seq') or '?'} 制作附图：请拖入或导入照片，旋转 / 裁剪等完成后点「完成附图并绑定到选题 ✓」")

    def _finish_bank_figure(self):
        """附图制作完成：保存当前处理结果并绑定回错题本中原先选中的题目。"""
        if not self.bank_figure_mode or not self.bank_figure_qid:
            return
        img = self._current_image()
        if img is None:
            QMessageBox.information(self, "提示", "请先导入附图照片并完成旋转 / 裁剪等调整")
            return
        q = db.get_question(self.bank_figure_qid)
        if not q:
            self._exit_bank_figure_mode(restore=True)
            return
        try:
            dst = images_dir() / f"fig_{uuid.uuid4().hex[:12]}.png"
            save_image(img, str(dst))
            paths = db.load_figure_paths(q)
            paths.append(str(dst))
            db.update_question(q["id"], {"figure_paths": paths})
        except Exception as exc:
            QMessageBox.warning(self, "附图绑定失败", f"{type(exc).__name__}: {exc}")
            return
        tag = f"No.{q.get('seq') or '?'}"
        self._exit_bank_figure_mode(restore=True)
        self._refresh_questions(select_id=q["id"])
        self._show_page(5)
        self.statusBar().showMessage(
            f"已将处理后的附图绑定到 {tag}（显示在题干下方，组卷打印 / 导出备份自动带图）")

    def _exit_bank_figure_mode(self, restore: bool = True):
        """退出附图制作模式，必要时恢复进入前保存的向导工作区。"""
        self.bank_figure_mode = False
        self.bank_figure_qid = ""
        snap = self._wizard_snapshot
        self._wizard_snapshot = None
        if restore and snap:
            try:
                self._apply_snapshot(snap)
            except Exception:
                pass
        if hasattr(self, "s1_figure_done_btn"):
            self.s1_figure_done_btn.setVisible(False)
        if hasattr(self, "s1_figure_cancel_btn"):
            self.s1_figure_cancel_btn.setVisible(False)
        if hasattr(self, "s1_add_page_btn"):
            self.s1_add_page_btn.setVisible(True)
        self._update_step1_ui()

    def _cancel_bank_figure(self):
        if not self.bank_figure_mode:
            return
        self._exit_bank_figure_mode(restore=True)
        self._show_page(5)
        self.statusBar().showMessage("已取消制作附图，返回错题本管理")

    def _remove_question_figure(self, qid: str, fp: str):
        """错题本详情：移除单道题的一张绑定附图（保留磁盘文件，不影响历史备份）。"""
        q = db.get_question(qid)
        if not q:
            return
        paths = [p for p in db.load_figure_paths(q) if p != fp]
        db.update_question(qid, {"figure_paths": paths})
        self._refresh_questions(select_id=qid)
        self.statusBar().showMessage("已移除本题的一张附图（组卷打印与详情同步更新）")

    def _replace_question_image(self):
        item = self.q_list.currentItem()
        if not item:
            QMessageBox.information(self, "提示", "请先在列表中选择一道题目")
            return
        q = item.data(Qt.UserRole)
        self._search_ctx = {"kind": "bank_q", "qid": q["id"]}
        self.search_edit.setText((q["title_text"] or q["number"] or "")[:100].replace("\n", " "))
        self.search_mode.blockSignals(True)
        self.search_mode.setCurrentIndex(self._find_search_mode("study_all"))
        self.search_mode.blockSignals(False)
        self.search_dock.show()
        self.search_dock.raise_()
        self._run_search()

    def _add_current_q_to_paper(self):
        item = self.q_list.currentItem()
        if not item:
            QMessageBox.information(self, "提示", "请先在列表中选择一道题目")
            return
        q = item.data(Qt.UserRole)
        added = self._add_qids_to_paper([q["id"]])
        self.statusBar().showMessage(f"已把第 {q['number'] or '?'} 题加入本次组卷打印列表" if added else "该题已在本次组卷打印列表中")
        if not self._selftest:
            QMessageBox.information(self, "已加入组卷" if added else "提示",
                                    "已加入「组卷打印」列表，切到「组卷打印」即可实时预览并导出 / 打印。"
                                    if added else "这道题已经在本次组卷打印列表中了。")

    # =====================================================================
    # 组卷打印：错题本勾选 → 本次组卷列表 → A4 分栏 / 单页 → 实时预览 / 导出 / 打印
    # =====================================================================
    def _refresh_bank_pick(self):
        if not hasattr(self, "bank_pick_list"):
            return
        checked = set()
        for i in range(self.bank_pick_list.count()):
            it = self.bank_pick_list.item(i)
            if it.checkState() == Qt.Checked:
                checked.add(it.data(Qt.UserRole))
        self.bank_pick_list.blockSignals(True)
        self.bank_pick_list.clear()
        nb_id = self.nb_selector.currentData()
        cat_f = self.bank_cat_filter.currentText() if hasattr(self, "bank_cat_filter") else "全部分类"
        tag_f = self.bank_tag_filter.currentText() if hasattr(self, "bank_tag_filter") else "全部标签"
        n = 0
        if nb_id:
            sort_mode = self.bank_sort_combo.currentIndex() if hasattr(self, "bank_sort_combo") else 0
            tag_order = self._tag_order() if hasattr(self, "_tag_order") else []
            for q in _sort_bank_questions(db.list_questions(nb_id), sort_mode,
                                          tag_order=tag_order, cat_order=self._categories()):
                if cat_f and cat_f not in ("", "全部分类") and (q.get("category") or "未分类") != cat_f:
                    continue
                if tag_f and tag_f not in ("", "全部标签") and tag_f not in db.parse_question_tags(q.get("question_tags", "")):
                    continue
                txt = (q["title_text"] or ("纯几何图（原图入题）" if q.get("image_only") else "（图片题）")).replace("\n", " ")[:22]
                nf = len([p for p in db.load_figure_paths(q) if p])
                it = QListWidgetItem(f"No.{q.get('seq') or '?'} · 第 {q['number'] or '?'} 题  {txt}"
                                     + (f"  [附图×{nf}]" if nf else ""))
                it.setToolTip(self._q_tooltip(q))
                it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
                it.setCheckState(Qt.Checked if q["id"] in checked else Qt.Unchecked)
                it.setData(Qt.UserRole, q["id"])
                self.bank_pick_list.addItem(it)
                n += 1
        self.bank_pick_list.blockSignals(False)
        self._update_bank_count()
        if n == 0 and hasattr(self, "paper_tip"):
            filtered = (cat_f not in ("", "全部分类")) or (tag_f not in ("", "全部标签"))
            if filtered:
                self.bank_count.setText("当前筛选条件下没有题目：可切换上方的分类 / 标签筛选")
            else:
                self.bank_count.setText("当前错题本还没有题目：可先走第①~④步整理入库，或在「错题本管理」导入备份")

    def _update_bank_count(self):
        if not hasattr(self, "bank_count"):
            return
        total = self.bank_pick_list.count()
        if total == 0:
            if hasattr(self, "btn_add_paper"):
                self.btn_add_paper.setVisible(False)
            return
        n = sum(1 for i in range(total) if self.bank_pick_list.item(i).checkState() == Qt.Checked)
        self.bank_count.setText(f"已勾选 {n} / {total} 道（{(self.current_nb or {}).get('name', '')}）· 勾选后点下方「加入组卷」按钮加入本次组卷")
        # v4.1.2：左侧勾选题目后，下方才出现「加入组卷」按钮
        if hasattr(self, "btn_add_paper"):
            self.btn_add_paper.setVisible(n > 0)
            self.btn_add_paper.setText(f"加入组卷（已选 {n} 题） →")

    def _check_all_bank(self, on: bool):
        self.bank_pick_list.blockSignals(True)
        for i in range(self.bank_pick_list.count()):
            self.bank_pick_list.item(i).setCheckState(Qt.Checked if on else Qt.Unchecked)
        self.bank_pick_list.blockSignals(False)
        self._update_bank_count()

    def _make_paper_item_for_q(self, q: dict) -> QListWidgetItem:
        txt = (q["title_text"] or ("纯几何图（原图入题）" if q.get("image_only") else "（图片题）")).replace("\n", " ")[:26]
        n_fig = len([p for p in db.load_figure_paths(q) if p])
        it = QListWidgetItem(f"第 {q['number'] or '?'} 题  {txt}" + (f"  [附图×{n_fig}]" if n_fig else ""))
        it.setFlags(it.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsDragEnabled | Qt.ItemIsDropEnabled)
        it.setCheckState(Qt.Checked)
        it.setToolTip(self._q_tooltip(q))
        # blank_lines=None 表示跟随「全局默认留白行数」；在组卷页可对选中题单独设置
        it.setData(Qt.UserRole, {"qid": q["id"], "number": q.get("number", ""), "blank_lines": None})
        return it

    def _add_qids_to_paper(self, qids: list[str], refresh: bool = True) -> int:
        if not hasattr(self, "print_list") or not qids:
            return 0
        existing = set()
        for i in range(self.print_list.count()):
            d = self.print_list.item(i).data(Qt.UserRole) or {}
            if d.get("qid"):
                existing.add(d["qid"])
        self.print_list.blockSignals(True)
        added = 0
        for qid in qids:
            if not qid or qid in existing:
                continue
            q = db.get_question(qid)
            if not q:
                continue
            self.print_list.addItem(self._make_paper_item_for_q(q))
            existing.add(qid)
            added += 1
        self.print_list.blockSignals(False)
        if added:
            self._refresh_print_list()
        return added

    def _add_checked_bank_to_paper(self):
        qids = []
        for i in range(self.bank_pick_list.count()):
            it = self.bank_pick_list.item(i)
            if it.checkState() == Qt.Checked:
                qids.append(it.data(Qt.UserRole))
        if not qids:
            QMessageBox.information(self, "提示", "请先在左侧勾选要加入组卷的错题（可点「全选」）")
            return
        added = self._add_qids_to_paper(qids)
        dup = len(qids) - added
        self._show_page(4) if self.page_stack.currentIndex() != 4 else None
        self.statusBar().showMessage(f"已加入 {added} 道题到本次组卷打印列表" + (f"（{dup} 道已在列表中）" if dup else ""))
        if not self._selftest:
            QMessageBox.information(self, "已加入组卷",
                                    f"已加入 {added} 道题" + (f"（{dup} 道已在列表中，自动跳过）" if dup else "")
                                    + "。\n右侧已实时预览组好题的页面，可调整分栏 / 单页等版式后导出 PDF、导出图片或直接打印。")

    def _refresh_print_list(self, *_):
        if not hasattr(self, "print_list"):
            return
        self.print_list.blockSignals(True)
        for i in range(self.print_list.count() - 1, -1, -1):
            it = self.print_list.item(i)
            d = it.data(Qt.UserRole) or {}
            reg = d.get("reg")
            if reg is not None:
                if self._idx(reg) < 0:
                    self.print_list.takeItem(i)
            elif d.get("qid") and not db.get_question(d["qid"]):
                self.print_list.takeItem(i)
        # 组卷列表显示与打印 / 预览保持一致：按本次组卷顺序统一编号 1..N
        for i in range(self.print_list.count()):
            it = self.print_list.item(i)
            d = it.data(Qt.UserRole) or {}
            reg = d.get("reg")
            if reg is not None:
                figs = len(self._figure_indices(reg))
                if getattr(reg, "image_only", False):
                    txt = (self._reflow_effective_text(reg) or "纯几何图 · 原图校正后入题").replace("\n", " ")[:26]
                    txt = "[纯图] " + txt
                else:
                    txt = (self._reflow_effective_text(reg) or reg.text or "（未识别到文字）").replace("\n", " ")[:26]
                suffix = f"  · 空行{int(d['blank_lines'])}" if d.get("blank_lines") is not None else ""
                it.setText(f"第 {i + 1} 题  {txt}" + (f"  [附图×{figs}]" if figs else "") + "  · 本次整理" + suffix)
            else:
                q = db.get_question(d["qid"]) if d.get("qid") else None
                if not q:
                    continue
                txt = (q["title_text"] or ("纯几何图（原图入题）" if q.get("image_only") else "（图片题）")).replace("\n", " ")[:26]
                n_fig = len([p for p in db.load_figure_paths(q) if p])
                suffix = f"  · 空行{int(d['blank_lines'])}" if d.get("blank_lines") is not None else ""
                it.setText(f"第 {i + 1} 题  {txt}" + (f"  [附图×{n_fig}]" if n_fig else "") + suffix)
                it.setToolTip(self._q_tooltip(q))
        self.print_list.blockSignals(False)
        self._update_print_count()
        self._on_print_row_selected(self.print_list.currentRow())

    def _renumber_print_rows(self):
        """只更新组卷列表开头的 “第 N 题”，使其与打印 / 预览的顺序编号一致（拖拽排序后也会重排）。"""
        if not hasattr(self, "print_list"):
            return
        self.print_list.blockSignals(True)
        for i in range(self.print_list.count()):
            it = self.print_list.item(i)
            t = it.text()
            new = re.sub(r"^第\s*[0-9?]*\s*题", f"第 {i + 1} 题", t, count=1)
            if new != t:
                it.setText(new)
        self.print_list.blockSignals(False)

    def _update_print_count(self, *_):
        if not hasattr(self, "print_count"):
            return
        self._renumber_print_rows()
        total = self.print_list.count() if hasattr(self, "print_list") else 0
        n = 0
        for i in range(total):
            if self.print_list.item(i).checkState() == Qt.Checked:
                n += 1
        self.print_count.setText(f"已选 {n} / {total} 题（勾选 / 拖拽排序均会实时同步到预览、导出与打印）")
        if hasattr(self, "paper_timer") or hasattr(self, "_paper_timer"):
            self._schedule_paper_preview()

    def _on_print_rows_changed(self, *_):
        self._update_print_count()
        if hasattr(self, "print_list"):
            self._on_print_row_selected(self.print_list.currentRow())

    def _set_print_item_blank(self, item, lines: int | None):
        """设置 / 清除单题空行数（None=跟随全局），并同步列表后缀与预览。"""
        if item is None:
            return
        d = dict(item.data(Qt.UserRole) or {})
        d["blank_lines"] = (max(0, min(10, int(lines))) if lines is not None else None)
        self.print_list.blockSignals(True)
        item.setData(Qt.UserRole, d)
        base = re.sub(r"\s*·\s*空行\d+\s*$", "", item.text())
        if d["blank_lines"] is not None:
            base += f"  · 空行{d['blank_lines']}"
        item.setText(base)
        self.print_list.blockSignals(False)
        self._update_print_count()

    def _on_print_row_selected(self, row: int):
        if not hasattr(self, "spin_item_blank"):
            return
        self._item_blank_guard = True
        try:
            it = self.print_list.item(row) if 0 <= row < self.print_list.count() else None
            if it is None:
                self.item_blank_hint.setText("在列表中点选一道题，即可单独设置该题下方的空行数（不设置的题跟随全局默认）。")
                return
            d = it.data(Qt.UserRole) or {}
            val = d.get("blank_lines")
            self.spin_item_blank.setValue(int(val) if val is not None else int(self.spin_blank.value()))
            if val is None:
                self.item_blank_hint.setText(
                    f"当前选中：{it.text().split('  ')[0]} · 未单独设置（跟随全局默认 {int(self.spin_blank.value())} 行）；"
                    "调节左侧数字即可单独设置该题空行数。")
            else:
                self.item_blank_hint.setText(
                    f"当前选中：{it.text().split('  ')[0]} · 已单独设置 {int(val)} 行（与其它题互不影响）；点「恢复跟随全局」可取消。")
        finally:
            self._item_blank_guard = False

    def _on_item_blank_spin_changed(self, value: int):
        if getattr(self, "_item_blank_guard", False):
            return
        if hasattr(self, "print_list") and self.print_list.currentRow() >= 0:
            self._apply_item_blank(silent=True)

    def _on_global_blank_changed(self, value: int):
        # 全局行数变化时：未单独设置空行的选中题，其“选中题空行数”同步显示全局值
        if hasattr(self, "print_list"):
            self._on_print_row_selected(self.print_list.currentRow())

    def _apply_item_blank(self, *_args, silent: bool = False):
        if not hasattr(self, "print_list"):
            return False
        row = self.print_list.currentRow()
        it = self.print_list.item(row) if row >= 0 else None
        if it is None:
            if not silent:
                QMessageBox.information(self, "提示", "请先在「本次组卷 / 打印列表」中点选一道题")
            return False
        val = int(self.spin_item_blank.value())
        self._set_print_item_blank(it, val)
        self._on_print_row_selected(row)
        if not silent:
            self.statusBar().showMessage(f"已将第 {row + 1} 题下方空行数单独设为 {val} 行（其余题不受影响，实时预览已更新）")
        return True

    def _clear_item_blank(self, *_args):
        if not hasattr(self, "print_list"):
            return
        row = self.print_list.currentRow()
        it = self.print_list.item(row) if row >= 0 else None
        if it is None:
            QMessageBox.information(self, "提示", "请先在「本次组卷 / 打印列表」中点选一道题")
            return
        self._set_print_item_blank(it, None)
        self._on_print_row_selected(row)
        self.statusBar().showMessage(f"第 {row + 1} 题已恢复跟随全局默认留白行数（{int(self.spin_blank.value())} 行）")

    def _move_print_item(self, delta: int):
        row = self.print_list.currentRow()
        new = row + delta
        if row < 0 or new < 0 or new >= self.print_list.count():
            return
        it = self.print_list.takeItem(row)
        self.print_list.insertItem(new, it)
        self.print_list.setCurrentRow(new)
        self._update_print_count()

    def _duplicate_print_item(self):
        row = self.print_list.currentRow()
        if row < 0:
            return
        it = self.print_list.item(row)
        data = dict(it.data(Qt.UserRole) or {})
        nxt = QListWidgetItem(it.text())
        nxt.setFlags(it.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsDragEnabled | Qt.ItemIsDropEnabled)
        nxt.setCheckState(it.checkState())
        nxt.setData(Qt.UserRole, data)
        self.print_list.insertItem(row + 1, nxt)
        self.print_list.setCurrentRow(row + 1)
        self._update_print_count()

    def _remove_print_item(self):
        row = self.print_list.currentRow()
        if row >= 0:
            self.print_list.takeItem(row)
            self._update_print_count()

    def _clear_paper(self):
        if self.print_list.count() == 0:
            return
        self.print_list.clear()
        self._update_print_count()
        self.statusBar().showMessage("已清空本次组卷打印列表")

    def _check_all_print(self):
        self.print_list.blockSignals(True)
        for i in range(self.print_list.count()):
            self.print_list.item(i).setCheckState(Qt.Checked)
        self.print_list.blockSignals(False)
        self._update_print_count()

    def _export_reason_string(self) -> str:
        return " ".join(r for r, cb in self.reason_checks.items() if cb.isChecked())

    def _note_for_q(self, q: dict) -> dict:
        src = q.get("source") or "拍照识别"
        date = (q.get("created_at") or "")[:10].replace("-", ".") or datetime.now().strftime("%Y.%m.%d")
        subject = (self.current_nb or {}).get("subject") or "数学"
        text = q.get("title_text", "") or ""
        figs = [fp for fp in db.load_figure_paths(q) if fp]
        is_pure = bool(q.get("image_only"))
        base_img = q.get("enhanced_path") or q.get("image_path") or ""
        # 有题干文字：只输出“排好版的文字 + 入库时绑定的附图”；纯图片题（无文字）才回退整题截图
        img = "" if text.strip() else base_img
        if is_pure and base_img:
            # 纯几何图题：题面就是第 1 步校正后的原图（文字只是补充说明，有无都输出原图）
            if figs:
                img, figs = "", [base_img] + figs
            else:
                img = base_img
        show_figs = figs if (text.strip() or is_pure) else []
        return {"number": q.get("number") or "", "title_text": text, "latex_text": q.get("latex_text", ""),
                "image_path": img, "figure_paths": show_figs,
                "date": date, "subject": subject, "source": src, "tags": q.get("tags") or ""}

    def _chosen_print_items(self) -> list[PrintItem]:
        """本次组卷清单中勾选的题目（按列表顺序）→ 打印条目。"""
        if not hasattr(self, "print_list"):
            return []
        extra_reason = self._export_reason_string()
        items: list[PrintItem] = []
        for i in range(self.print_list.count()):
            it = self.print_list.item(i)
            if it.checkState() != Qt.Checked:
                continue
            d = it.data(Qt.UserRole) or {}
            reg = d.get("reg")
            if reg is not None:
                if self._idx(reg) < 0:
                    continue
                text = self._reflow_effective_text(reg)
                latex = "\n".join(reg.formulas)
                img, figs = self._region_print_media(reg)
                number = str(reg.number or d.get("number", ""))
                date = d.get("date") or datetime.now().strftime("%Y.%m.%d")
                subject = d.get("subject") or (self.current_nb or {}).get("subject") or "数学"
                source = d.get("source") or "拍照识别（重排）"
                tags = (d.get("tags") or "").strip()
            else:
                q = db.get_question(d.get("qid", "")) if d.get("qid") else None
                if q is None:
                    continue
                nd = self._note_for_q(q)
                number, text, latex = nd["number"], nd["title_text"], nd["latex_text"]
                figs, img = nd["figure_paths"], nd["image_path"]
                date, subject, source, tags = nd["date"], nd["subject"], nd["source"], (nd.get("tags") or "").strip()
            reason = " ".join(x for x in [tags, extra_reason] if x)
            # 按本次组卷顺序统一编号 1..N：不同批次 / 来源的原题号可能重复（都叫“第 1 题”），
            # 打印题号、题卡头的“第 N 题”与组卷列表显示必须用同一套序号。
            number = str(len(items) + 1)
            # 单题空行数：列表项里单独设置过就用单题值，否则跟随全局默认留白行数
            item_override = d.get("blank_lines") if reg is not None else d.get("blank_lines")
            blank_n = (int(item_override) if item_override is not None else int(self.spin_blank.value()))
            items.append(PrintItem(number=number, text=text, latex_text=latex, image_path=img,
                                   figure_paths=list(figs), blank_lines=blank_n,
                                   date=date, subject=subject, source=source, wrong_reason=reason))
        return items

    def _sync_paper_controls(self, *_):
        """A3 横版分栏下拉仅在纸张选 A3 横版时显示。"""
        on = hasattr(self, "combo_paper") and self.combo_paper.currentIndex() == 2
        if hasattr(self, "_a3_row_label"):
            self._a3_row_label.setVisible(on)
        if hasattr(self, "combo_a3_cols"):
            self.combo_a3_cols.setVisible(on)

    def _print_options(self, items: list[PrintItem], with_cards: bool | None = None) -> PrintOptions:
        _pi = self.combo_paper.currentIndex() if hasattr(self, "combo_paper") else 0
        paper = {1: "B5", 2: "A3L"}.get(_pi, "A4")
        if self.rb_one.isChecked():
            cols = 1
        elif paper == "A3L":
            cols = 3 if (getattr(self, "combo_a3_cols", None) is not None
                         and self.combo_a3_cols.currentIndex() == 1) else 2
        else:
            cols = 2
        cards = self.chk_cards.isChecked() if with_cards is None else with_cards
        ruled = bool(getattr(self, "combo_blank_style", None) is None or self.combo_blank_style.currentIndex() == 0)
        fig_pos = "above" if (getattr(self, "combo_fig_pos", None) is not None
                              and self.combo_fig_pos.currentIndex() == 1) else "below"
        style_txt = _cols_style_text(cols)
        paper_txt = {"B5": "B5", "A3L": "A3 横版"}.get(paper, "A4")
        return PrintOptions(
            columns=cols,
            show_image=self.chk_img.isChecked(),
            show_text=self.chk_text.isChecked(),
            show_blank=self.chk_blank.isChecked(),
            blank_ruled=ruled,
            figure_position=fig_pos,
            title=self.title_edit.text().strip() or "错题重做练习",
            subtitle=f"共 {len(items)} 题 · {paper_txt} · {style_txt}" + (" · 题卡版" if cards else "")
                     + ("" if ruled else " · 无线留白"),
            page_size=paper, show_cards=cards,
        )

    # ---------- 组卷实时预览 ----------
    def _schedule_paper_preview(self, *_):
        t = getattr(self, "_paper_timer", None)
        if t is not None and hasattr(self, "page_stack") and self.page_stack.currentIndex() == 4:
            t.start()

    def _paper_preview_page(self, delta: int):
        if not self._paper_pages:
            return
        self._paper_page_idx = max(0, min(len(self._paper_pages) - 1, self._paper_page_idx + delta))
        self._show_paper_page()

    def _show_paper_page(self):
        if not self._paper_pages:
            self.paper_label.setText("第 0/0 页")
            return
        idx = max(0, min(len(self._paper_pages) - 1, self._paper_page_idx))
        pix = QPixmap(self._paper_pages[idx])
        if pix.isNull():
            return
        vw = max(320, self.paper_preview_scroll.viewport().width() - 16)
        scaled = pix.scaledToWidth(min(vw, 2600), Qt.SmoothTransformation)
        self.paper_preview.setPixmap(scaled)
        self.paper_preview.resize(scaled.size())
        self.paper_preview.setText("")
        self.paper_label.setText(f"第 {idx + 1}/{len(self._paper_pages)} 页")

    def _render_paper_preview(self):
        """组卷实时预览：按当前组卷列表 / 版式设置（A4 分栏或单页）渲染 PDF 并转成页面图。"""
        if not hasattr(self, "paper_preview"):
            return
        try:
            items = self._chosen_print_items()
            if not items:
                self._paper_pages = []
                self._paper_page_idx = 0
                self.paper_preview.setPixmap(QPixmap())
                self.paper_preview.setText("还没有组卷题目：在左侧勾选错题 → 点「加入组卷」\n右侧会实时显示组好题的 A4 页面")
                self.paper_preview.resize(380, 220)
                self.paper_label.setText("第 0/0 页")
                self.paper_hint.setText("从左侧错题本勾选题目加入本次组卷，或先在向导第①~④步整理并入库")
                return
            opts = self._print_options(items)
            d = Path(self._paper_tmp)
            d.mkdir(parents=True, exist_ok=True)
            pdf = d / "paper_preview.pdf"
            build_pdf(items, str(pdf), opts)
            pages = export_png_pages(str(pdf), str(d), prefix="pp", dpi=144)
            self._paper_pages = pages
            self._paper_page_idx = max(0, min(len(pages) - 1, self._paper_page_idx))
            self._show_paper_page()
            style_txt = _cols_style_text(opts.columns)
            self.paper_hint.setText(
                f"实时预览 · 共 {len(items)} 题 / {len(pages)} 页 · {opts.page_size} · {style_txt}"
                + (" · 题卡版" if opts.show_cards else "")
                + (" · 含附图" if opts.show_image else " · 无附图")
                + (" · 无线留白" if not opts.blank_ruled else " · 有线留白"))
        except Exception as exc:
            self.paper_preview.setPixmap(QPixmap())
            self.paper_preview.setText(f"组卷预览生成失败：{type(exc).__name__}: {exc}")

    # ---------- 导出 PDF / 分页 PNG / 直接打印 ----------
    def _do_export(self, items: list[PrintItem], pdf_path: str, with_png: bool = False,
                   png_dir: str = "", do_print: bool = False) -> tuple[int, list[str]]:
        opts = self._print_options(items)
        self._busy(True, "正在生成打印版 PDF…")
        try:
            build_pdf(items, pdf_path, opts)
            pages = pdf_page_count(pdf_path)
            pngs: list[str] = []
            if with_png:
                target = png_dir or (str(Path(pdf_path).with_suffix("")) + "_PNG")
                prefix = suggested_prefix((self.current_nb or {}).get("subject") or "错题")
                pngs = export_png_pages(pdf_path, target, prefix=prefix, dpi=200)
            try:
                save_settings({"print_columns": opts.columns, "print_blank_lines": self.spin_blank.value(),
                               "print_page_size": opts.page_size,
                               "print_a3_cols": 3 if (getattr(self, "combo_a3_cols", None) is not None
                                                      and self.combo_a3_cols.currentIndex() == 1) else 2,
                               "print_blank_ruled": bool(opts.blank_ruled),
                               "print_figure_position": str(opts.figure_position or "below")})
            except Exception:
                pass
            return pages, pngs
        finally:
            self._busy(False)

    def _export_pdf(self, do_print: bool = False, with_png: bool = False):
        items = self._chosen_print_items()
        if not items:
            QMessageBox.information(self, "提示", "没有可打印的题目：请先在左侧勾选错题并点「加入组卷」，或在向导中完成题目整理。")
            return
        suggested = str(images_dir() / f"错题打印版_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf")
        if do_print and self._selftest:
            p = suggested
        else:
            p, _ = QFileDialog.getSaveFileName(self, "保存打印版 PDF", suggested, "PDF 文件 (*.pdf)")
            if not p:
                return
        try:
            pages, pngs = self._do_export(items, p, with_png=with_png, do_print=do_print)
        except Exception as exc:
            QMessageBox.warning(self, "导出失败", f"{type(exc).__name__}: {exc}")
            return
        opts = self._print_options(items)
        style_txt = _cols_style_text(opts.columns)
        lines = [f"打印版已生成：{p}", f"纸张 {opts.page_size} · {style_txt} · 共 {len(items)} 题 / {pages} 页"]
        if with_png and pngs:
            lines.append(f"分页 PNG（{len(pngs)} 张）：{Path(pngs[0]).parent}")
        ok = True
        if do_print:
            printer = default_printer_name()
            ok = print_pdf(p, printer=printer)
            if ok:
                lines.append("已发送到电脑打印机" + (f"「{printer}」" if printer else "（系统默认打印机）")
                             + "；请在打印对话框选择「实际大小 / 100%」。")
            else:
                lines.append("未能自动调用打印机：已为你定位到 PDF 文件，请手动打开 PDF 后打印（选择「实际大小 / 100%」）。")
                try:
                    if os.name == "nt":
                        os.startfile(str(Path(p).parent))  # type: ignore[attr-defined]
                except Exception:
                    pass
        else:
            lines.append("打印时请选择「实际大小 / 100%」，不要选「适合页面」。")
        self.statusBar().showMessage(" | ".join(lines[:3]))
        if do_print:
            (QMessageBox.information if ok else QMessageBox.warning)(self, "已发送打印" if ok else "打印提示", "\n".join(lines))
        else:
            QMessageBox.information(self, "导出成功", "\n".join(lines))

    def _export_png_only(self):
        items = self._chosen_print_items()
        if not items:
            QMessageBox.information(self, "提示", "没有可导出的题目：请先勾选错题加入组卷")
            return
        d = QFileDialog.getExistingDirectory(self, "选择分页 PNG 保存文件夹", str(images_dir()))
        if not d:
            return
        tmp_pdf = str(Path(tempfile.mkdtemp(prefix="cuoti_png_")) / "print.pdf")
        try:
            pages, pngs = self._do_export(items, tmp_pdf, with_png=True, png_dir=d)
        except Exception as exc:
            QMessageBox.warning(self, "导出失败", f"{type(exc).__name__}: {exc}")
            return
        finally:
            shutil.rmtree(Path(tmp_pdf).parent, ignore_errors=True)
        msg = (f"已导出 {len(pngs)} 张分页 PNG（{pages} 页）到：\n{d}\n\n"
               f"文件示例：{Path(pngs[0]).name if pngs else ''}\n"
               "可直接保存到手机相册 / 发给打印店，打印时选择「实际大小 / 100%」。")
        self.statusBar().showMessage(f"已导出 {len(pngs)} 张分页 PNG：{d}")
        QMessageBox.information(self, "导出成功", msg)


# ================= 入口与自检 =================
def _selftest_output(text: str):
    p = os.environ.get("CUOTI_SELFTEST_OUT")
    if p:
        try:
            Path(p).write_text(text, encoding="utf-8")
        except Exception:
            pass


def main():
    app = QApplication(sys.argv)
    app.setFont(QFont("Microsoft YaHei", 10))
    win = MainWindow()
    if "--selftest" in sys.argv:
        try:
            nbs = db.list_notebooks()
            win.ocr._ensure()
            ocr_info = win.ocr.status
            if "--selftest-ocr" in sys.argv:
                canvas = np.full((160, 640, 3), 255, np.uint8)
                cv2.putText(canvas, "1. What is 2 + 3 = ?", (20, 80),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 0, 0), 2, cv2.LINE_AA)
                lines = win.ocr.recognize(canvas)
                ocr_info = f"{win.ocr.status} | 识别行数={len(lines)} | 内容={[l.text for l in lines[:3]]}"
            seg4 = HandwritingSegmenter.instance().available
            dis = BinaryHandwritingSegmenter.instance().available
            try:
                from .image_processing import ai_handwriting_mask
                _m = ai_handwriting_mask(np.full((96, 160, 3), 255, np.uint8), 0)
                infer_ok = _m is not None and _m.shape == (96, 160)
            except Exception:
                infer_ok = False
            try:
                from .reflow import reflow_text as _rf
                rf_ok = _rf("3.先向\n）方向行\n驶到（邮局）。", "3") == "3. 先向（　　）方向行驶到（邮局）。"
            except Exception:
                rf_ok = False
            try:
                dedupe_ok = (db.text_similarity("1. 已知 a=3, b=4，求 a²+b²", "已知a=3 b=4 求a²+b²") >= 0.84
                             and db.text_similarity("已知 a=3, b=4，求 a²+b²", "计算 2x+5=11 求 x") < 0.6)
            except Exception:
                dedupe_ok = False
            # 撤销栈：默认记忆最近 15 步
            try:
                hs = HistoryStack(15)
                for i in range(20):
                    hs.push(f"op{i}", i)
                undo_ok = (len(hs) == 15 and hs.undo(999) == ("op19", 19)
                           and hs.redo(888) == ("op19", 999) and hs.undo_label() == "op19")
            except Exception:
                undo_ok = False
            # 方向检测：横长条单行横排文字不应被误转 90°；旋转 90° 的竖条要能识别需旋转
            try:
                from .image_processing import detect_orientation
                _strip = np.full((320, 1800, 3), 255, np.uint8)
                cv2.putText(_strip, "1. What is 2 + 3 = ?   3x + 5 = 20", (60, 190),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.6, (0, 0, 0), 4, cv2.LINE_AA)
                orient_ok = (detect_orientation(_strip) == 0
                             and detect_orientation(np.rot90(_strip, 1).copy()) == 1
                             and detect_orientation(np.full((80, 80, 3), 255, np.uint8)) == 0)
            except Exception:
                orient_ok = False
            # 以图搜图入口（不联网，仅检查函数可调用）
            try:
                rev_ok = callable(reverse_image_search) and hasattr(win, "search_dock") and win.search_mode.count() == len(SEARCH_MODES)
            except Exception:
                rev_ok = False
            try:
                ui_ok = (win.page_stack.count() == 6 and win.nav_list.count() == 6
                         and hasattr(win, "ops_list") and hasattr(win, "bank_pick_list")
                         and hasattr(win, "commit_list") and hasattr(win, "fig_list")
                         and hasattr(win, "s1_preprocess_btn") and hasattr(win, "btn_pure_fig")
                         and hasattr(win, "s4_source_edit") and hasattr(win, "s4_category_combo")
                         and hasattr(win, "s4_tag_checks") and hasattr(win, "bank_cat_filter")
                         and hasattr(win, "bank_tag_filter") and hasattr(win.canvas, "quad_points"))
            except Exception:
                ui_ok = False
            # v4.0.5：选点透视矫正（合成图四角选点应返回放大 / 摆正后的图；退化四边形应拒绝）
            try:
                from .image_processing import rectify_perspective_points
                _q = np.full((220, 300, 3), 255, np.uint8)
                _q[30:190, 40:260] = (235, 240, 245)
                cv2.rectangle(_q, (40, 30), (260, 190), (0, 0, 0), 3)
                _qo, _qok = rectify_perspective_points(_q, [(40, 30), (260, 30), (260, 190), (40, 190)])
                _qbad, _qbadok = rectify_perspective_points(_q, [(10, 10), (12, 10), (12, 12), (10, 12)])
                quad_ok = bool(_qok and not _qbadok and _qo is not None
                               and abs(_qo.shape[1] - 220) <= 4 and abs(_qo.shape[0] - 160) <= 4)
            except Exception:
                quad_ok = False
            # v4.0.7：题干搜题（离线自检：作业帮页面解析、题干相似度、搜题控件）
            try:
                from .search_engine import parse_zuoyebang_question, stem_similarity
                _zh = ('<div class="question_x">一个正方体的棱长是3厘米，它的棱长总和是______，表面积是______，体积是______．</div>'
                       '<div>答案解析 <div>查看更多优质解析</div></div><div class="content_y"><div>解答一</div><div>举报</div>'
                       '<div class="answer_z">3×12=36（厘米），<br>答：36厘米。</div></div>'
                       'reply:{id:"1",content:"3×12=36（厘米），<br>答：36厘米。<br>故答案为：36厘米。",user:{id:"2"}},'
                       'analysis:"棱长总和=棱长×12"')
                _zi = parse_zuoyebang_question(_zh)
                _zi_ok = bool("3×12=36" in _zi["answer"] and "棱长×12" in _zi["analysis"]
                              and "正方体" in _zi["stem"])
                _sim_same = stem_similarity("一个正方体的棱长是3厘米，求它的表面积。",
                                            "一个正方体的棱长是3厘米,求它的表面积")
                _sim_diff = stem_similarity("一个正方体的棱长是3厘米，求它的表面积。",
                                            "小明有 36 元，买了 4 本练习册，还剩多少元？")
                qsearch_ok = bool(callable(search_question_sources) and _zi_ok
                                  and _sim_same >= 0.9 and _sim_diff < 0.3
                                  and hasattr(win, "qs_list") and hasattr(win, "btn_qs_zyb")
                                  and hasattr(win, "btn_qs_yuan") and hasattr(win, "qs_status")
                                  and hasattr(win, "qs_detail") and hasattr(win, "_qs_cache"))
            except Exception:
                qsearch_ok = False
            # v4.0.9：选择题选项另起一行平分 / 放不下逐行 + 题型预设与快速分组
            try:
                from .reflow import format_choices
                _cs = ("5. (5)一个边长10米的正方形菜地，若边长增加10米，面积增加（　　）平方米。"
                       " A.10 B.100 C.300")
                _c1 = format_choices(_cs, 44)
                _c2 = format_choices(_cs, 12)
                _cl = format_choices(
                    "1. 下列说法正确的是（　　） A.正方形四条边都相等且四个角都是直角"
                    " B.长方形只有两条对称轴 C.圆的周长是直径的3倍多 D.三角形内角和是180度", 47)
                choice_ok = bool(
                    len(_c1.splitlines()) == 2 and "\nA.10" in _c1 and "B.100" in _c1 and "C.300" in _c1
                    and " " * 5 in _c1.splitlines()[-1] and format_choices(_c1, 44) == _c1
                    and len(_c2.splitlines()) == 4 and len(_cl.splitlines()) == 5
                    and "填空" in db.QUESTION_TAG_PRESETS and "操作" in db.QUESTION_TAG_PRESETS
                    and hasattr(win, "_add_quick_group_row") and hasattr(win, "_all_question_tags"))
            except Exception:
                choice_ok = False
            # v4.1.0：同屏多页合成 / 坐标映射 / 错题本单题附图
            try:
                _old_docs, _old_off, _old_cache = win.page_docs, win.page_offsets, win._composite_cache
                try:
                    _im = np.full((100, 200, 3), 255, np.uint8)
                    win.page_docs = [{"name": "p1", "path": "", "image": _im},
                                     {"name": "p2", "path": "", "image": _im}]
                    win._composite_cache = None
                    _comp = win._composite_pages()
                    _a1 = win.page_offsets[1][0]
                    _pi, _lr = win._map_box_to_page((10, _a1 + 10, 100, _a1 + 60))
                    _dr = win._display_rect(QuestionRegion("1", (0, 0, 10, 10), "",
                                                           page_idx=1, page_rect=(0, 0, 10, 10)))
                    multipage_ok = bool(_comp is not None and _comp.shape[0] > 200
                                        and len(win.page_offsets) == 2 and _pi == 1
                                        and _lr == (10, 10, 100, 60) and _dr[1] == _a1)
                finally:
                    win.page_docs, win.page_offsets, win._composite_cache = _old_docs, _old_off, _old_cache
                bank_fig_ok = bool(hasattr(win, "_add_question_figures")
                                   and hasattr(win, "_remove_question_figure")
                                   and hasattr(win, "_toggle_figure_box")
                                   and hasattr(win, "_cross_page_merge"))
                figure_flow_ok = bool(hasattr(win, "s1_figure_done_btn")
                                      and hasattr(win, "s1_figure_cancel_btn")
                                      and hasattr(win, "_finish_bank_figure")
                                      and hasattr(win, "_cancel_bank_figure")
                                      and hasattr(win, "_exit_bank_figure_mode"))
            except Exception:
                multipage_ok = bank_fig_ok = figure_flow_ok = False
            # 电子文本 / 打印 / PNG / 附图 / A4 单页与分栏 自检（纯数据，不弹窗）
            import tempfile as _tf
            tmp = _tf.mkdtemp(prefix="cuoti_selftest_")
            # v4.0.5：自动编号 / 自定义分类 / 题型标签 / 纯图题（临时数据目录，不污染用户题库）
            try:
                _old_data_dir = os.environ.get("CUOTI_DATA_DIR")
                os.environ["CUOTI_DATA_DIR"] = str(Path(tmp) / "meta_db")
                try:
                    _nb = db.create_notebook("自检本", "数学")
                    _q1 = db.add_question({"notebook_id": _nb["id"], "number": "1", "title_text": "a",
                                           "category": "单元测试", "question_tags": ["计算", "几何"],
                                           "source": "期末卷"})
                    _q2 = db.add_question({"notebook_id": _nb["id"], "number": "2", "title_text": "b",
                                           "image_only": 1})
                    _q3 = db.add_question({"notebook_id": _nb["id"], "number": "3", "title_text": "c", "seq": 1})
                    _r1 = db.get_question(_q1["id"]) or {}
                    _r2 = db.get_question(_q2["id"]) or {}
                    meta_ok = (_q1.get("seq") == 1 and _q2.get("seq") == 2 and _q3.get("seq") == 3
                               and int(_r2.get("image_only") or 0) == 1
                               and _r1.get("category") == "单元测试" and _r1.get("source") == "期末卷"
                               and set(db.parse_question_tags(_r1.get("question_tags", ""))) == {"计算", "几何"}
                               and "几何" in db.QUESTION_TAG_PRESETS)
                finally:
                    if _old_data_dir is None:
                        os.environ.pop("CUOTI_DATA_DIR", None)
                    else:
                        os.environ["CUOTI_DATA_DIR"] = _old_data_dir
            except Exception:
                meta_ok = False
            # v4.0.8：备份跨目录导入保留错题本原 id + 内嵌图片恢复
            try:
                import tempfile as _tf
                t2 = Path(_tf.mkdtemp(prefix="cuoti_backup_"))
                _old_dir2 = os.environ.get("CUOTI_DATA_DIR")
                try:
                    os.environ["CUOTI_DATA_DIR"] = str(t2 / "src")
                    src_nb = db.create_notebook("备份源", "数学")
                    fig_p = save_image(np.full((40, 60, 3), 255, np.uint8), str(t2 / "src" / "one.png"))
                    db.add_question({"notebook_id": src_nb["id"], "title_text": "备份题目：求正方形面积",
                                     "image_path": fig_p, "figure_paths": [fig_p]})
                    bak = t2 / "bak.json"
                    db.export_backup(bak)
                    os.environ["CUOTI_DATA_DIR"] = str(t2 / "dst")
                    n_nb, n_q, n_dup = db.import_backup(bak)
                    got = db.list_questions()
                    backup_ok = bool(n_nb == 1 and n_q == 1 and n_dup == 0 and len(got) == 1
                                     and got[0]["notebook_id"] == src_nb["id"]
                                     and Path(got[0]["image_path"]).is_file()
                                     and len(db.load_figure_paths(got[0])) == 1)
                finally:
                    if _old_dir2 is None:
                        os.environ.pop("CUOTI_DATA_DIR", None)
                    else:
                        os.environ["CUOTI_DATA_DIR"] = _old_dir2
                    shutil.rmtree(t2, ignore_errors=True)
            except Exception:
                backup_ok = False
            # v4.0.6：去手写 OCR 保护只保护印刷体（被 OCR 读出来的手写算式不再被保护）；涂抹擦除新力度设置
            try:
                from .ocr_engine import OCRChar, OCRLine, _protect_unmarked_chars
                _pimg = np.full((160, 360, 3), 255, np.uint8)
                _pimg[20:60, 20:160] = (0, 0, 0)
                _pimg[100:140, 20:160] = (0, 0, 0)
                _l1 = OCRLine((20, 20, 160, 60), "56÷4=14", 0.9,
                              chars=[OCRChar("56÷4=14", (20, 20, 160, 60), 0.9)])
                _l2 = OCRLine((20, 100, 160, 140), "求面积", 0.9,
                              chars=[OCRChar("求面积", (20, 100, 160, 140), 0.9)])
                _pp = np.full((160, 360), 0.95, np.float32)
                _pp[20:60, 20:160] = 0.15
                _pm = np.full((160, 360), 255, np.uint8)
                _protect_unmarked_chars(_pm, [_l1, _l2], set(), img=_pimg, printed_prob=_pp, strength=0)
                protect_ok = bool(int((_pm[20:60, 20:160] > 0).sum()) > 1000
                                  and int((_pm[100:140, 20:160] == 0).sum()) > 1000)
            except Exception:
                protect_ok = False
            try:
                erase_ok = bool(len(win._ERASE_BRUSH_PX) == 3
                                and win._ERASE_BRUSH_PX[2] > win._ERASE_BRUSH_PX[0]
                                and win._ERASE_BRUSH_PX[0] == 16 and win._ERASE_BRUSH_PX[2] == 44
                                and hasattr(win, "erase_white") and int(win.erase_brush) in (0, 1, 2)
                                and hasattr(win.canvas, "erase_brush_px"))
            except Exception:
                erase_ok = False
            try:
                blocks = [{"number": "1", "text": "测试题干 3x + 5 = 20，求 x。", "formulas": ["$x=5$"]}]
                docx_path = str(Path(tmp) / "t.docx")
                export_docx(blocks, docx_path, title="自检")
                fig_path = str(Path(tmp) / "fig.png")
                fig = np.full((120, 200, 3), 255, np.uint8)
                fig[20:100, 30:170] = (40, 40, 200)
                save_image(fig, fig_path)
                mk_items = [PrintItem(number=str(i + 1), text="测试题干 3x + 5 = 20，求 x 的值。已知 a=3, b=4，求 a²+b²。",
                                      latex_text="$x=5$", figure_paths=[fig_path] if i == 0 else [],
                                      date="2026.12.26", subject="数学", source="自检", wrong_reason="概念")
                            for i in range(6)]
                pdf_path = str(Path(tmp) / "t.pdf")
                build_pdf(mk_items, pdf_path, PrintOptions(columns=2, page_size="A4", show_cards=True))
                p1 = str(Path(tmp) / "t1.pdf")
                build_pdf(mk_items, p1, PrintOptions(columns=1, page_size="A4", show_cards=True))
                pngs = export_png_pages(pdf_path, str(Path(tmp) / "png"), prefix="selftest", dpi=72)
                et_ok = Path(docx_path).stat().st_size > 1000
                pr_ok = len(pngs) >= 1 and pdf_page_count(pdf_path) >= 1 and Path(pngs[0]).stat().st_size > 1000
                fig_ok = Path(fig_path).exists() and Path(pdf_path).stat().st_size > 2000
                paper_ok = pdf_page_count(pdf_path) >= 1 and pdf_page_count(p1) >= 1
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            # v4.1.2：编号递补 / 分类编辑删除与常用外显 / 漂白保护 / 单题空行与有线无线 / 组卷按钮与预览自适应
            bank_sort_ok = False
            fig_pos_ok = False
            try:
                resequence_ok = False
                cat_ok = False
                _old_dir4 = os.environ.get("CUOTI_DATA_DIR")
                _t4 = Path(_tf.mkdtemp(prefix="cuoti_v412_"))
                _saved_cats = list(win.settings.get("question_categories") or [])
                _mod = sys.modules[__name__]
                _orig_save = _mod.save_settings
                try:
                    os.environ["CUOTI_DATA_DIR"] = str(_t4)
                    _nb4 = db.create_notebook("重排与分类自检", "数学")
                    _q4 = [db.add_question({"notebook_id": _nb4["id"], "title_text": f"重排自检题 {i}"})
                           for i in range(1, 5)]
                    db.delete_question(_q4[1]["id"])
                    _seq4 = sorted(int(q.get("seq") or 0) for q in db.list_questions(_nb4["id"]))
                    resequence_ok = (_seq4 == [1, 2, 3])
                    _mod.save_settings = lambda *a, **k: None
                    win.settings["question_categories"] = ["未分类"]
                    for _c in ("分类甲", "分类乙", "分类丙"):
                        win._add_category(_c, refresh=False)
                    _ok_add = all(c in win._categories() for c in ("分类甲", "分类乙", "分类丙"))
                    _ok_ren = win._rename_category("分类乙", "分类丁", refresh=False)
                    _ok_del = win._delete_category("分类丙", refresh=False)
                    db.update_question(_q4[0]["id"], {"category": "分类甲"})
                    db.update_question(_q4[2]["id"], {"category": "分类甲"})
                    db.update_question(_q4[3]["id"], {"category": "分类丁"})
                    _cats_b = win._categories()
                    _top4 = win._top_categories(4)
                    cat_ok = bool(_ok_add and _ok_ren and _ok_del and "分类乙" not in _cats_b
                                  and "分类丙" not in _cats_b and "分类丁" in _cats_b
                                  and _top4 and _top4[0] == "分类甲" and len(_top4) <= 4
                                  and not win.s4_category_combo.isEditable()
                                  and hasattr(win, "_manage_categories")
                                  and hasattr(win, "_add_category_quick_group"))
                finally:
                    _mod.save_settings = _orig_save
                    win.settings["question_categories"] = _saved_cats
                    if _old_dir4 is None:
                        os.environ.pop("CUOTI_DATA_DIR", None)
                    else:
                        os.environ["CUOTI_DATA_DIR"] = _old_dir4
                    shutil.rmtree(_t4, ignore_errors=True)
                    try:
                        win._refresh_category_combos()
                    except Exception:
                        pass
            except Exception:
                resequence_ok = cat_ok = False
            try:
                from .image_processing import bleach_page as _bp
                _pim = np.full((120, 200, 3), 240, np.uint8)
                _pim[30:70, 30:100] = (40, 90, 210)
                _pout = _bp(_pim, protect_rects=[(30, 30, 100, 70)])
                _pout0 = _bp(_pim)
                bleach_protect_ok = bool(
                    np.array_equal(_pout[30:70, 30:100], _pim[30:70, 30:100])
                    and not np.array_equal(_pout0[30:70, 30:100], _pim[30:70, 30:100])
                    and np.array_equal(_pout[10:25, 10:190], _pout0[10:25, 10:190])
                    and hasattr(win, "_toggle_bleach_protect")
                    and hasattr(win, "_add_bleach_protect_rect")
                    and hasattr(win, "_clear_bleach_protect")
                    and hasattr(win, "_reset_bleach_protect")
                    and hasattr(win.canvas, "protect_rects"))
            except Exception:
                bleach_protect_ok = False
            try:
                _t5 = Path(_tf.mkdtemp(prefix="cuoti_v412p_"))
                try:
                    _pi = [PrintItem(number="1", text="单题空行与有线无线自检测试题干。", blank_lines=2)]
                    _p_ruled = str(_t5 / "ruled.pdf")
                    _p_plain = str(_t5 / "plain.pdf")
                    build_pdf(_pi, _p_ruled, PrintOptions(columns=1, show_blank=True, blank_ruled=True))
                    build_pdf(_pi, _p_plain, PrintOptions(columns=1, show_blank=True, blank_ruled=False))
                    _b_ruled = Path(_p_ruled).read_bytes()
                    _b_plain = Path(_p_plain).read_bytes()
                    item_blank_ok = bool(Path(_p_ruled).stat().st_size > 1000
                                         and Path(_p_plain).stat().st_size > 1000
                                         and _b_ruled != _b_plain
                                         and pdf_page_count(_p_ruled) >= 1 and pdf_page_count(_p_plain) >= 1
                                         and hasattr(win, "spin_item_blank")
                                         and hasattr(win, "btn_item_blank_apply")
                                         and hasattr(win, "btn_item_blank_clear")
                                         and hasattr(win, "_apply_item_blank")
                                         and win.combo_blank_style.count() == 2
                                         and win.btn_add_paper.text().startswith("加入组卷")
                                         and win.btn_add_paper.isHidden()
                                         and hasattr(win, "_on_window_resized")
                                         and hasattr(win, "paper_preview_scroll"))
                finally:
                    shutil.rmtree(_t5, ignore_errors=True)
            except Exception:
                item_blank_ok = False
            try:
                # v4.1.3：左侧题库自动按编号升序 + 排序下拉 / 重新排序入口
                _t6 = Path(_tf.mkdtemp(prefix="cuoti_v413_"))
                _old_dir6 = os.environ.get("CUOTI_DATA_DIR")
                try:
                    os.environ["CUOTI_DATA_DIR"] = str(_t6)
                    _nb6 = db.create_notebook("排序自检", "数学")
                    _q6 = [db.add_question({"notebook_id": _nb6["id"], "title_text": f"排序自检题 {i}"})
                           for i in range(1, 4)]
                    with db.connect() as _con6:
                        _con6.execute("UPDATE questions SET seq=? WHERE id=?", (30, _q6[0]["id"]))
                        _con6.execute("UPDATE questions SET seq=? WHERE id=?", (10, _q6[1]["id"]))
                        _con6.execute("UPDATE questions SET seq=? WHERE id=?", (20, _q6[2]["id"]))
                    _got6 = db.list_questions(_nb6["id"])
                    _sorted6 = [int(q["seq"]) for q in _got6] == [10, 20, 30]
                    _asc6 = [int(q["seq"]) for q in _sort_bank_questions(_got6, 0)] == [10, 20, 30]
                    _desc6 = [int(q["seq"]) for q in _sort_bank_questions(_got6, 1)] == [30, 20, 10]
                    db.resequence_questions(_nb6["id"])
                    _fix6 = [int(q["seq"]) for q in db.list_questions(_nb6["id"])] == [1, 2, 3]
                    bank_sort_ok = bool(_sorted6 and _asc6 and _desc6 and _fix6
                                        and hasattr(win, "bank_sort_combo") and win.bank_sort_combo.count() == 5
                                        and hasattr(win, "btn_bank_reorder") and hasattr(win, "_resequence_bank_pick"))
                finally:
                    if _old_dir6 is None:
                        os.environ.pop("CUOTI_DATA_DIR", None)
                    else:
                        os.environ["CUOTI_DATA_DIR"] = _old_dir6
                    shutil.rmtree(_t6, ignore_errors=True)
            except Exception:
                bank_sort_ok = False
            try:
                # v4.1.3：附图位置（题上图下 / 图上题下）导出内容不同
                from PIL import Image as _PILImage
                _t7 = Path(_tf.mkdtemp(prefix="cuoti_v413f_"))
                try:
                    _fp7 = str(_t7 / "fig.png")
                    _fig7 = _PILImage.new("RGB", (160, 90), (230, 120, 60))
                    _fig7.save(_fp7)
                    _pi7 = [PrintItem(number="1", text="附图位置自检测试题干。", figure_paths=[_fp7], blank_lines=2)]
                    _p_above = str(_t7 / "above.pdf")
                    _p_below = str(_t7 / "below.pdf")
                    build_pdf(_pi7, _p_above, PrintOptions(columns=1, show_blank=True, figure_position="above"))
                    build_pdf(_pi7, _p_below, PrintOptions(columns=1, show_blank=True, figure_position="below"))
                    fig_pos_ok = bool(Path(_p_above).stat().st_size > 1000 and Path(_p_below).stat().st_size > 1000
                                      and Path(_p_above).read_bytes() != Path(_p_below).read_bytes()
                                      and pdf_page_count(_p_above) >= 1 and pdf_page_count(_p_below) >= 1
                                      and hasattr(win, "combo_fig_pos") and win.combo_fig_pos.count() == 2
                                      and win._print_options([]).figure_position == "below"
                                      and win.combo_fig_pos.currentIndex() == 0)
                finally:
                    shutil.rmtree(_t7, ignore_errors=True)
            except Exception:
                fig_pos_ok = False
            try:
                # v4.2.0：错题本分类筛选 + 题型分组排序（自定义顺序）+ A3 横版三列
                _ts = [
                    {"id": "a", "seq": 1, "category": "面积", "question_tags": "计算", "created_at": "2026-01-01", "title_text": "a"},
                    {"id": "b", "seq": 2, "category": "面积", "question_tags": "判断", "created_at": "2026-01-02", "title_text": "b"},
                    {"id": "c", "seq": 3, "category": "植树问题", "question_tags": "填空", "created_at": "2026-01-03", "title_text": "c"},
                    {"id": "d", "seq": 4, "category": "面积", "question_tags": "", "created_at": "2026-01-04", "title_text": "d"},
                ]
                _order = win._tag_order() if hasattr(win, "_tag_order") else []
                _by_tag = _sort_bank_questions(_ts, 3, tag_order=_order, cat_order=win._categories())
                _tag_sort_ok = ([q["id"] for q in _by_tag] == ["c", "b", "a", "d"]
                                and _order[:3] == ["填空", "判断", "选择"]
                                and hasattr(win, "q_cat_filter") and hasattr(win, "q_tag_filter")
                                and hasattr(win, "q_sort_combo") and win.q_sort_combo.count() == 5
                                and hasattr(win, "btn_tag_order") and hasattr(win, "_tag_order_dialog")
                                and hasattr(win, "_apply_tag_order"))
                # 自定义顺序：把「计算」调到最前 → 计算题排第一组
                _by_custom = _sort_bank_questions(_ts, 3, tag_order=["计算", "填空", "判断"])
                _tag_sort_ok = bool(_tag_sort_ok and [q["id"] for q in _by_custom] == ["a", "c", "b", "d"])
                _t8 = Path(_tf.mkdtemp(prefix="cuoti_v420_"))
                try:
                    _a3_items = [PrintItem(number=str(i), text=f"A3 横版三列自检测试题干 {i}。", blank_lines=2)
                                 for i in range(1, 5)]
                    _a3_pdf = str(_t8 / "a3l.pdf")
                    build_pdf(_a3_items, _a3_pdf, PrintOptions(columns=3, page_size="A3L", show_blank=True))
                    _a3_ok = bool(Path(_a3_pdf).stat().st_size > 1000 and pdf_page_count(_a3_pdf) >= 1
                                  and "A3L" in PAGE_SIZES and getattr(PAGE_SIZES["A3L"][0], "real", PAGE_SIZES["A3L"][0]) > getattr(PAGE_SIZES["A3L"][1], "real", PAGE_SIZES["A3L"][1])
                                  and win.combo_paper.count() == 3 and win.combo_a3_cols.count() == 2
                                  and hasattr(win, "_sync_paper_controls"))
                finally:
                    shutil.rmtree(_t8, ignore_errors=True)
            except Exception:
                _tag_sort_ok = False
                _a3_ok = False
            try:
                # v4.3.0：坚果云备份（离线自检：密钥加解密 / 配置解析 / PROPFIND 解析 / 备份文件名 / 界面入口）
                _enc = cloud_backup.encode_secret("app-pwd-123")
                _sample_xml = (
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<d:multistatus xmlns:d="DAV:">'
                    '<d:response><d:href>/dav/Ant%e9%94%99%e9%a2%98%e6%9c%ac/</d:href>'
                    '<d:propstat><d:prop><d:displayname>Ant错题本</d:displayname>'
                    '<d:resourcetype><d:collection/></d:resourcetype></d:prop></d:propstat></d:response>'
                    '<d:response><d:href>/dav/Ant%e9%94%99%e9%a2%98%e6%9c%ac/cuoti_backup_20261228_213005.json</d:href>'
                    '<d:propstat><d:prop><d:displayname>cuoti_backup_20261228_213005.json</d:displayname>'
                    '<d:resourcetype/><d:getcontentlength>1234</d:getcontentlength>'
                    '<d:getlastmodified>Mon, 28 Dec 2026 13:30:05 GMT</d:getlastmodified>'
                    '</d:prop></d:propstat></d:response>'
                    '</d:multistatus>')
                _entries = cloud_backup.parse_multistatus(
                    _sample_xml, logical_dir="Ant错题本", self_path="/dav/Ant错题本/")
                _cfg = cloud_backup.cloud_config({"jianguoyun_user": "a@b.com", "jianguoyun_app_pwd": _enc,
                                                  "jianguoyun_dir": "/我的备份/ ", "jianguoyun_device_id": "ab12cd34",
                                                  "jianguoyun_keep": 5})
                _dt = datetime(2026, 12, 28, 21, 30, 5)
                _fn = cloud_backup.backup_filename(_dt)
                cloud_ok = bool(
                    _enc and not _enc.startswith("app-pwd") and cloud_backup.decode_secret(_enc) == "app-pwd-123"
                    and cloud_backup.encode_secret("") == "" and cloud_backup.decode_secret("plain-pwd") == "plain-pwd"
                    and len(_entries) == 1 and _entries[0]["name"] == "cuoti_backup_20261228_213005.json"
                    and _entries[0]["path"] == "Ant错题本/cuoti_backup_20261228_213005.json"
                    and _entries[0]["size"] == 1234 and not _entries[0]["is_dir"]
                    and _cfg["pwd"] == "app-pwd-123" and _cfg["dir"] == "我的备份" and _cfg["keep"] == 5
                    and _fn == "cuoti_backup_20261228_213005.json"
                    and cloud_backup._name_time(_fn) == "2026-12-28 21:30:05"
                    and cloud_backup.normalize_remote_dir("") == "Ant错题本"
                    and cloud_backup.normalize_remote_dir("../x\\y/") == "x/y"
                    and hasattr(win, "act_cloud") and hasattr(win, "btn_cloud_backup")
                    and hasattr(win, "_cloud_build_dialog") and hasattr(win, "_cloud_upload")
                    and hasattr(win, "_cloud_restore") and hasattr(win, "_cloud_on_upload_ok")
                    and hasattr(win, "_cloud_on_restore_ok") and hasattr(win, "_cloud_auto_backup_on_exit"))
            except Exception:
                cloud_ok = False
            try:
                # v4.4.0：错题移动（源错题本删除后编号往前递补；目标错题本末尾连续编号；字段随题保留）
                _nb_a = db.create_notebook("自检-移动源", "数学")
                _nb_b = db.create_notebook("自检-移动目标", "数学")
                _mq = [db.add_question({"notebook_id": _nb_a["id"], "title_text": f"移动自检题 {i}",
                                        "category": "几何", "question_tags": ["计算"],
                                        "figure_paths": [], "blank_lines": 3}) for i in range(1, 4)]
                _mb = db.add_question({"notebook_id": _nb_b["id"], "title_text": "目标已有题",
                                       "category": "面积"})
                _mv = db.move_questions([_mq[0]["id"], _mq[2]["id"]], _nb_b["id"])
                _aq = db.list_questions(_nb_a["id"])
                _bq = db.list_questions(_nb_b["id"])
                _noop = db.move_questions([_mb["id"]], _nb_b["id"])
                _empty = db.move_questions([], _nb_b["id"])
                moved_ok = bool(
                    _mv["moved"] == 2 and _mv["target_seqs"] == [2, 3]
                    and _mv["sources"] == [_nb_a["id"]]
                    and _mv["resequenced_sources"] == {_nb_a["id"]: 1}
                    and [q["seq"] for q in _aq] == [1] and _aq[0]["title_text"] == "移动自检题 2"
                    and [q["seq"] for q in _bq] == [1, 2, 3]
                    and [q["title_text"] for q in _bq] == ["目标已有题", "移动自检题 1", "移动自检题 3"]
                    and _bq[1]["category"] == "几何" and _bq[1]["blank_lines"] == 3
                    and db.parse_question_tags(_bq[1]["question_tags"]) == ["计算"]
                    and _noop["moved"] == 0 and _empty["moved"] == 0
                    and hasattr(win, "_move_question_dialog") and hasattr(win, "_move_questions_to")
                    and hasattr(win, "_on_move_dialog_accept") and hasattr(win, "_build_move_dialog"))
                db.delete_notebook(_nb_a["id"])
                db.delete_notebook(_nb_b["id"])
            except Exception:
                moved_ok = False
            info = (f"SELFTEST OK | OCR: {ocr_info} | Formula: {win.formula.engine_name} | "
                    f"AI4: {seg4} | DIS: {dis} | Infer: {infer_ok} | Reflow: {rf_ok} | "
                    f"Dedupe: {dedupe_ok} | FigPrint: {fig_ok} | ETextDOCX: {et_ok} | B5PrintPNG: {pr_ok} | "
                    f"Undo15: {undo_ok} | Orient: {orient_ok} | ReverseUI: {rev_ok} | WizardUI: {ui_ok} | PaperA4: {paper_ok} | "
                    f"QuadPick: {quad_ok} | MetaDB: {meta_ok} | ProtectHw: {protect_ok} | EraseBrush: {erase_ok} | "
                    f"QSearch: {qsearch_ok} | BackupIO: {backup_ok} | ChoiceLayout: {choice_ok} | "
                    f"MultiPage: {multipage_ok} | BankFigure: {bank_fig_ok} | FigureFlow: {figure_flow_ok} | "
                    f"Resequence: {resequence_ok} | CatManage: {cat_ok} | BleachProtect: {bleach_protect_ok} | ItemBlank: {item_blank_ok} | "
                    f"BankSort: {bank_sort_ok} | FigPos: {fig_pos_ok} | "
                    f"TagSort: {_tag_sort_ok} | A3Land: {_a3_ok} | CloudBackup: {cloud_ok} | MovedQ: {moved_ok} | "
                    f"Notebooks: {[(n['name'], n.get('count', 0)) for n in nbs]}")
            print(info, flush=True)
            _selftest_output(info)
            win._closing = True
            win.close()
            sys.exit(0)
        except Exception as exc:
            import traceback
            msg = "SELFTEST FAIL | " + repr(exc) + " | " + traceback.format_exc()
            print(msg, flush=True)
            _selftest_output(msg)
            win._closing = True
            win.close()
            sys.exit(1)
    win.show()
    sys.exit(app.exec())
