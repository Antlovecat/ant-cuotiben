"""图像预处理：透视矫正、文字正立、去手写、清晰化、框选拼合。

借鉴开源思路：
- 手写擦除：颜色笔迹分割 + 连通域几何异常检测 + OpenCV Telea 修复
  (参考 zongyi1999/TextRemoval、Dodo8964/Image-Cleaner、peiKanguu/Smart-text-removal-3.0)
- 清晰化：CLAHE + 双边去噪 + USM 锐化
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import cv2
import numpy as np
from PIL import Image, ImageOps


@dataclass
class PreprocessResult:
    image: np.ndarray          # 处理后的 BGR 图像
    handwriting_mask: np.ndarray | None = None
    angle: float = 0.0         # 纠偏角度
    rotation: int = 0          # 90 度整数倍旋转次数（逆时针）
    perspective_ok: bool = False
    residue_removed: int = 0   # 残留清理阶段擦掉的悬浮手写字符数


def load_image(path_or_bytes) -> np.ndarray:
    """读取图片，自动按 EXIF 方向旋转，返回 BGR。"""
    pil = Image.open(path_or_bytes)
    pil = ImageOps.exif_transpose(pil)
    if pil.mode not in ("RGB", "L"):
        pil = pil.convert("RGB")
    arr = np.array(pil)
    if arr.ndim == 2:
        return cv2.cvtColor(arr, cv2.COLOR_GRAY2BGR)
    return cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)


def save_image(img: np.ndarray, path: str, quality: int = 92) -> str:
    """保存图片（用 PIL 写盘以兼容中文路径）。"""
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB) if img.ndim == 3 else img
    pil = Image.fromarray(rgb)
    ext = path.lower().rsplit(".", 1)[-1]
    if ext in ("jpg", "jpeg"):
        pil.save(path, quality=quality)
    else:
        pil.save(path)
    return path


def clarity_score(img: np.ndarray) -> float:
    """清晰度评分：拉普拉斯方差（对焦）+ 分辨率因子，用于挑选清晰原题配图。"""
    if img is None or img.size == 0:
        return 0.0
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    h, w = gray.shape[:2]
    if h < 20 or w < 20:
        return 0.0
    lap = cv2.Laplacian(gray, cv2.CV_64F)
    focus = float(lap.var())
    res_factor = min(1.0, math.sqrt((h * w) / (600.0 * 800.0)))
    return focus * res_factor


def _largest_quad(gray: np.ndarray):
    """检测纸张外轮廓四点。"""
    small = cv2.resize(gray, None, fx=0.5, fy=0.5) if gray.shape[1] > 1600 else gray
    blur = cv2.bilateralFilter(small, 5, 40, 40)
    edges = cv2.Canny(blur, 30, 90)
    edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:8]
    scale_x = gray.shape[1] / small.shape[1]
    scale_y = gray.shape[0] / small.shape[0]
    for c in contours:
        area = cv2.contourArea(c)
        if area < 0.25 * small.shape[0] * small.shape[1]:
            continue
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.02 * peri, True)
        if len(approx) == 4:
            pts = approx.reshape(4, 2).astype(np.float32)
            pts[:, 0] *= scale_x
            pts[:, 1] *= scale_y
            return _order_points(pts)
    return None


def _order_points(pts: np.ndarray) -> np.ndarray:
    s = pts.sum(axis=1)
    tl = pts[np.argmin(s)]
    br = pts[np.argmax(s)]
    diff = np.diff(pts, axis=1)
    tr = pts[np.argmin(diff)]
    bl = pts[np.argmax(diff)]
    return np.array([tl, tr, br, bl], dtype=np.float32)


def rectify_perspective(img: np.ndarray) -> tuple[np.ndarray, bool]:
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    quad = _largest_quad(gray)
    if quad is None:
        return img, False
    tl, tr, br, bl = quad
    w1 = np.linalg.norm(br - bl)
    w2 = np.linalg.norm(tr - tl)
    h1 = np.linalg.norm(tr - br)
    h2 = np.linalg.norm(tl - bl)
    max_w = int(max(w1, w2))
    max_h = int(max(h1, h2))
    # 过滤明显不合理（细长条）的四边形
    if max_w < 100 or max_h < 100 or max_w / max_h > 4 or max_h / max_w > 4:
        return img, False
    dst = np.array([[0, 0], [max_w - 1, 0], [max_w - 1, max_h - 1], [0, max_h - 1]], np.float32)
    M = cv2.getPerspectiveTransform(quad, dst)
    out = cv2.warpPerspective(img, M, (max_w, max_h), borderValue=(255, 255, 255))
    return out, True


def rectify_perspective_points(img: np.ndarray, pts) -> tuple[np.ndarray, bool]:
    """按用户选定的 4 个角点做透视矫正（适合几何题拍照弯曲 / 只校正图形局部）。

    pts 为 4 个图像坐标点（顺序不限，内部按左上 / 右上 / 右下 / 左下归一化）。
    输出尺寸取四边形对边的较大长度，保持原始像素比例；四边过短、共线或近似退化时返回 (img, False)。
    """
    if img is None or img.size == 0:
        return img, False
    try:
        arr = np.asarray(pts, np.float32).reshape(-1, 2)
    except Exception:
        return img, False
    if arr.shape[0] != 4 or not np.isfinite(arr).all():
        return img, False
    h, w = img.shape[:2]
    # 角点允许略超出画面（用户点在选择框边缘），夹回图像范围
    arr[:, 0] = np.clip(arr[:, 0], 0, w - 1)
    arr[:, 1] = np.clip(arr[:, 1], 0, h - 1)
    quad = _order_points(arr)
    tl, tr, br, bl = quad
    sides = [float(np.linalg.norm(tr - tl)), float(np.linalg.norm(br - tr)),
             float(np.linalg.norm(bl - br)), float(np.linalg.norm(tl - bl))]
    if min(sides) < 24:
        return img, False
    w1 = float(np.linalg.norm(br - bl))
    w2 = float(np.linalg.norm(tr - tl))
    h1 = float(np.linalg.norm(tr - br))
    h2 = float(np.linalg.norm(tl - bl))
    out_w = int(round(max(w1, w2)))
    out_h = int(round(max(h1, h2)))
    if out_w < 40 or out_h < 40:
        return img, False
    if out_w / max(1, out_h) > 20 or out_h / max(1, out_w) > 20:
        return img, False
    # 四点围成的面积过小（近似共线 / 重复点）时拒绝
    area = abs(float(cv2.contourArea(quad.astype(np.float32))))
    if area < 600 or area < 0.004 * h * w:
        return img, False
    # 输出过大的上限保护（避免极端坐标把内存撑爆）
    max_side = 6000
    if max(out_w, out_h) > max_side:
        scale = max_side / float(max(out_w, out_h))
        out_w, out_h = max(1, int(out_w * scale)), max(1, int(out_h * scale))
    dst = np.array([[0, 0], [out_w - 1, 0], [out_w - 1, out_h - 1], [0, out_h - 1]], np.float32)
    M = cv2.getPerspectiveTransform(quad, dst)
    out = cv2.warpPerspective(img, M, (out_w, out_h), flags=cv2.INTER_CUBIC,
                              borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255))
    return out, True


def estimate_skew_angle(gray: np.ndarray) -> float:
    """估计倾斜角（度，正值表示需要逆时针旋转）。"""
    h, w = gray.shape[:2]
    scale = 1200.0 / max(h, w)
    if scale < 1:
        gray = cv2.resize(gray, None, fx=scale, fy=scale)
    inv = 255 - gray
    _, bw = cv2.threshold(inv, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    edges = cv2.Canny(bw, 50, 150)
    lines = cv2.HoughLinesP(edges, 1, np.pi / 720, threshold=40, minLineLength=60, maxLineGap=8)
    angles = []
    if lines is not None:
        for l in lines[:400]:
            vals = np.asarray(l).reshape(-1)
            if vals.size < 4:
                continue
            x1, y1, x2, y2 = vals[:4]
            dx, dy = x2 - x1, y2 - y1
            length = math.hypot(dx, dy)
            if length < 40:
                continue
            ang = math.degrees(math.atan2(dy, dx))
            # 取接近水平或垂直的线，统一折算到 [-15, 15]
            if abs(ang) < 15:
                angles.append((ang, length))
            elif abs(abs(ang) - 90) < 15:
                angles.append((ang - 90 if ang > 0 else ang + 90, length))
            elif abs(abs(ang) - 180) < 15:
                angles.append((ang - 180 if ang > 0 else ang + 180, length))
    if angles:
        angles.sort(key=lambda t: t[1], reverse=True)
        weighted = sum(a * w_ for a, w_ in angles[:60]) / sum(w_ for _, w_ in angles[:60])
        if abs(weighted) <= 15:
            return float(weighted)

    # 回退：投影方差最大化（在 -12..12 度搜索）
    best_ang, best_var = 0.0, -1.0
    for ang in np.arange(-12, 12.1, 1.0):
        rotated = _rotate_gray(bw, ang, border=0)
        proj = np.sum(rotated > 0, axis=1).astype(np.float64)
        var = float(np.var(np.diff(proj)))
        if var > best_var:
            best_var, best_ang = var, float(ang)
    return best_ang


def _rotate_gray(gray: np.ndarray, angle: float, border: int = 255) -> np.ndarray:
    h, w = gray.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    cos, sin = abs(M[0, 0]), abs(M[0, 1])
    nw, nh = int(h * sin + w * cos), int(h * cos + w * sin)
    M[0, 2] += nw / 2 - w / 2
    M[1, 2] += nh / 2 - h / 2
    return cv2.warpAffine(gray, M, (nw, nh), flags=cv2.INTER_NEAREST,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=border)


def rotate_image(img: np.ndarray, angle: float) -> np.ndarray:
    """旋转图片，白色填充边角。"""
    if abs(angle) < 0.05:
        return img
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    cos, sin = abs(M[0, 0]), abs(M[0, 1])
    nw, nh = int(h * sin + w * cos), int(h * cos + w * sin)
    M[0, 2] += nw / 2 - w / 2
    M[1, 2] += nh / 2 - h / 2
    return cv2.warpAffine(img, M, (nw, nh), flags=cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255))


def _ocr_line_center_y(box) -> float:
    """OCR 行框中心 y。兼容 (x1, y1, x2, y2) 与四点坐标 [(x, y), ...] 两种格式。"""
    try:
        arr = np.asarray(box, dtype=float)
    except Exception:
        return 0.0
    if arr.ndim == 2 and arr.shape[1] >= 2:
        return float(arr[:, 1].mean())
    if arr.size >= 4:
        return float((arr[1] + arr[3]) / 2.0)
    return 0.0


def _ocr_orientation_score(ocr_result) -> float:
    """给一组 OCR 行打分：题号自上而下递增、行首为题干起始词，说明是正立。"""
    if not ocr_result:
        return 0.0
    import re as _re
    nums = []
    start_bonus = 0.0
    stems = ("已知", "求", "计算", "解", "化简", "如图", "若", "设", "小明", "一个", "下列")
    for box, text, score in ocr_result:
        cy = _ocr_line_center_y(box)
        m = _re.match(r"^\s*(?:第\s*)?(\d{1,2})\s*[.、．)）]", str(text))
        if m:
            nums.append((cy, int(m.group(1))))
        s = str(text).strip()
        if any(s.startswith(k) for k in stems):
            start_bonus += float(score)
    nums.sort()
    momentum = 0.0
    for (_, a), (_, b) in zip(nums, nums[1:]):
        if b == a + 1:
            momentum += 3.0
        elif b < a:
            momentum -= 2.0
    confidence = sum(float(x[2]) for x in ocr_result) / len(ocr_result)
    return momentum + start_bonus + confidence


def detect_orientation(img: np.ndarray, ocr_lines: list[str] | None = None,
                       ocr_engine=None) -> int:
    """判断需要逆时针旋转 90 度的次数（0/1/2/3），让文字正立。

    1) 水平/垂直投影判断是否需要 90° 旋转（等比缩到长边 900 后再统计，
       横排文字逐行墨迹起伏大，竖排 / 旋转 90° 则逐列起伏大）；
    2) 若有 OCR 引擎，比较 0° 与 180° 的题号递增动量 + 题干起始词得分；
    3) 无 OCR 时默认不倒置（避免误判），用户可手动旋转。
    """
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    h, w = gray.shape[:2]
    if h < 16 or w < 16:
        return 0
    # 等比缩放（此前分别截断宽高会把横长条压成接近正方形，导致横排误判成竖排旋转 90°）
    scale = min(1.0, 900.0 / float(max(h, w)))
    small = cv2.resize(gray, (max(8, int(round(w * scale))), max(8, int(round(h * scale)))),
                       interpolation=cv2.INTER_AREA)
    inv = 255 - small
    _, bw = cv2.threshold(inv, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    row_energy = np.sum(bw > 0, axis=1).astype(float)
    col_energy = np.sum(bw > 0, axis=0).astype(float)
    if row_energy.sum() < 20:
        return 0  # 空白 / 几乎无墨迹，不做旋转
    row_var = np.var(np.diff(row_energy)) if row_energy.size > 1 else 0.0
    col_var = np.var(np.diff(col_energy)) if col_energy.size > 1 else 0.0
    if row_var <= 0:
        quarter_turn = 1 if col_var > 0 else 0
    else:
        # 实测正立试卷该比值 0.04~0.76，旋转 90° 后 1.33~23；取 1.2 留出余量
        quarter_turn = 1 if col_var > row_var * 1.2 else 0
    if quarter_turn:
        img = np.rot90(img, quarter_turn).copy()
    upside = _detect_upside_down(img, ocr_engine=ocr_engine)
    return (quarter_turn + upside) % 4


def _detect_upside_down(img: np.ndarray, ocr_lines: list[str] | None = None,
                        ocr_engine=None) -> int:
    """判断 0 度还是 180 度，返回 0 或 2（OCR 题号递增 + 题干起始词投票）。"""
    if ocr_engine is not None and hasattr(ocr_engine, "recognize"):
        try:
            small = cv2.resize(img, None, fx=0.7, fy=0.7)
            l0 = ocr_engine.recognize(small)
            l180 = ocr_engine.recognize(np.rot90(small, 2).copy())
            r0 = [(l.box, l.text, l.score) for l in l0]
            r180 = [(l.box, l.text, l.score) for l in l180]
            s0, s180 = _ocr_orientation_score(r0), _ocr_orientation_score(r180)
            if abs(s180 - s0) > 1.0:
                return 2 if s180 > s0 else 0
        except Exception:
            pass
    return 0


def _find_model_path(filename: str = "handwriting_segmenter.onnx"):
    """查找随软件分发的 ONNX 模型（手写分割 / 黑白手写检测）。"""
    import sys
    from pathlib import Path
    candidates = []
    if getattr(sys, "frozen", False):
        base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
        candidates += [base / "models" / filename,
                       base / "assets" / "models" / filename,
                       base.parent / "models" / filename]
    root = Path(__file__).resolve().parents[2]      # desktop/
    candidates += [root.parent / "assets" / "models" / filename,
                   root / "assets" / "models" / filename]
    for p in candidates:
        if p.is_file():
            return p
    return None


class HandwritingSegmenter:
    """IS-Net 4 类试卷手写分割（背景/印刷/手写/重叠），Apache-2.0 开源模型。

    模型：guoguo27/handwriting-segmenter (finetuned_e.onnx)
    输入：RGB float32 [1,3,H,W]，pixel/255 - 0.5，长边 1536
    输出：4 类 logits；以高置信手写概率并结合「印刷体类」保护，避免误删印刷题干。
    """
    _instance: "HandwritingSegmenter | None" = None

    def __init__(self):
        self.session = None
        self.model_path = _find_model_path()
        if self.model_path is None:
            return
        try:
            import onnxruntime as ort
            opts = ort.SessionOptions()
            opts.intra_op_num_threads = max(1, min(4, __import__("os").cpu_count() or 2))
            self.session = ort.InferenceSession(str(self.model_path),
                                                providers=["CPUExecutionProvider"],
                                                sess_options=opts)
        except Exception as e:
            print("手写分割模型加载失败，回退规则算法:", e)
            self.session = None

    @classmethod
    def instance(cls) -> "HandwritingSegmenter":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @property
    def available(self) -> bool:
        return self.session is not None

    def predict_probs(self, img: np.ndarray, long_edge: int = 1536,
                      return_resized: bool = True) -> tuple[np.ndarray, tuple[int, int]] | None:
        """返回 4 类概率 [4,h,w]（0 背景 / 1 印刷 / 2 手写 / 3 叠压）。"""
        if not self.available or img is None or img.size == 0:
            return None
        h, w = img.shape[:2]
        scale = long_edge / max(h, w)
        sw, sh = max(32, round(w * scale)), max(32, round(h * scale))
        small = cv2.resize(img, (sw, sh), interpolation=cv2.INTER_AREA)
        rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0 - 0.5
        x = np.transpose(rgb, (2, 0, 1))[None, ...]
        try:
            logits = self.session.run(None, {"input": x})[0][0]
        except Exception as e:
            print("手写分割推理失败:", e)
            return None
        e = np.exp(logits - logits.max(axis=0, keepdims=True))
        p = (e / e.sum(axis=0, keepdims=True)).astype(np.float32)
        return (p, (h, w)) if return_resized else (p, (sh, sw))

    def predict_mask(self, img: np.ndarray, strength: int = 0) -> np.ndarray | None:
        """返回与原图等尺寸的手写掩码（0/255）；模型不可用时返回 None。"""
        if not self.available or img is None or img.size == 0:
            return None
        h, w = img.shape[:2]
        res = self.predict_probs(img)
        if res is None:
            return None
        p, _ = res
        p1, p2, p3 = p[1], p[2], p[3]
        # strength 0=智能(优先保印刷体), 1=标准, 2=加强
        if strength <= 0:
            hw = (p2 + p3 > 0.80) & (p1 < 0.15)
        elif strength == 1:
            hw = (p2 + p3 > 0.65) & (p1 < 0.25)
        else:
            hw = (p2 + p3 > 0.55) & (p1 < 0.35)
        m = hw.astype(np.uint8) * 255
        # 去掉孤立噪点，保留细手写笔画
        num, labels, stats, _ = cv2.connectedComponentsWithStats(m, 8)
        clean = np.zeros_like(m)
        for i in range(1, num):
            if stats[i, cv2.CC_STAT_AREA] >= 3:
                clean[labels == i] = 255
        clean = cv2.dilate(clean, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)), iterations=1)
        if (clean.shape[1], clean.shape[0]) != (w, h):
            clean = cv2.resize(clean, (w, h), interpolation=cv2.INTER_NEAREST)
        return clean


class BinaryHandwritingSegmenter:
    """Inoob/DIS-Handwriting-Remover：中文试卷黑白+彩色手写分割（Apache-2.0）。

    原始权重 isnet.pth（IS-Net 二分类，中文试卷标注数据训练），由
    Illvuu/handwriting-segmenter 的 export_pretrained_onnx.py 导出为 4 类契约 ONNX：
      输入  input  float32 [1,3,H,W]，**BGR**，pixel/255 - 0.5（与原 DIS 推理一致）
      输出  logits [1,4,H,W]，概率 sigmoid(logits[2]) 即手写概率。
    对黑色水笔/铅笔手写（<手写叠压印刷体>）召回明显优于只做 4 类细分的模型；
    对印刷的几何/路线线条有一定误检，因此融合时用 4 类模型的「印刷类」概率保护。
    """

    _instance: "BinaryHandwritingSegmenter | None" = None
    MODEL_FILE = "inoob_dis_handwriting.onnx"

    def __init__(self):
        self.session = None
        self.model_path = _find_model_path(self.MODEL_FILE)
        if self.model_path is None:
            return
        try:
            import onnxruntime as ort
            opts = ort.SessionOptions()
            opts.intra_op_num_threads = max(1, min(4, __import__("os").cpu_count() or 2))
            self.session = ort.InferenceSession(str(self.model_path),
                                                providers=["CPUExecutionProvider"],
                                                sess_options=opts)
        except Exception as e:
            print("黑白手写检测模型加载失败:", e)
            self.session = None

    @classmethod
    def instance(cls) -> "BinaryHandwritingSegmenter":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @property
    def available(self) -> bool:
        return self.session is not None

    def predict_prob(self, img: np.ndarray, long_edge: int = 1536) -> np.ndarray | None:
        """返回低分辨率手写概率图 [sh,sw]（0..1），失败返回 None。"""
        if not self.available or img is None or img.size == 0:
            return None
        h, w = img.shape[:2]
        scale = long_edge / max(h, w)
        sw, sh = max(32, round(w * scale)), max(32, round(h * scale))
        small = cv2.resize(img, (sw, sh), interpolation=cv2.INTER_AREA)
        # 注意：此模型按 cv2 BGR 顺序训练，不能转 RGB
        x = (small.astype(np.float32) / 255.0 - 0.5).transpose(2, 0, 1)[None, ...]
        try:
            logits = self.session.run(None, {"input": x})[0][0]
            d = logits[2].astype(np.float32)
            return 1.0 / (1.0 + np.exp(-np.clip(d, -40, 40)))
        except Exception as e:
            print("黑白手写检测推理失败:", e)
            return None


def normalize_background(gray: np.ndarray) -> np.ndarray:
    """大尺度背景光照归一化：消除阴影、发黄、亮度不均，让纸面趋于纯白。"""
    h, w = gray.shape
    scale = 1000.0 / max(h, w)
    small = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA) if scale < 1.0 else gray
    k = 13
    bg = cv2.morphologyEx(small, cv2.MORPH_CLOSE,
                          cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    bg = cv2.GaussianBlur(bg, (0, 0), 8.0)
    bg = cv2.resize(bg, (w, h), interpolation=cv2.INTER_LINEAR).astype(np.float32)
    norm = gray.astype(np.float32) * (245.0 / np.maximum(bg, 60.0))
    return np.clip(norm, 0, 255).astype(np.uint8)


def apply_protect_mask(original: np.ndarray, processed: np.ndarray,
                       protect_rects: list[tuple[int, int, int, int]] | None) -> np.ndarray:
    """把保护区域（原图坐标矩形）从处理结果中还原为原图像素，不参与漂白 / 去手写。"""
    if not protect_rects:
        return processed
    out = processed.copy()
    h, w = out.shape[:2]
    orig = np.asarray(original)
    if orig.shape[:2] != (h, w):
        return out
    if orig.ndim == 2 and out.ndim == 3:
        orig = cv2.cvtColor(orig, cv2.COLOR_GRAY2BGR)
    elif orig.ndim == 3 and out.ndim == 2:
        orig = cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY)
    for rect in protect_rects:
        try:
            x1, y1, x2, y2 = [int(v) for v in rect]
        except Exception:
            continue
        x1, x2 = max(0, min(w, min(x1, x2))), max(0, min(w, max(x1, x2)))
        y1, y2 = max(0, min(h, min(y1, y2))), max(0, min(h, max(y1, y2)))
        if x2 > x1 and y2 > y1:
            out[y1:y2, x1:x2] = orig[y1:y2, x1:x2]
    return out


def bleach_page(img: np.ndarray, lo: float = 135.0, hi: float = 185.0,
                protect_rects: list[tuple[int, int, int, int]] | None = None) -> np.ndarray:
    """扫描全能王式页面漂白：背景纯白、墨迹黑亮、去除背面透字与浅污渍。

    protect_rects：保护区域（原图坐标矩形列表），区域内像素保持原样、不参与漂白。
    """
    gray = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    g = normalize_background(gray).astype(np.float32)
    t = np.clip((g - lo) / (hi - lo), 0.0, 1.0)
    t = t * t * (3.0 - 2.0 * t)   # smoothstep 保留笔画边缘抗锯齿
    out = np.clip(255.0 * t, 0, 255).astype(np.uint8)
    out = cv2.cvtColor(out, cv2.COLOR_GRAY2BGR)
    return apply_protect_mask(img, out, protect_rects)


def _color_pen_mask(img: np.ndarray) -> np.ndarray:
    """检测彩色笔迹（红/蓝/绿）。

    两套判据取并集：
    1) 相对局部背景的 Lab/饱和度差（适合浅色笔迹、彩色荧光笔）；
    2) 相对大尺度纸色背景的通道比（适合深红/欠曝照片里的大块粗笔画：笔画内部不会被自身颜色
       污染背景，暖色阴影/泛黄纸张按比例一起变暗也不会误判）。
    """
    if img.ndim == 2:
        return np.zeros(img.shape, np.uint8)
    h, w = img.shape[:2]
    scale = min(1.0, 1536.0 / max(h, w))
    s = cv2.resize(img, (round(w * scale), round(h * scale)), interpolation=cv2.INTER_AREA)
    sf = s.astype(np.float32)
    B, G, R = cv2.split(sf)
    gray = cv2.cvtColor(s, cv2.COLOR_BGR2GRAY).astype(np.float32)
    hsv = cv2.cvtColor(s, cv2.COLOR_BGR2HSV)
    hh, ss, vv = cv2.split(hsv)
    ss = ss.astype(np.float32)
    vv = vv.astype(np.float32)
    lab = cv2.cvtColor(s, cv2.COLOR_BGR2LAB).astype(np.float32)
    _, a, b = cv2.split(lab)
    bg_a = cv2.GaussianBlur(a, (0, 0), 25)
    bg_b = cv2.GaussianBlur(b, (0, 0), 25)
    bg_s = cv2.GaussianBlur(ss, (0, 0), 25)
    da = a - bg_a
    dab = (a - b) - (bg_a - bg_b)
    ds = ss - bg_s
    red = (da > 9) & (dab > 9) & (ds > 16)
    blue = (hh >= 90) & (hh <= 145) & (ds > 20)
    green = (hh >= 35) & (hh < 85) & (ds > 20)
    # 大尺度“纸色”估计（形态学闭运算抹掉笔画），再按通道比判断彩墨
    ksize = max(15, int(0.027 * max(s.shape[:2])) | 1)
    kbg = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ksize, ksize))
    bg_b_ch = cv2.morphologyEx(B, cv2.MORPH_CLOSE, kbg) + 1.0
    bg_g_ch = cv2.morphologyEx(G, cv2.MORPH_CLOSE, kbg) + 1.0
    bg_r_ch = cv2.morphologyEx(R, cv2.MORPH_CLOSE, kbg) + 1.0
    rR, rG, rB = R / bg_r_ch, G / bg_g_ch, B / bg_b_ch
    margin = 0.045
    red_r = (rR - np.maximum(rG, rB) > margin) & (rR < 0.985)
    blue_r = (rB - np.maximum(rR, rG) > margin + 0.005) & (rB < 0.985)
    green_r = (rG - np.maximum(rR, rB) > margin) & (rG < 0.985)
    m = (red | blue | green | red_r | blue_r | green_r).astype(np.uint8) * 255
    ink = ((gray < cv2.GaussianBlur(gray, (0, 0), 15) - 12) | (gray < 150)).astype(np.uint8) * 255
    m = cv2.bitwise_and(m, ink)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k)
    num, labels, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    clean = np.zeros_like(m)
    for i in range(1, num):
        if stats[i, cv2.CC_STAT_AREA] >= 3:
            clean[labels == i] = 255
    clean = cv2.dilate(clean, k, iterations=2)
    if (s.shape[1], s.shape[0]) != (w, h):
        clean = cv2.resize(clean, (w, h), interpolation=cv2.INTER_NEAREST)
    return clean


def _black_handwriting_mask(gray: np.ndarray, strength: int = 1) -> np.ndarray:
    """无 AI 模型时的兜底规则：只标记明显超长笔画与超大涂鸦。"""
    inv = 255 - gray
    _, bw = cv2.threshold(inv, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    num, labels, stats, _ = cv2.connectedComponentsWithStats(bw, 8)
    heights, comps = [], []
    for i in range(1, num):
        x, y, w, h, area = stats[i]
        if area < 8 or area > 0.03 * gray.size or w > gray.shape[1] * 0.8:
            continue
        if 6 <= h <= 120:
            heights.append(h)
        comps.append((x, y, w, h, area))
    if len(heights) < 20:
        return np.zeros(gray.shape, np.uint8)
    base_h = float(np.percentile(heights, 70))
    h_thresh = 2.35 if strength <= 1 else 1.95
    mask = np.zeros(gray.shape, np.uint8)
    for x, y, w, h, area in comps:
        density = area / max(1, w * h)
        long_stroke = (w > base_h * 4.2 and (w / max(1, h)) > 3.5 and density < 0.45)
        big_scribble = (h > base_h * h_thresh and w > base_h * 0.9 and density < 0.24)
        if long_stroke or big_scribble:
            cv2.rectangle(mask, (x, y), (x + w, y + h), 255, -1)
    return mask


def _fuse_lowres_mask(p4: np.ndarray, pb: np.ndarray, strength: int = 0) -> np.ndarray:
    """双模型融合：DIS 二分类抓黑色手写，4 类模型保护印刷体。

    p4: [4,h,w] 4 类概率（0 背景 / 1 印刷 / 2 手写 / 3 手写叠压）
    pb: [h,w] DIS 二分类手写概率（黑色+彩色手写召回高，但可能误伤几何线条）
    返回低分辨率 uint8 掩码（0/255），已做小连通域过滤和 2px 膨胀。
    """
    p1 = p4[1]
    ph = p4[2] + p4[3]
    if strength <= 0:       # 智能：高置信黑手写 + 4 类保护
        ai4 = (ph > 0.80) & (p1 < 0.15)
        bin_hi = (pb > 0.80) & ~((p1 > 0.86) & (ph < 0.10))
        bin_mid = (pb > 0.65) & ((p1 < 0.45) | (ph > 0.20))
    elif strength == 1:     # 标准
        ai4 = (ph > 0.75) & (p1 < 0.20)
        bin_hi = (pb > 0.74) & ~((p1 > 0.84) & (ph < 0.10))
        bin_mid = (pb > 0.58) & ((p1 < 0.56) | (ph > 0.18))
    else:                   # 加强：更积极去黑手写（可能误伤部分印刷细线）
        ai4 = (ph > 0.65) & (p1 < 0.30)
        bin_hi = (pb > 0.66) & ~((p1 > 0.90) & (ph < 0.08))
        bin_mid = (pb > 0.46) & ((p1 < 0.74) | (ph > 0.16))
    m = (ai4 | bin_hi | bin_mid).astype(np.uint8) * 255
    num, labels, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    clean = np.zeros_like(m)
    for i in range(1, num):
        if stats[i, cv2.CC_STAT_AREA] >= 4:
            clean[labels == i] = 255
    return cv2.dilate(clean, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), iterations=1)


def figure_protect_mask(img: np.ndarray) -> np.ndarray:
    """印刷图形保护掩码（255=保护）：识别路线图/几何图/表格等“细长稀疏的印刷墨迹连通域”，
    防止去手写模型把示意图的路线、箭头、边框、图形标签误当手写擦掉。

    只保护黑色印刷线条；与红/蓝彩笔粘连或被彩笔覆盖的连通域不保护（让彩笔照常去除）。
    返回与原图等尺寸的 uint8 掩码，直接对 AI 黑手写掩码做减法。
    """
    if img is None:
        return np.zeros((0, 0), np.uint8)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    h, w = gray.shape
    protect = np.zeros((h, w), np.uint8)
    if w < 480 or h < 480:
        return protect
    scale = min(1.0, 1600.0 / max(h, w))
    sw, sh = (round(w * scale), round(h * scale)) if scale < 1.0 else (w, h)
    if scale < 1.0:
        small_bgr = (cv2.resize(img, (sw, sh), interpolation=cv2.INTER_AREA)
                     if img.ndim == 3 else cv2.resize(gray, (sw, sh), interpolation=cv2.INTER_AREA))
    else:
        small_bgr = img
    small = cv2.cvtColor(small_bgr, cv2.COLOR_BGR2GRAY) if small_bgr.ndim == 3 else small_bgr
    norm = normalize_background(small)
    ink = (norm < 160).astype(np.uint8) * 255
    ink = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    num, labels, stats, _ = cv2.connectedComponentsWithStats(ink, 8)
    if num <= 1:
        return protect
    dt = cv2.distanceTransform(ink, cv2.DIST_L2, 3)
    if small_bgr.ndim == 3:
        hsv = cv2.cvtColor(small_bgr, cv2.COLOR_BGR2HSV)
        sat = hsv[:, :, 1].astype(np.float32)
        val = hsv[:, :, 2].astype(np.float32)
        colored = ((sat > 60) & (val > 70)).astype(np.uint8)
    else:
        colored = np.zeros((sh, sw), np.uint8)
    min_diag = 0.085 * sw
    mx, my = int(0.060 * sw), int(0.030 * sh)
    prot_small = np.zeros((sh, sw), np.uint8)
    for i in range(1, num):
        x, y, bw, bh, area = stats[i]
        if np.hypot(bw, bh) < min_diag or area < 1.5 * sw:
            continue
        if area / float(max(1, bw * bh)) > 0.35:      # 实心块/浓墨团不是线条图形
            continue
        ys, xs = np.where(labels[y:y + bh, x:x + bw] == i)
        if len(xs) == 0:
            continue
        thick = float(np.median(dt[ys + y, xs + x])) * 2.0
        if thick > 0.016 * sw:                        # 笔画过粗：可能是涂改/大字手写
            continue
        if float(colored[ys + y, xs + x].mean()) > 0.10:   # 彩笔覆盖/粘连，不保护
            continue
        x0, y0 = max(0, x - mx), max(0, y - my)
        x1, y1 = min(sw, x + bw + mx), min(sh, y + bh + my)
        prot_small[y0:y1, x0:x1] = 255
    if not np.any(prot_small):
        return protect
    if scale < 1.0:
        protect = cv2.resize(prot_small, (w, h), interpolation=cv2.INTER_NEAREST)
    else:
        protect = prot_small
    return protect


def ai_handwriting_mask(img: np.ndarray, strength: int = 0,
                        protect_drawings: bool = True,
                        return_printed: bool = False):
    """返回与原图等尺寸的 AI 手写掩码（黑+彩）；仅彩色模式或无模型时返回 None。

    protect_drawings=True 时用 figure_protect_mask 扣除印刷图形（路线图/表格/几何图）区域，
    避免示意图线条与标签被误当黑色手写擦除（彩色笔迹由 _color_pen_mask 单独处理，不受影响）。
    return_printed=True 时返回 (mask, printed)：printed 为低分辨率的“印刷可能性”图
    (p1+p3)/(p1+p2+p3)（0=手写，1=印刷/叠压），供 OCR 字符保护判断该字符到底是印刷体还是手写。
    """
    if strength not in (0, 1, 2):
        return (None, None) if return_printed else None
    seg4 = HandwritingSegmenter.instance()
    dis = BinaryHandwritingSegmenter.instance()
    if not seg4.available and not dis.available:
        return (None, None) if return_printed else None
    h, w = img.shape[:2]
    p4 = None
    if seg4.available:
        res = seg4.predict_probs(img)
        if res is not None:
            p4 = res[0]
    pb = dis.predict_prob(img) if dis.available else None
    printed = None
    if p4 is not None:
        # 印刷/叠压概率占（印刷+手写）的比例：印刷体接近 1，手写体接近 0
        printed = ((p4[1] + p4[3]) / np.maximum(p4[1] + p4[2] + p4[3], 1e-6)).astype(np.float32)
    mask = None
    if p4 is not None and pb is not None:
        if pb.shape != p4.shape[1:]:
            pb = cv2.resize(pb, (p4.shape[2], p4.shape[1]), interpolation=cv2.INTER_LINEAR)
        low = _fuse_lowres_mask(p4, pb, strength)
        full = cv2.resize(low, (w, h), interpolation=cv2.INTER_LINEAR)
        mask = ((full > 36).astype(np.uint8)) * 255
    elif p4 is not None:
        mask = seg4.predict_mask(img, strength)
    elif pb is not None:
        # 只有 DIS 二分类模型
        th = (0.66, 0.56, 0.44)[min(2, max(0, strength))]
        m = (pb > th).astype(np.uint8) * 255
        num, labels, stats, _ = cv2.connectedComponentsWithStats(m, 8)
        clean = np.zeros_like(m)
        for i in range(1, num):
            if stats[i, cv2.CC_STAT_AREA] >= 4:
                clean[labels == i] = 255
        clean = cv2.dilate(clean, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), iterations=1)
        full = cv2.resize(clean, (w, h), interpolation=cv2.INTER_LINEAR)
        mask = ((full > 36).astype(np.uint8)) * 255
    if mask is not None and protect_drawings:
        protect = figure_protect_mask(img)
        if np.any(protect):
            mask = mask.copy()
            mask[protect > 0] = 0
    if return_printed:
        return mask, printed
    return mask


def remove_handwriting(img: np.ndarray, strength: int = 0,
                       extra_mask: np.ndarray | None = None,
                       bleach: bool = True,
                       ocr_lines=None,
                       protect_rects: list[tuple[int, int, int, int]] | None = None):
    """去除手写内容。返回 (清理后图像, 手写掩码)。

    strength:
      0=智能（双模型：黑色+彩色手写，4 类印刷保护，推荐）
      1=标准（更积极）
      2=加强（黑手写更彻底，可能误伤部分几何线条/公式笔画）
      3=仅彩色笔迹（最保守，完全保留黑色印刷与黑手写）
    bleach=True 时输出扫描漂白灰度扫描件；False 时保留彩色并用 inpaint 修复。
    extra_mask: 用户手工涂抹的额外区域（单通道 255 表示要擦除）
    ocr_lines: 可选的原图 OCR 结果；传入后对最终合并掩码再做“印刷字/括号保护”，
      避免 AI/彩笔掩码把紧邻手写答案的印刷括号、相邻印刷字一起擦掉。
    """
    color_mask = _color_pen_mask(img)
    mask = color_mask.copy()
    printed_prob = None
    if strength in (0, 1, 2):
        ai, printed_prob = ai_handwriting_mask(img, strength, return_printed=True)
        if ai is not None:
            mask = cv2.bitwise_or(mask, ai)
        elif strength in (1, 2):
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
            fallback = _black_handwriting_mask(gray, strength)
            protect = figure_protect_mask(img)
            if np.any(protect):
                fallback = fallback.copy()
                fallback[protect > 0] = 0
            mask = cv2.bitwise_or(mask, fallback)
    if extra_mask is not None:
        if extra_mask.shape != mask.shape:
            extra_mask = cv2.resize(extra_mask, (mask.shape[1], mask.shape[0]),
                                    interpolation=cv2.INTER_NEAREST)
        mask = cv2.bitwise_or(mask, (extra_mask > 0).astype(np.uint8) * 255)
    if ocr_lines:
        try:
            from .ocr_engine import _protect_unmarked_chars, find_fillblank_answer_chars
            marks = {(li, ci) for li, ci, _r in find_fillblank_answer_chars(ocr_lines)}
            _protect_unmarked_chars(mask, ocr_lines, marks, img=img,
                                    printed_prob=printed_prob, strength=strength)
        except Exception:
            pass
    if bleach:
        out = bleach_page(img)
        if np.any(mask):
            out[mask > 0] = (255, 255, 255)
        out = apply_protect_mask(img, out, protect_rects)
        return out, mask
    if not np.any(mask):
        return img.copy(), mask
    method = cv2.INPAINT_NS if strength >= 2 else cv2.INPAINT_TELEA
    out = cv2.inpaint(img, mask, 4 if strength >= 2 else 3, method)
    return out, mask


def enhance_document(img: np.ndarray, denoise: bool = True, sharpen: bool = True) -> np.ndarray:
    """清晰化：若已漂白则轻度锐化增黑；否则 CLAHE + 双边 + USM。"""
    gray = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    # 漂白扫描件：几乎纯白背景 + 纯黑字，做极轻锐化即可，避免引入灰边
    if float(gray.mean()) > 225 and float(np.percentile(gray, 5)) < 100:
        blur = cv2.GaussianBlur(img, (0, 0), 0.6)
        return cv2.addWeighted(img, 1.15, blur, -0.15, 0)
    out = img.copy()
    if denoise:
        out = cv2.bilateralFilter(out, 5, 35, 35)
    lab = cv2.cvtColor(out, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    l = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8)).apply(l)
    out = cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)
    if sharpen:
        blur = cv2.GaussianBlur(out, (0, 0), 1.0)
        out = cv2.addWeighted(out, 1.35, blur, -0.35, 0)
    return out


def trim_whitespace(img: np.ndarray, threshold: int = 235, pad: int = 8) -> np.ndarray:
    """去除图片四周白边。"""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    mask = (gray < threshold).astype(np.uint8)
    ys, xs = np.where(mask > 0)
    if len(xs) == 0:
        return img
    x1, x2 = max(0, int(xs.min()) - pad), min(img.shape[1], int(xs.max()) + pad + 1)
    y1, y2 = max(0, int(ys.min()) - pad), min(img.shape[0], int(ys.max()) + pad + 1)
    return img[y1:y2, x1:x2]


def stitch_images(images: list[np.ndarray], gap: int = 18) -> np.ndarray:
    """跨列 / 跨页题目拼合：统一宽度后自上而下拼接，保留段落间距。"""
    if not images:
        raise ValueError("没有可拼合的图片")
    crops = [trim_whitespace(im) for im in images]
    target_w = max(im.shape[1] for im in crops)
    resized = []
    for im in crops:
        if im.shape[1] != target_w:
            scale = target_w / im.shape[1]
            im = cv2.resize(im, (target_w, int(im.shape[0] * scale)), interpolation=cv2.INTER_CUBIC)
        resized.append(im)
    total_h = sum(im.shape[0] for im in resized) + gap * (len(resized) - 1)
    canvas = np.full((total_h, target_w, 3), 255, np.uint8)
    y = 0
    for idx, im in enumerate(resized):
        canvas[y:y + im.shape[0], :] = im
        y += im.shape[0] + gap
    return canvas


def crop_rect(img: np.ndarray, rect: tuple[int, int, int, int]) -> np.ndarray:
    x1, y1, x2, y2 = rect
    h, w = img.shape[:2]
    x1, x2 = max(0, min(w, int(x1))), max(0, min(w, int(x2)))
    y1, y2 = max(0, min(h, int(y1))), max(0, min(h, int(y2)))
    if x2 <= x1 or y2 <= y1:
        raise ValueError("无效的框选区域")
    return img[y1:y2, x1:x2].copy()


def clean_scan_artifacts(img: np.ndarray, protect: np.ndarray | None = None) -> np.ndarray:
    """清理漂白扫描件的“非纸面伪影”与孤立噪点，贴近扫描全能王的干净白底效果。

    做三件事（只针对已漂白的白底扫描件，原图像素为白底+深色墨迹）：
    1. 顶/底整条边缘带：拍照时带入的桌面暗带或纸边浅灰阴影，漂白后会变成横贯页面的黑带；
       在页面最外侧 9% 区域找连续高墨迹行段，与最外侧相连的整段擦白（浅灰阴影带要求带内
       没有真正的深色正文行，避免误擦贴边文字）。
    2. 左右贴边细长阴影条：纸张翘边/装订阴影形成的贴边竖条（高 > 6% 页高、宽 < 3% 页宽）→ 擦白。
    3. 孤立小噪点：面积小且远离所有大墨迹连通域（字/图形）的小墨点 → 擦白；
       靠近文字的标点（句号、逗号）与图形区域内的细小标注不受影响。
    protect：印刷图形保护掩码（figure_protect_mask），其覆盖范围内的小噪点不清理。
    """
    if img is None or img.size == 0:
        return img
    h, w = img.shape[:2]
    if w < 480 or h < 480:
        return img
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    out = img.copy()
    white = 255 if out.ndim == 2 else (255, 255, 255)
    ink = (gray < 160).astype(np.uint8)

    # 1) 顶/底整条边缘带（与页面最外侧相连的连续高墨迹行：桌面暗带，或纸边浅灰阴影带）
    edge_zone = max(3, int(0.09 * h))
    row_dark = (gray < 160).mean(axis=1)
    row_light = (gray < 235).mean(axis=1)
    pad = max(3, int(0.002 * h))
    mid_gray = gray[:, int(0.05 * w):int(0.95 * w)]

    def _row_segments(prof, thr, lo, hi):
        hot = np.where(prof[lo:hi] > thr)[0] + lo
        segs = []
        if hot.size == 0:
            return segs
        start = prev = int(hot[0])
        for y in hot[1:]:
            if y - prev <= 2:
                prev = int(y)
            else:
                segs.append((start, prev))
                start = prev = int(y)
        segs.append((start, prev))
        return segs

    for side in ("bottom", "top"):
        lo, hi = (h - edge_zone, h) if side == "bottom" else (0, edge_zone)
        cut = None
        # 规则 A：深色暗带（墨迹行占比 > 5%，且连到最外侧 1.2% 边带）
        for y0, y1 in _row_segments(row_dark, 0.05, lo, hi):
            if side == "bottom" and y1 >= h - 1 - 0.012 * h:
                cut = y0 if cut is None else min(cut, y0)
            elif side == "top" and y0 <= 0.012 * h:
                cut = y1 if cut is None else max(cut, y1)
        # 规则 B：浅灰纸边阴影带（更宽松阈值，但要求带内中部没有真正的深色正文、
        # 位于页面最外侧 3% 区域且带宽足够，避免误擦贴边文字行）
        for y0, y1 in _row_segments(row_light, 0.02, lo, hi):
            ok_touch = (side == "bottom" and y1 >= h - 1 - 0.045 * h) or \
                       (side == "top" and y0 <= 0.045 * h)
            if not ok_touch or y1 - y0 < 8:
                continue
            if float(row_light[y0:y1 + 1].max()) < 0.03:
                continue
            # 正文行任意一行的深色占比都会明显高于此（实测短行 > 6%），纸边阴影带只有零星碎点（< 3%）
            if float((mid_gray[y0:y1 + 1] < 120).mean(axis=1).max()) > 0.035:
                continue
            if side == "bottom":
                cut = y0 if cut is None else min(cut, y0)
            else:
                cut = y1 if cut is None else max(cut, y1)
        if cut is not None:
            if side == "bottom":
                out[max(0, cut - pad):, :] = white
            else:
                out[:min(h, cut + pad + 1), :] = white

    # 重新计算墨迹（边缘带擦白后），再做 2) 侧边阴影细条 与 3) 孤立噪点
    gray = cv2.cvtColor(out, cv2.COLOR_BGR2GRAY) if out.ndim == 3 else out
    ink = (gray < 160).astype(np.uint8)
    num, labels, stats, _ = cv2.connectedComponentsWithStats(ink, 8)
    if num <= 1:
        return out
    rects = []
    for i in range(1, num):
        x, y, bw, bh, area = stats[i]
        if bh < 0.06 * h or bw > 0.03 * w or bh < bw * 4:
            continue
        if area < 0.30 * bw * bh:
            continue
        left_edge = x + bw <= 0.045 * w
        right_edge = x >= 0.955 * w
        if left_edge or right_edge:
            # 连同阴影条旁边的浅灰毛边一起擦掉
            rx0 = max(0, x - int(0.004 * w))
            rx1 = min(w, x + bw + int(0.006 * w))
            ry0 = max(0, y - int(0.02 * h))
            ry1 = min(h, y + bh + int(0.02 * h))
            rects.append((rx0, ry0, rx1, ry1))
    if rects:
        for rx0, ry0, rx1, ry1 in rects:
            out[ry0:ry1, rx0:rx1] = white
        gray = cv2.cvtColor(out, cv2.COLOR_BGR2GRAY) if out.ndim == 3 else out
        ink = (gray < 160).astype(np.uint8)
        num, labels, stats, _ = cv2.connectedComponentsWithStats(ink, 8)
        if num <= 1:
            return out

    # 3) 孤立小噪点：小连通域 + 到最近大墨迹(字/线条)距离足够远
    k = w / 3100.0
    small_area = 85.0 * k * k
    big_area = 120.0 * k * k
    min_dist = 28.0 * k
    areas = stats[1:, cv2.CC_STAT_AREA]
    small_idx = np.where(areas <= small_area)[0] + 1
    if small_idx.size == 0:
        return out
    big_idx = np.where(areas >= big_area)[0] + 1
    bigmask = np.zeros((h, w), np.uint8)
    if big_idx.size:
        bigmask[np.isin(labels, big_idx)] = 1
    dist = cv2.distanceTransform(1 - bigmask, cv2.DIST_L2, 3)
    for i in small_idx:
        x, y, bw, bh, _a = stats[i]
        sub = labels[y:y + bh, x:x + bw] == i
        if protect is not None and protect.shape[:2] == (h, w):
            if np.any(protect[y:y + bh, x:x + bw][sub] > 0):
                continue
        if float(dist[y:y + bh, x:x + bw][sub].min()) > min_dist:
            out[y:y + bh, x:x + bw][sub] = white
    return out


def cleanup_residue(img: np.ndarray, ocr_engine, max_rounds: int = 2) -> tuple[np.ndarray, int]:
    """去手写后的残留清理：OCR 仍识别出的“悬浮手写片段”（如圆珠笔补写的修正标注、括号内 ×√）
    直接擦白；返回 (清理后的图像, 本轮擦掉的字符数)。没有 OCR 引擎或未命中时原样返回。"""
    if ocr_engine is None:
        return img, 0
    from .ocr_engine import residue_handwriting_mask
    out = img
    removed = 0
    for _ in range(max_rounds):
        try:
            lines = ocr_engine.recognize(out)
        except Exception:
            break
        if not lines:
            break
        rmask, cnt = residue_handwriting_mask(out.shape, lines, img=out)
        if not cnt or not np.any(rmask):
            break
        out = out.copy()
        out[rmask > 0] = 255 if out.ndim == 2 else (255, 255, 255)
        removed += cnt
    return out, removed


def preprocess_page(img: np.ndarray, *, perspective: bool = True, deskew: bool = True,
                    remove_hand: bool = True, enhance: bool = True, bleach: bool = True,
                    handwriting_strength: int = 0,
                    ocr_lines: list[str] | None = None,
                    ocr_engine=None,
                    semantic_fillblank: bool = True,
                    residue_cleanup: bool = True) -> PreprocessResult:
    """整页一键预处理：透视 → 正立 → 纠偏 → AI 去手写(双模型+填空语义+图形保护) → 页面漂白 → 清晰化 → 残留清理。"""
    out = img.copy()
    pers_ok = False
    if perspective:
        out, pers_ok = rectify_perspective(out)
    rot = detect_orientation(out, ocr_lines, ocr_engine=ocr_engine)
    if rot:
        out = np.rot90(out, rot).copy()
    angle = 0.0
    if deskew:
        angle = estimate_skew_angle(cv2.cvtColor(out, cv2.COLOR_BGR2GRAY))
        out = rotate_image(out, angle)
    hw_mask = None
    do_bleach = bleach and enhance
    if remove_hand:
        semantic_mask = None
        pre_lines = None
        if semantic_fillblank and ocr_engine is not None and handwriting_strength in (0, 1, 2):
            try:
                pre_lines = ocr_engine.recognize(out)
                if pre_lines:
                    from .ocr_engine import fillblank_handwriting_mask
                    semantic_mask = fillblank_handwriting_mask(out.shape, pre_lines, img=out)
            except Exception:
                semantic_mask = None
                pre_lines = None
        out, hw_mask = remove_handwriting(out, handwriting_strength, extra_mask=semantic_mask,
                                          bleach=do_bleach, ocr_lines=pre_lines)
    elif do_bleach:
        out = bleach_page(out)
    if enhance:
        out = enhance_document(out)
    if remove_hand and do_bleach:
        out = clean_scan_artifacts(out)
    residue_removed = 0
    if remove_hand and residue_cleanup and ocr_engine is not None:
        out, residue_removed = cleanup_residue(out, ocr_engine)
    return PreprocessResult(image=out, handwriting_mask=hw_mask,
                            angle=angle, rotation=rot, perspective_ok=pers_ok,
                            residue_removed=residue_removed)
