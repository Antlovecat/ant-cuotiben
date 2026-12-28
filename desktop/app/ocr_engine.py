"""OCR、题号智能分题、公式检测与 LaTeX 识别。

文字识别：RapidOCR (PP-OCRv4 ONNX，离线 CPU 可跑)
公式识别：自动调用 RapidLaTeXOCR / Pix2Text（若已安装），否则基于 OCR 文本规范化为 LaTeX 语法
分题思路：参考 margrop/wrong-notebook 的题号分题规则 + 双栏投影切分
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import cv2
import numpy as np

from .image_processing import crop_rect, trim_whitespace

SUB_NUM_RE = re.compile(r"^\s*[（(]\s*\d{1,3}\s*[)）]")
SECTION_HEAD_RE = re.compile(r"^[一二三四五六七八九十]{1,3}\s*[、.．]\s*\S")
QUESTION_NUM_RE = re.compile(
    r"^\s*(?:第\s*)?(\d{1,3})\s*(?:[.、．)）]|\s*题\b)|"
    r"^\s*[（(]\s*(\d{1,3})\s*[)）]|"
    r"^\s*(\d{1,3})\s*[.、．]\s*(?=\S)"
)
SECTION_RE = re.compile(r"^\s*[一二三四五六七八九十]+\s*[、．.]")
FORMULA_HINT_RE = re.compile(
    r"[=≠≈≤≥><±×÷√∑∏∫∞∠⊥∥△°παβγθλμΩ²³¹⁴°]|"
    r"\\?frac|\\?sqrt|\\?int|\\?sum|\^|\$|\d/\d|[（(][a-z][)）]"
)


@dataclass
class OCRChar:
    text: str
    box: tuple[int, int, int, int]
    score: float = 1.0


@dataclass
class OCRLine:
    box: tuple[int, int, int, int]
    text: str
    score: float
    column: int = 0
    chars: list[OCRChar] = field(default_factory=list)


@dataclass
class QuestionRegion:
    number: str
    rect: tuple[int, int, int, int]
    text: str
    lines: list[OCRLine] = field(default_factory=list)
    formulas: list[str] = field(default_factory=list)
    kind: str = "question"          # question / figure
    bound_to: object = None         # 配图绑定的题目 QuestionRegion
    saved_id: str = ""              # 已经入库对应的 DB 题目 id（避免重复入库）
    image_only: bool = False        # 纯几何图题：不以 OCR 文字为题面，直接用校正后的原图入题
    page_idx: int = 0               # 同屏多页导入时，该框所属页序号（0 起）
    page_rect: tuple[int, int, int, int] | None = None  # 页内局部坐标；None 时回退 rect
    merged_image: np.ndarray | None = None  # 跨页 / 跨栏拼合后的题面原图（优先于 rect 裁片）


class OCREngine:
    """中文 OCR 引擎：优先 RapidOCR 3.x（PP-OCRv6，含逐字框），回退旧版 RapidOCR。

    参考 PaddleOCR 3.7/3.8 的 PP-OCRv6 路线：手写体与混合排版识别明显强于 PP-OCRv4。
    """

    def __init__(self):
        self._engine = None
        self._engine_kind = ""
        self._init_error = ""
        self._word_box_ok = False

    @property
    def available(self) -> bool:
        return self._engine is not None

    @property
    def status(self) -> str:
        if self._engine is not None:
            if self._engine_kind == "rapidocr3":
                return "PP-OCRv6 离线推理 (RapidOCR 3.x)"
            return "PP-OCRv4 离线推理 (RapidOCR 1.x)"
        return f"OCR 未就绪: {self._init_error}" if self._init_error else "OCR 尚未初始化"

    def _ensure(self):
        if self._engine is not None:
            return
        # 优先新引擎 PP-OCRv6（2026 代，手写中文识别显著提升）
        try:
            from rapidocr import RapidOCR
            try:
                self._engine = RapidOCR(params={
                    "Global.log_level": "error",
                    "Global.return_word_box": True,
                })
                self._word_box_ok = True
            except Exception:
                self._engine = RapidOCR(params={"Global.log_level": "error"})
                self._word_box_ok = False
            self._engine_kind = "rapidocr3"
            self._init_error = ""
            return
        except Exception as exc:
            self._init_error = str(exc)
        # 兼容旧环境：回退 rapidocr_onnxruntime (PP-OCRv4)
        try:
            from rapidocr_onnxruntime import RapidOCR
            self._engine = RapidOCR()
            self._engine_kind = "rapidocr1"
            self._word_box_ok = False
            self._init_error = ""
        except Exception as exc:
            self._init_error = str(exc)

    @staticmethod
    def _poly_to_box(pts) -> tuple[int, int, int, int]:
        arr = np.asarray(pts, dtype=float).reshape(-1, 2)
        return (int(arr[:, 0].min()), int(arr[:, 1].min()),
                int(arr[:, 0].max()), int(arr[:, 1].max()))

    def _parse_chars(self, word_result) -> list[OCRChar]:
        chars: list[OCRChar] = []
        if not word_result:
            return chars
        try:
            for item in word_result:
                ch, score, pts = item[0], item[1], item[2]
                x1, y1, x2, y2 = self._poly_to_box(pts)
                if x2 - x1 < 1 or y2 - y1 < 1:
                    continue
                chars.append(OCRChar(str(ch), (x1, y1, x2, y2), float(score)))
        except Exception:
            return []
        return chars

    def recognize(self, img: np.ndarray) -> list[OCRLine]:
        """返回按阅读顺序排列的文字行（RapidOCR 3.x 同时带逐字框）。"""
        self._ensure()
        if self._engine is None:
            return []
        lines: list[OCRLine] = []
        if self._engine_kind == "rapidocr3":
            try:
                res = self._engine(img)
            except Exception as exc:
                self._init_error = str(exc)
                return []
            if res is None or not getattr(res, "txts", None):
                return []
            txts = list(res.txts or [])
            boxes = res.boxes
            scores = list(res.scores or [])
            word_results = list(res.word_results or []) if self._word_box_ok else []
            for i, text in enumerate(txts):
                try:
                    x1, y1, x2, y2 = self._poly_to_box(boxes[i])
                    if x2 - x1 < 2 or y2 - y1 < 2:
                        continue
                    chars = self._parse_chars(word_results[i]) if i < len(word_results) else []
                    lines.append(OCRLine((x1, y1, x2, y2), str(text).strip(),
                                         float(scores[i]) if i < len(scores) else 1.0,
                                         chars=chars))
                except Exception:
                    continue
            return lines
        # 旧版 rapidocr_onnxruntime
        try:
            result, _ = self._engine(img)
        except TypeError:
            result = self._engine(img)
        except Exception as exc:
            self._init_error = str(exc)
            return []
        if not result:
            return []
        for item in result:
            try:
                box, text, score = item[0], item[1], item[2]
                x1, y1, x2, y2 = self._poly_to_box(box)
                if x2 - x1 < 2 or y2 - y1 < 2:
                    continue
                lines.append(OCRLine((x1, y1, x2, y2), str(text).strip(), float(score)))
            except Exception:
                continue
        return lines


_CJK_RE = re.compile(r"^[\u4e00-\u9fff]$")
_FILL_OPEN = "（("
_FILL_CLOSE = "）)"
# 填空答案前常见的印刷提示字（“先向__”“行驶到__”“可能是在__”）
_FILL_CUE = set("向到在往从为是至于给用叫称填写答")


_HAND_MARK_SYMBOLS = set("×✗✕╳✘√✓✔☓")
_SOFT_ASCII_MARKS = set("xXvV")


def _is_cjk(ch: str) -> bool:
    return bool(_CJK_RE.match(ch or ""))


def _is_paren_mark(ch: str) -> bool:
    """括号里出现的手写判断符号（× / √ 等）。"""
    t = (ch or "").strip()
    return t in _HAND_MARK_SYMBOLS or (len(t) == 1 and t in _SOFT_ASCII_MARKS)


def _trailing_answer(chars: list[OCRChar]) -> tuple[list[int], bool]:
    """从行尾回溯 1~4 个汉字候选答案；若前面紧邻提示字/左括号则视为填空。"""
    j = len(chars) - 1
    content: list[int] = []
    while j >= 0 and _is_cjk(chars[j].text) and len(content) < 4:
        if chars[j].text in _FILL_CUE and content:
            break
        content.append(j)
        j -= 1
    content.reverse()
    cue_ok = j >= 0 and (chars[j].text in _FILL_CUE or chars[j].text in _FILL_OPEN)
    return content, cue_ok


def _add_char_rect(mask: np.ndarray, cbox: tuple[int, int, int, int],
                   clip: tuple[int, int, int, int] | None = None,
                   pad_x_ratio: float = 0.42, pad_y_ratio: float = 0.16):
    h, w = mask.shape[:2]
    x1, y1, x2, y2 = cbox
    # 手写答题字往往比 OCR 给出的单字框更宽（连笔/倾斜/字号更大），
    # 适当放大外扩范围才能把整个手写字擦净（邻行印刷字由 _protect_unmarked_chars 保护）。
    pad_x = max(10, int((y2 - y1) * pad_x_ratio))
    pad_y = max(6, int((y2 - y1) * pad_y_ratio))
    rx1, ry1, rx2, ry2 = x1 - pad_x, y1 - pad_y, x2 + pad_x, y2 + pad_y
    if clip is not None:
        # 不外溢到相邻文字行（避免把下一行印刷字的顶部一起擦掉）
        cx1, cy1, cx2, cy2 = clip
        rx1, ry1 = max(rx1, cx1), max(ry1, cy1)
        rx2, ry2 = min(rx2, cx2), min(ry2, cy2)
    cv2.rectangle(mask, (max(0, rx1), max(0, ry1)),
                  (min(w - 1, rx2), min(h - 1, ry2)), 255, -1)


_BRACKET_CHARS = set("（()）［］[]【】｛｝{}")


def _protect_unmarked_chars(mask: np.ndarray, lines: list[OCRLine],
                            marked: set[tuple[int, int]],
                            img: np.ndarray | None = None,
                            printed_prob: np.ndarray | None = None,
                            strength: int = 0):
    """把未被标记的字符框（即印刷体）从掩码里抠掉，避免擦手写时误伤相邻行的印刷字。

    括号字符的 OCR 框通常比字形宽很多（含右侧留白），会罩住紧挨括号的手写答案笔画；
    有原图时改为只保护框内“最左侧那一段连续墨迹”（即括号本身），其余留给手写擦除。

    printed_prob（4 类模型的印刷可能性图）传入后，只保护“确实像印刷体”的字符：
    手写算式 / 手写英文标注被 OCR 读成文字时（印刷占比很低）不再保护，否则会被永久保留擦不掉。
    strength=0/1/2 对应印刷占比阈值 0.55 / 0.68 / 0.86（加强档对手写更不留情）。
    """
    h, w = mask.shape[:2]
    ink = None
    colored = None
    low_ink = None
    if img is not None:
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
        if g.shape[:2] == (h, w):
            # 只把“中性灰/黑且偏深”的像素当作印刷字：括号细尖笔画偏浅（放到 215 阈值），
            # 而红/蓝彩笔压在印刷字上的笔画不算印刷字，不能被保护回来
            if img.ndim == 3:
                f = img.astype(np.int16)
                diff = f.max(axis=2) - f.min(axis=2)
                neutral = diff <= 50
                colored = (diff > 55) & (g < 200)
            else:
                neutral = np.ones(g.shape, bool)
            ink = (g < 215) & neutral
    if printed_prob is not None and ink is not None:
        try:
            lh, lw = printed_prob.shape[:2]
            low_ink = cv2.resize(ink.astype(np.uint8), (lw, lh), interpolation=cv2.INTER_AREA) > 0
            if not np.any(low_ink):
                low_ink = None
        except Exception:
            low_ink = None
            printed_prob = None
    else:
        printed_prob = None
    prot_thr = (0.55, 0.68, 0.86)[max(0, min(2, int(strength)))]

    def _looks_printed(box) -> bool:
        """该 OCR 字符框是否确实是印刷体（手写文字被 OCR 读出来时不保护）。"""
        if printed_prob is None or low_ink is None:
            return True
        try:
            lh, lw = printed_prob.shape[:2]
            bx1, by1, bx2, by2 = box
            a = max(0, min(lw - 1, int(bx1 * lw / max(1, w))))
            b = max(0, min(lh - 1, int(by1 * lh / max(1, h))))
            c = max(a + 1, min(lw, int(bx2 * lw / max(1, w)) + 1))
            d = max(b + 1, min(lh, int(by2 * lh / max(1, h)) + 1))
            sub = low_ink[b:d, a:c]
            if not np.any(sub):
                return True
            ratio = float(printed_prob[b:d, a:c][sub].mean())
            return ratio >= prot_thr
        except Exception:
            return True

    for lj, line in enumerate(lines):
        if colored is not None:
            # 整行以彩笔为主（红笔手写长句/批注）→ 这一行的“字”不是印刷体，不做保护
            lx1, ly1, lx2, ly2 = (max(0, v) for v in (line.box[0], line.box[1], line.box[2], line.box[3]))
            if lx2 > lx1 and ly2 > ly1 and float(colored[ly1:ly2, lx1:lx2].mean()) > 0.06:
                continue
        for cj, ch in enumerate(line.chars):
            if (lj, cj) in marked:
                continue
            if not _looks_printed(ch.box):
                continue
            x1, y1, x2, y2 = ch.box
            # 仅保护字符框核心区域（内缩 1px 避免边界误擦）
            xa, ya, xb, yb = max(0, x1 + 1), max(0, y1 + 1), min(w, x2 - 1), min(h, y2 - 1)
            if xb <= xa or yb <= ya:
                continue
            if ink is not None and (ch.text or "").strip() in _BRACKET_CHARS:
                sub = ink[ya:yb, xa:xb]
                if sub.any():
                    # 只保护括号字形所在的连通域（从字符框左侧起笔、高度接近整字），
                    # 既不截断括号弧线，也不会把右侧紧邻的手写答案一起保护
                    nn, lab = cv2.connectedComponents(sub.astype(np.uint8), connectivity=8)
                    bw_, bh_ = xb - xa, yb - ya
                    keep = np.zeros_like(sub)
                    for k in range(1, nn):
                        ys, xs = np.where(lab == k)
                        if ys.size == 0:
                            continue
                        if xs.min() <= max(2, int(0.40 * bw_)) and (ys.max() - ys.min() + 1) >= 0.40 * bh_:
                            keep[ys, xs] = True
                    # 只保留字符框左半部的字形像素：括号本体在左，右半部若粘连手写笔画不保护
                    keep[:, max(2, int(0.55 * bw_)):] = False
                    if keep.any():
                        msub = mask[ya:yb, xa:xb]
                        msub[keep] = 0
                        continue
            if ink is not None:
                # 只保护印刷墨迹像素本身，不保护叠压在字上的彩笔/手写笔画
                msub = mask[ya:yb, xa:xb]
                msub[(msub > 0) & ink[ya:yb, xa:xb]] = 0
            else:
                mask[ya:yb, xa:xb] = 0


def find_fillblank_answer_chars(lines: list[OCRLine]) -> list[tuple[int, int, str]]:
    """找出“填空括号里的手写答案”字符位置。

    规则（针对黑色手写与印刷体极像、像素分割模型抓不到的情况）：
    1. `向/到/在...（ 答案 ）`：括号前是提示字，括号内仅 1~4 个汉字 → 答案为手写；
    2. 左括号被手写覆盖/漏识别，行尾遗留 1~4 个汉字 + 下一行行首 `）`；
    3. 左括号后答案在行尾，行尾提示字 + 1~4 个汉字；
    4. 悬浮叠压在题干行上方的 1~4 字短 OCR 片段（如订正时补写的“公园”）。
    """
    marks: list[tuple[int, int, str]] = []
    used: set[tuple[int, int]] = set()

    def mark(li: int, cis: list[int], reason: str):
        for c in cis:
            if (li, c) not in used:
                used.add((li, c))
                marks.append((li, c, reason))

    # 悬浮短片段（先算，避免被后续当普通行处理）；允许夹杂顿号/逗号的短标注行（如“公园、超市”）
    short_flags = []
    for ln in lines:
        txt = ln.text.replace(" ", "").replace("\u3000", "")
        plain = re.sub(r"[、，,;；]", "", txt)
        is_short = (bool(ln.chars) and 1 <= len(plain) <= 4 and all(_is_cjk(c) for c in plain))
        is_list = (bool(ln.chars) and 1 <= len(plain) <= 8 and all(_is_cjk(c) for c in plain)
                   and len(plain) < len(txt) and not SECTION_HEAD_RE.match(txt))
        short_flags.append(is_short or is_list)
    for i, a in enumerate(lines):
        if not short_flags[i]:
            continue
        ax1, ay1, ax2, ay2 = a.box
        aw, ah = ax2 - ax1, ay2 - ay1
        if ah <= 0 or aw <= 0:
            continue
        for j, b in enumerate(lines):
            if i == j or short_flags[j]:
                continue
            # 仅与“题号/括号小题”这类印刷题干行叠压时才算悬浮手写；
            # 避免把与手写长句 OCR 框相邻的示意图标签（如“汽车站/学校”）误判为手写。
            if not (re.search(r"\d", b.text) and
                    ("（" in b.text or "(" in b.text or
                     re.match(r"^\s*\d{1,2}\s*[.、．)]", b.text) or "。" in b.text)):
                continue
            bx1, by1, bx2, by2 = b.box
            ix = max(0, min(ax2, bx2) - max(ax1, bx1))
            iy = max(0, min(ay2, by2) - max(ay1, by1))
            horiz_gap = max(0, max(ax1, bx1) - min(ax2, bx2))
            ok_x = (ix / aw > 0.15) or (horiz_gap < 0.35 * ah)
            min_h = max(1, min(ah, by2 - by1))
            if ok_x and 0.08 < iy / min_h < 0.85 and (bx2 - bx1) > aw * 1.2:
                mark(i, list(range(len(a.chars))), "stray-overlap")
                break

    for li, line in enumerate(lines):
        chars = line.chars
        n = len(chars)
        if not n:
            continue
        # 规则0：括号内的手写判断符号（× / √ / ✓ 等），如“飘扬。（×）”
        for i in range(n):
            if chars[i].text not in _FILL_OPEN:
                continue
            close_idx = None
            for k in range(i + 1, min(n, i + 6)):
                if chars[k].text in _FILL_CLOSE:
                    close_idx = k
                    break
            stop = close_idx if close_idx is not None else n
            between = list(range(i + 1, stop))
            syms = [c for c in between if _is_paren_mark(chars[c].text)]
            only_marks = syms and all(_is_paren_mark(chars[c].text) or chars[c].text.strip() == "" for c in between)
            if syms and only_marks:
                mark(li, syms, "paren-symbol")
                if close_idx is not None:
                    i = close_idx
                    continue
        # 规则1/3：括号前是提示字的括号内容 / 左括号未闭合的答案
        i = 0
        while i < n:
            ch = chars[i].text
            if ch in _FILL_OPEN and i > 0 and chars[i - 1].text in _FILL_CUE:
                close_idx = None
                for k in range(i + 1, min(n, i + 6)):
                    if chars[k].text in _FILL_CLOSE:
                        close_idx = k
                        break
                    if chars[k].text in _FILL_OPEN:
                        break
                if close_idx is not None:
                    content = list(range(i + 1, close_idx))
                    if 1 <= len(content) <= 4 and all(_is_cjk(chars[c].text) for c in content):
                        mark(li, content, "paren-fill")
                        i = close_idx + 1
                        continue
                else:
                    content = []
                    for c in range(i + 1, n):
                        if _is_cjk(chars[c].text):
                            content.append(c)
                        else:
                            break
                    if 1 <= len(content) <= 4:
                        mark(li, content, "open-unmatched")
                        i += len(content) + 1
                        continue
            i += 1
        # 规则2：行首右括号 → 上一行行尾提示字后的手写答案
        if chars[0].text in _FILL_CLOSE:
            pj = li - 1
            while pj >= 0 and not lines[pj].chars:
                pj -= 1
            if pj >= 0:
                content, cue_ok = _trailing_answer(lines[pj].chars)
                if content and cue_ok:
                    mark(pj, content, "close-line-start")
        # 规则2b：同行右括号，前面有提示字但左括号漏识别（如 “先向东北）”）
        for i in range(1, n):
            if chars[i].text in _FILL_CLOSE:
                content, cue_ok = _trailing_answer(chars[:i])
                if content and cue_ok:
                    mark(li, content, "close-after-cue")
    return marks


def fillblank_handwriting_mask(shape: tuple[int, ...], lines: list[OCRLine],
                               img: np.ndarray | None = None) -> np.ndarray:
    """根据 OCR 逐字框生成“填空手写答案”清除掩码（uint8 0/255）。

    img：可选的原图（未漂白前）；传入后括号只保护字形本身，不罩住紧邻括号的手写笔画。
    """
    mask = np.zeros(shape[:2], np.uint8)
    if not lines:
        return mask
    marks = find_fillblank_answer_chars(lines)
    for li, ci, _reason in marks:
        _add_char_rect(mask, lines[li].chars[ci].box)
    if marks:
        _protect_unmarked_chars(mask, lines, {(li, ci) for li, ci, _ in marks}, img=img)
    if np.any(mask):
        mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=1)
    return mask


RESIDUE_REASONS = ("stray-overlap", "paren-symbol")


def residue_handwriting_mask(shape: tuple[int, ...], lines: list[OCRLine],
                             img: np.ndarray | None = None):
    """清理后图像上的“残留手写”掩码：仅针对悬浮短标注（如补写的“公园”）与括号内 ×/√ 符号。

    用于一键预处理后的二次兜底：预处理后 OCR 仍发现这类片段，直接擦白后重新识别。
    返回 (mask, 命中字符数)。
    """
    mask = np.zeros(shape[:2], np.uint8)
    if not lines:
        return mask, 0
    marks = [(li, ci) for li, ci, why in find_fillblank_answer_chars(lines) if why in RESIDUE_REASONS]
    for li, ci in marks:
        _add_char_rect(mask, lines[li].chars[ci].box)
    if marks:
        _protect_unmarked_chars(mask, lines, set(marks), img=img)
    if np.any(mask):
        mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=1)
    return mask, len(marks)


def detect_columns(lines: list[OCRLine], img_width: int, columns: int = 0) -> int:
    """自动判断单栏/双栏；columns=1/2 时强制。"""
    if columns in (1, 2):
        return columns
    if not lines or img_width < 600:
        return 1
    center_lo, center_hi = int(img_width * 0.40), int(img_width * 0.60)
    # 统计跨中缝的行：如果几乎所有行都局限在左半或右半，则是双栏
    left, right, crossing = 0, 0, 0
    for ln in lines:
        x1, _, x2, _ = ln.box
        if x1 < center_lo and x2 > center_hi:
            crossing += 1
        elif (x1 + x2) / 2 < img_width * 0.5:
            left += 1
        else:
            right += 1
    total = left + right + crossing
    if total >= 8 and left >= 3 and right >= 3 and crossing / total < 0.18:
        return 2
    return 1


def _extract_num(text: str) -> int | None:
    m = QUESTION_NUM_RE.match(text)
    if not m:
        return None
    for g in m.groups():
        if g is not None:
            n = int(g)
            # 过滤年份、页码等大数，以及小数 "...3.14"
            if 1 <= n <= 99 and not re.match(r"^\s*" + str(n) + r"\s*[.．]\d", text):
                return n
    return None


def _sort_lines(lines: list[OCRLine], col_x1: int, col_x2: int, line_tol: float = 12.0) -> list[OCRLine]:
    """按行聚类，再按行内 x 排序，避免双栏/错位行乱序。"""
    if not lines:
        return []
    rows = []
    for ln in sorted(lines, key=lambda l: (l.box[1] + l.box[3]) / 2):
        cy = (ln.box[1] + ln.box[3]) / 2
        placed = False
        for row in rows:
            if abs(row[0] - cy) <= line_tol:
                row[1].append(ln)
                row[0] = sum((l.box[1] + l.box[3]) / 2 for l in row[1]) / len(row[1])
                placed = True
                break
        if not placed:
            rows.append([cy, [ln]])
    rows.sort(key=lambda r: r[0])
    out = []
    for _, row_lines in rows:
        row_lines.sort(key=lambda l: l.box[0])
        out.extend(row_lines)
    return out


def split_questions(img: np.ndarray, lines: list[OCRLine], columns: int = 0) -> list[QuestionRegion]:
    """按题号 + 栏位把整页切分为候选题目区域。"""
    if not lines:
        return []
    ncols = detect_columns(lines, img.shape[1], columns)
    split_x = img.shape[1] // 2 if ncols == 2 else img.shape[1]

    col_lines: list[list[OCRLine]] = [[] for _ in range(ncols)]
    for ln in lines:
        cx = (ln.box[0] + ln.box[2]) / 2
        # 跨中缝的长行归到左栏（常见于通栏题干），否则按中心分配
        idx = 0 if (ln.box[2] - ln.box[0] > split_x * 0.75) else min(ncols - 1, int(cx / max(1, split_x)))
        col_lines[idx].append(ln)

    regions: list[QuestionRegion] = []
    for ci, clines in enumerate(col_lines):
        clines = _sort_lines(clines, ci * split_x, (ci + 1) * split_x)
        if not clines:
            continue
        col_x1 = 0 if ncols == 1 else (0 if ci == 0 else split_x)
        col_x2 = img.shape[1] if ncols == 1 else (split_x if ci == 0 else img.shape[1])

        # 找候选题号行（含"（1）"型小题号；若本栏已有主大题号，则小题号不单独切题）
        raw_cands = [(i, _extract_num(ln.text)) for i, ln in enumerate(clines)]
        raw_cands = [(i, n) for i, n in raw_cands if n is not None]
        main_cands = [(i, n) for i, n in raw_cands if not SUB_NUM_RE.match(clines[i].text)]
        candidates = main_cands if main_cands else raw_cands
        valid: list[tuple[int, int]] = []
        for i, n in candidates:
            if not valid:
                if 1 <= n <= 10:
                    valid.append((i, n))
            elif (n > valid[-1][1] and n - valid[-1][1] <= 5) or (n == 1 and valid[-1][1] >= 2):
                # 允许中间题号被手写/污渍遮挡而跳号；遇到 "四、解决问题" 后从 1 重新编号的大题也切开
                valid.append((i, n))
        # 若只识别出 0/1 个题号，仍按"每栏一题"输出，避免丢内容
        if not valid:
            valid = [(0, 0)]
        starts = [i for i, _ in valid]
        for k, start in enumerate(starts):
            end = starts[k + 1] if k + 1 < len(starts) else len(clines)
            group = clines[start:end]
            # 大题标题行（如"四、解决问题"）不作为题目内容：去掉组尾/组首的标题行
            while group and SECTION_HEAD_RE.match(group[-1].text.strip()):
                group = group[:-1]
            while group and SECTION_HEAD_RE.match(group[0].text.strip()):
                group = group[1:]
            if not group:
                continue
            # 过滤页眉/页码等非题内容（首段无题号且太短）
            number = str(valid[k][1]) if valid[k][1] > 0 else ""
            if not number and len("".join(g.text for g in group)) < 12 and k == 0:
                continue
            x1 = max(col_x1, min(g.box[0] for g in group) - 12)
            y1 = max(0, min(g.box[1] for g in group) - 10)
            x2 = min(col_x2, max(g.box[2] for g in group) + 12)
            y2 = min(img.shape[0], max(g.box[3] for g in group) + 12)
            text = "\n".join(g.text for g in group)
            formulas = detect_formula_snippets(text)
            regions.append(QuestionRegion(number=number, rect=(x1, y1, x2, y2),
                                          text=text, lines=group, formulas=formulas))
    regions.sort(key=lambda r: (r.rect[0] // max(1, split_x), r.rect[1]))
    return regions


def detect_figure_regions(img: np.ndarray, regions: list[QuestionRegion],
                          lines: list[OCRLine] | None = None) -> list[QuestionRegion]:
    """自动寻找不属于 OCR 文字的较大图形区域（几何图/路线图/统计图/表格），绑定到题目。

    兜底式启发：擦掉文字行覆盖区域后，剩余墨迹闭运算连通域若面积/尺寸足够大且不过分细长，
    即视为配图区域，作为 kind="figure" 的 region 插到所属题目之后。
    """
    if img is None or not regions:
        return regions
    try:
        gray = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape[:2]
        _, ink = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        erased: list = []
        for reg in regions:
            erased.extend(reg.lines)
        if lines:
            erased.extend(lines)      # 全部 OCR 文字行（含标题/页眉）都擦掉，避免把标题误当配图
        seen = set()
        for ln in erased:
            k = (tuple(int(v) for v in ln.box), ln.text)
            if k in seen:
                continue
            seen.add(k)
            x1, y1, x2, y2 = ln.box
            cv2.rectangle(ink, (max(0, x1 - 6), max(0, y1 - 5)),
                          (min(w - 1, x2 + 6), min(h - 1, y2 + 5)), 0, -1)
        # 去掉页边与页脚区域
        ink[: max(1, int(h * 0.025)), :] = 0
        ink[int(h * 0.935):, :] = 0
        ink[:, : max(1, int(w * 0.02))] = 0
        ink[:, int(w * 0.98):] = 0
        merged = cv2.morphologyEx(ink, cv2.MORPH_CLOSE,
                                  cv2.getStructuringElement(cv2.MORPH_RECT, (21, 9)))
        merged = cv2.dilate(merged, np.ones((3, 3), np.uint8), iterations=1)
        num, _labels, stats, _ = cv2.connectedComponentsWithStats(merged, 8)
        page_area = h * w
        comps = []
        for i in range(1, num):
            x, y, cw, ch, area = (int(stats[i, cv2.CC_STAT_LEFT]), int(stats[i, cv2.CC_STAT_TOP]),
                                  int(stats[i, cv2.CC_STAT_WIDTH]), int(stats[i, cv2.CC_STAT_HEIGHT]),
                                  int(stats[i, cv2.CC_STAT_AREA]))
            if cw < 60 or ch < 36:
                continue
            if area < 0.0025 * page_area or area > 0.35 * page_area:
                continue
            if cw > 0.95 * w and ch < 0.02 * h:      # 通栏横线
                continue
            if cw / max(1, ch) > 9 and ch < 0.06 * h:  # 过细的分隔线/下划线
                continue
            comps.append((x, y, cw, ch))
        if not comps:
            return regions
        qs = [r for r in regions if r.kind == "question"]
        attached: dict[int, list[tuple[int, int, int, int]]] = {}
        for (x, y, cw, ch) in comps:
            cx = x + cw / 2
            best, best_score = None, -1.0
            for q in qs:
                qx1, qy1, qx2, qy2 = q.rect
                overlap = max(0, min(x + cw, qx2) - max(x, qx1)) / max(1, cw)
                if overlap < 0.20:
                    continue
                if y < qy1 - 0.02 * h:   # 明显位于题目上方的（标题/页眉）不算配图
                    continue
                # 配图通常在题干下方或题干包围盒内
                dist = max(0, y - qy2)
                if dist > 0.55 * h:
                    continue
                score = overlap * 2.0 - dist / max(1.0, h)
                if score > best_score:
                    best_score, best = score, q
            if best is not None:
                attached.setdefault(id(best), []).append((x, y, cw, ch))
        if not attached:
            return regions
        out: list[QuestionRegion] = []
        for q in qs:
            out.append(q)
            for (x, y, cw, ch) in sorted(attached.get(id(q), []), key=lambda b: b[1]):
                x1, y1 = max(0, x - 8), max(0, y - 8)
                x2, y2 = min(w, x + cw + 8), min(h, y + ch + 8)
                if (x2 - x1) * (y2 - y1) > 0.3 * page_area:
                    continue
                out.append(QuestionRegion(number="", rect=(x1, y1, x2, y2), text="",
                                          kind="figure", bound_to=q))
        return out
    except Exception:
        return regions


detect_figures = detect_figure_regions  # 兼容短名


MATH_SEG_RE = re.compile(r"[0-9a-zA-Z+\-*/=≠≈≤≥><()（）²³¹⁴π√°^,.：:\s]{3,}")


def detect_formula_snippets(text: str) -> list[str]:
    """从 OCR 文本中抽取数学公式片段（剔除中文题干部分）。"""
    out = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        for m in MATH_SEG_RE.finditer(s):
            seg = m.group(0).strip(" ，。、：:.,;；()（）")
            if len(seg) < 3:
                continue
            if not re.search(r"[=≠≈≤≥><+\-*/×÷√²³^π°]", seg):
                continue
            if not re.search(r"[\d]", seg):
                continue
            if len(re.findall(r"[a-zA-Z]", seg)) > 8:
                continue
            seg = re.sub(r"\s+", " ", seg)
            if seg not in out:
                out.append(seg)
        if len(out) >= 4:
            break
    return out[:4]


detect_formulas = detect_formula_snippets  # 兼容别名


class FormulaRecognizer:
    """公式工具调度器：优先调用本地 ONNX 公式识别模型，输出 LaTeX。"""

    def __init__(self, mode: str = "auto"):
        self.mode = mode
        self._engine = None
        self._engine_name = "ocr_fallback"
        self._init()

    @property
    def engine_name(self) -> str:
        return self._engine_name

    def _init(self):
        if self.mode in ("auto", "rapidlatexocr"):
            try:
                from rapidlatexocr import LatexOCR
                self._engine = LatexOCR()
                self._engine_name = "RapidLaTeXOCR(ONNX)"
                return
            except Exception:
                pass
        if self.mode in ("auto", "pix2text"):
            try:
                from pix2text import Pix2Text
                self._engine = Pix2Text()
                self._engine_name = "Pix2Text(ONNX)"
                return
            except Exception:
                pass

    def recognize(self, crop: np.ndarray | None, fallback_text: str = "") -> str:
        """返回 LaTeX 字符串（含 $ 包裹）。crop 为 None 时仅对 OCR 文本做规范化。"""
        if crop is not None and crop.size > 0:
            crop = trim_whitespace(crop)
        else:
            crop = None
        if crop is not None and self._engine is not None:
            try:
                if self._engine_name.startswith("RapidLaTeXOCR"):
                    pil_img = __import__("PIL").Image.fromarray(
                        cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
                    latex = str(self._engine(pil_img)).strip()
                else:
                    latex = str(self._engine.recognize(crop, file_type="formula")).strip()
                latex = latex.strip("$").strip()
                if latex:
                    return f"${latex}$" if "\n" not in latex else f"$$\n{latex}\n$$"
            except Exception:
                pass
        # 兜底：把 OCR 识别到的公式文本做基础规范化
        s = fallback_text.strip()
        if not s:
            return ""
        s = s.replace("×", r"\times ").replace("÷", r"\div ").replace("≤", r"\le ")
        s = s.replace("≥", r"\ge ").replace("≠", r"\ne ").replace("√", r"\sqrt{}")
        s = s.replace("π", r"\pi ").replace("°", r"^\circ ").replace("²", "^2").replace("³", "^3")
        if "=" in s or "+" in s or "-" in s or r"\times" in s:
            return f"${s}$"
        return s
