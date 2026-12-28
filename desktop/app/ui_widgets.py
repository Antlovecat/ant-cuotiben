"""v4 桌面界面通用控件：图像画布（拖拽导入 / 题框 / 裁剪 / 涂抹擦除）与摄像头拍照。

界面为 PySide6 原生 Qt Widgets，不使用网页套壳。
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QLabel, QMessageBox, QPushButton,
                               QVBoxLayout, QWidget)

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def qpixmap(img: np.ndarray | None) -> QPixmap:
    """numpy BGR / 灰度图 → QPixmap。"""
    if img is None or img.size == 0:
        return QPixmap()
    if img.ndim == 2:
        rgb = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
    else:
        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    h, w, ch = rgb.shape
    qimg = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)
    return QPixmap.fromImage(qimg.copy())


class PhotoCanvas(QWidget):
    """交互式画布：

    - 拖拽图片/文件夹进窗口导入（支持多张队列）；
    - 第 1 步：crop_mode 下拖拽框选即裁剪/截图；
    - 第 2 步：显示智能分题框（蓝框题号角标 / 橙框配图），点选、删除、＋菜单、手动框选、涂抹擦除。
    """

    box_drawn = Signal(object)          # (x1,y1,x2,y2)
    erase_strokes = Signal(list)        # [(x,y), ...]
    box_clicked = Signal(int)           # 点击题框索引，-1 表示空白
    box_delete = Signal(int)
    box_plus = Signal(int, object)      # (索引, 全局坐标)
    cancel_mode = Signal()
    file_dropped = Signal(list)
    quad_picked = Signal(list)          # 选点透视：依次点满 4 个角点后发出 [(x,y)×4]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(420, 420)
        self.setAcceptDrops(True)
        self.image: np.ndarray | None = None
        self.boxes: list[dict] = []
        self.manual_mode = False
        self.crop_mode = False
        self.erase_mode = False
        self.erase_brush_px = 14.0        # 涂抹擦除：屏幕上显示的笔迹宽度（像素），实际擦除半径按当前缩放换算
        self.quad_mode = False
        self.quad_points: list[tuple[int, int]] = []
        self.protect_mode = False                # 第 1 步「漂白保护」：框选不漂白区域
        self.protect_rects: list[tuple[int, int, int, int]] = []
        self._drag_start = None
        self._drag_end = None
        self._cur_stroke: list[tuple[int, int]] | None = None
        self._scale = 1.0
        self._offset = (0.0, 0.0)
        self._trash_rects: dict[int, QRectF] = {}
        self._plus_rects: dict[int, QRectF] = {}

    def set_image(self, img: np.ndarray | None):
        self.image = img
        self.boxes = []
        self.quad_points = []
        self.quad_mode = False
        self._trash_rects.clear()
        self._plus_rects.clear()
        self.update()

    def clear_quad(self):
        self.quad_mode = False
        self.quad_points = []
        self.update()

    def set_boxes(self, boxes: list):
        norm = []
        for b in boxes or []:
            if isinstance(b, dict):
                norm.append({"rect": tuple(int(v) for v in b["rect"]),
                             "badge": str(b.get("badge", b.get("label", ""))),
                             "selected": bool(b.get("selected", False)),
                             "kind": b.get("kind", "question")})
            else:
                rect, label, selected = b[:3]
                norm.append({"rect": tuple(int(v) for v in rect), "badge": str(label),
                             "selected": bool(selected), "kind": "question"})
        self.boxes = norm
        self.update()

    # ---------- 拖拽导入 ----------
    def dragEnterEvent(self, e):
        md = e.mimeData()
        if md.hasUrls() and any(Path(u.toLocalFile()).is_dir() or Path(u.toLocalFile()).suffix.lower() in IMAGE_EXTS
                                for u in md.urls() if u.isLocalFile()):
            e.acceptProposedAction()

    def dropEvent(self, e):
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if paths:
            self.file_dropped.emit(paths)
            e.acceptProposedAction()

    # ---------- 坐标映射 ----------
    def _to_widget(self, x: float, y: float) -> tuple[float, float]:
        return x * self._scale + self._offset[0], y * self._scale + self._offset[1]

    def _to_image(self, x: float, y: float) -> tuple[int, int]:
        return int((x - self._offset[0]) / self._scale), int((y - self._offset[1]) / self._scale)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.fillRect(self.rect(), QColor("#f3f4f6"))
        self._trash_rects.clear()
        self._plus_rects.clear()
        if self.image is None:
            p.setPen(QColor("#6b7280"))
            p.setFont(QFont("Microsoft YaHei", 11))
            p.drawText(self.rect().adjusted(30, 30, -30, -30), Qt.AlignCenter,
                       "把试卷照片拖到这里即可导入（支持一次拖入多张 / 文件夹）\n"
                       "也可以点击左上角「导入照片」或「摄像头拍照」\n"
                       "导入后先旋转 / 裁剪 / 漂白 / 角度矫正，完成后进入预处理")
            return
        pm = qpixmap(self.image)
        scale = min((self.width() - 24) / pm.width(), (self.height() - 24) / pm.height())
        self._scale = scale
        ox = (self.width() - pm.width() * scale) / 2
        oy = (self.height() - pm.height() * scale) / 2
        self._offset = (ox, oy)
        p.drawPixmap(int(ox), int(oy), pm.scaled(int(pm.width() * scale), int(pm.height() * scale),
                                                 Qt.KeepAspectRatio, Qt.SmoothTransformation))
        for i, box in enumerate(self.boxes):
            x1, y1, x2, y2 = box["rect"]
            sx1, sy1 = self._to_widget(x1, y1)
            sx2, sy2 = self._to_widget(x2, y2)
            is_fig = box.get("kind") == "figure"
            sel = bool(box.get("selected"))
            if is_fig:
                color = QColor("#ea580c") if sel else QColor("#d97706")
            else:
                color = QColor("#2563eb") if sel else QColor("#64748b")
            pen = QPen(color, 2.6 if sel else 1.6, Qt.DashLine if is_fig else Qt.SolidLine)
            p.setPen(pen)
            fill_alpha = 30 if sel else 12
            p.setBrush(QBrush(QColor(color.red(), color.green(), color.blue(), fill_alpha)))
            p.drawRoundedRect(QRectF(sx1, sy1, sx2 - sx1, sy2 - sy1), 5, 5)
            # 左上角序号角标
            label = box.get("badge") or str(i + 1)
            bw = max(24.0, 12.0 + len(label) * 12.0)
            badge = QRectF(sx1, max(0.0, sy1 - 20), bw, 20)
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(color))
            p.drawRoundedRect(badge, 6, 6)
            p.setPen(QColor("white"))
            p.setFont(QFont("Microsoft YaHei", 8, QFont.Bold))
            p.drawText(badge, Qt.AlignCenter, label)
            if sel:
                # 红色删除按钮
                tr = QRectF(badge.right() + 4, badge.top(), 20, 20)
                self._trash_rects[i] = tr
                p.setPen(Qt.NoPen)
                p.setBrush(QBrush(QColor("#dc2626")))
                p.drawEllipse(tr)
                p.setPen(QPen(QColor("white"), 1.8, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(QPointF(tr.left() + 6, tr.top() + 6), QPointF(tr.right() - 6, tr.bottom() - 6))
                p.drawLine(QPointF(tr.right() - 6, tr.top() + 6), QPointF(tr.left() + 6, tr.bottom() - 6))
                # ＋ 按钮（右上角）
                pr = QRectF(sx2 - 22, max(0.0, sy1 - 20), 22, 22)
                self._plus_rects[i] = pr
                p.setPen(Qt.NoPen)
                p.setBrush(QBrush(QColor("#2563eb")))
                p.drawEllipse(pr)
                p.setPen(QPen(QColor("white"), 2.0, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(QPointF(pr.center().x() - 5.5, pr.center().y()), QPointF(pr.center().x() + 5.5, pr.center().y()))
                p.drawLine(QPointF(pr.center().x(), pr.center().y() - 5.5), QPointF(pr.center().x(), pr.center().y() + 5.5))
        # 漂白保护区域：青色虚线框 + 「漂白保护」标签（区域内部保持原图，不参与漂白）
        for i, pr in enumerate(getattr(self, "protect_rects", []) or []):
            px1, py1, px2, py2 = pr
            psx1, psy1 = self._to_widget(px1, py1)
            psx2, psy2 = self._to_widget(px2, py2)
            p.setPen(QPen(QColor("#0d9488"), 2.4, Qt.DashLine))
            p.setBrush(QBrush(QColor(13, 148, 136, 34)))
            p.drawRoundedRect(QRectF(psx1, psy1, psx2 - psx1, psy2 - psy1), 4, 4)
            tag = f"漂白保护 {i + 1}"
            tw = max(58.0, 14.0 + len(tag) * 11.0)
            tb = QRectF(psx1, max(0.0, psy1 - 18), tw, 18)
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(QColor("#0d9488")))
            p.drawRoundedRect(tb, 4, 4)
            p.setPen(QColor("white"))
            p.setFont(QFont("Microsoft YaHei", 8, QFont.Bold))
            p.drawText(tb, Qt.AlignCenter, tag)
        # 选点透视：已点的四角连接线 / 已点满的四边形 / 角点标注
        if self.quad_points:
            qpts = [self._to_widget(x, y) for x, y in self.quad_points]
            p.setPen(QPen(QColor("#7c3aed"), 2.2, Qt.SolidLine))
            for a, b in zip(qpts, qpts[1:]):
                p.drawLine(QPointF(*a), QPointF(*b))
            if len(qpts) >= 4:
                quad = [QPointF(*q) for q in qpts[:4]]
                p.setPen(QPen(QColor("#7c3aed"), 2.2, Qt.DashLine))
                p.setBrush(QBrush(QColor(124, 58, 237, 26)))
                p.drawPolygon(quad)
            labels = ("左上", "右上", "右下", "左下")
            for k, q in enumerate(qpts[:4]):
                p.setPen(QPen(QColor("white"), 1.6))
                p.setBrush(QBrush(QColor("#7c3aed")))
                p.drawEllipse(QPointF(q[0], q[1]), 6.0, 6.0)
                p.setPen(QColor("#6d28d9"))
                p.setFont(QFont("Microsoft YaHei", 8, QFont.Bold))
                tag = f"{k + 1}·{labels[k]}" if k < len(labels) else str(k + 1)
                p.drawText(QRectF(q[0] + 8, q[1] - 20, 56, 16), Qt.AlignLeft | Qt.AlignVCenter, tag)
        if self._drag_start and self._drag_end and not self.erase_mode:
            sx1, sy1 = self._to_widget(*self._drag_start)
            sx2, sy2 = self._to_widget(*self._drag_end)
            if getattr(self, "protect_mode", False):
                color = QColor("#0d9488")
            else:
                color = QColor("#059669") if self.crop_mode else QColor("#dc2626")
            p.setPen(QPen(color, 2.2, Qt.DashLine))
            p.setBrush(QBrush(QColor(color.red(), color.green(), color.blue(), 34)))
            p.drawRect(QRectF(sx1, sy1, sx2 - sx1, sy2 - sy1))
        if self._cur_stroke and len(self._cur_stroke) > 1:
            pts = [QPointF(*self._to_widget(x, y)) for x, y in self._cur_stroke]
            pen_w = max(4.0, float(getattr(self, "erase_brush_px", 14.0)))
            if getattr(self, "erase_white", True):
                color = QColor("#ef4444")
            else:
                color = QColor("#f97316")
            p.setPen(QPen(color, pen_w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPolyline(pts)

    def _hit_box(self, pos: QPointF) -> int:
        for i in range(len(self.boxes) - 1, -1, -1):
            x1, y1, x2, y2 = self.boxes[i]["rect"]
            sx1, sy1 = self._to_widget(x1, y1)
            sx2, sy2 = self._to_widget(x2, y2)
            if QRectF(sx1, sy1, sx2 - sx1, sy2 - sy1).contains(pos):
                return i
        return -1

    def mousePressEvent(self, e):
        if self.image is None:
            return
        if e.button() == Qt.RightButton:
            self.cancel_mode.emit()
            return
        if e.button() != Qt.LeftButton:
            return
        pos = e.position()
        if self.quad_mode:
            # 选点透视：依次点击四角（左上 → 右上 → 右下 → 左下，顺序不限），点满 4 个即发出信号
            h, w = self.image.shape[:2]
            ix, iy = self._to_image(pos.x(), pos.y())
            ix = max(0, min(w - 1, ix))
            iy = max(0, min(h - 1, iy))
            self.quad_points.append((ix, iy))
            if len(self.quad_points) >= 4:
                pts = list(self.quad_points[:4])
                self.quad_points = []
                self.quad_mode = False
                self.update()
                self.quad_picked.emit(pts)
            else:
                self.update()
            return
        if self.erase_mode:
            self._cur_stroke = [self._to_image(pos.x(), pos.y())]
            self.update()
            return
        if self.manual_mode:
            self._drag_start = self._to_image(pos.x(), pos.y())
            self._drag_end = self._drag_start
            return
        # 先判定选中框上的删除 / ＋ 按钮
        for i, r in self._plus_rects.items():
            if r.contains(pos):
                self.box_plus.emit(i, self.mapToGlobal(pos.toPoint()))
                return
        for i, r in self._trash_rects.items():
            if r.contains(pos):
                self.box_delete.emit(i)
                return
        self.box_clicked.emit(self._hit_box(pos))

    def mouseMoveEvent(self, e):
        if self._cur_stroke is not None:
            self._cur_stroke.append(self._to_image(e.position().x(), e.position().y()))
            self.update()
        elif self._drag_start is not None:
            self._drag_end = self._to_image(e.position().x(), e.position().y())
            self.update()

    def mouseReleaseEvent(self, e):
        if self._cur_stroke is not None:
            stroke = self._cur_stroke
            self._cur_stroke = None
            if len(stroke) > 1:
                self.erase_strokes.emit(stroke)
            self.update()
            return
        if self._drag_start and self._drag_end:
            x1, y1 = self._drag_start
            x2, y2 = self._drag_end
            x1, x2 = sorted((x1, x2))
            y1, y2 = sorted((y1, y2))
            self._drag_start = self._drag_end = None
            if x2 - x1 > 15 and y2 - y1 > 15:
                self.box_drawn.emit((x1, y1, x2, y2))
            self.update()


class CameraDialog(QDialog):
    """OpenCV 原生摄像头取景拍照。"""

    def __init__(self, camera_index: int = 0, parent=None):
        super().__init__(parent)
        self.setWindowTitle("摄像头拍照")
        self.resize(720, 560)
        self.cap = cv2.VideoCapture(camera_index)
        self.frame = None
        self.label = QLabel("正在打开摄像头…")
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setMinimumSize(640, 460)
        btn_shot = QPushButton("拍照")
        btn_cancel = QPushButton("取消")
        box = QDialogButtonBox()
        box.addButton(btn_shot, QDialogButtonBox.AcceptRole)
        box.addButton(btn_cancel, QDialogButtonBox.RejectRole)
        lay = QVBoxLayout(self)
        lay.addWidget(self.label)
        lay.addWidget(box)
        btn_shot.clicked.connect(self._shot)
        btn_cancel.clicked.connect(self.reject)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        if self.cap.isOpened():
            self.timer.start(40)
        else:
            self.label.setText("未检测到摄像头，请改用「导入照片」、拖拽图片或检查设备权限。")

    def _tick(self):
        ok, frame = self.cap.read()
        if ok:
            self.frame = frame
            self.label.setPixmap(qpixmap(frame).scaled(self.label.size(), Qt.KeepAspectRatio))

    def _shot(self):
        if self.frame is not None:
            self.accept()
        else:
            QMessageBox.warning(self, "提示", "尚未获取画面")

    def closeEvent(self, e):
        self.timer.stop()
        if self.cap.isOpened():
            self.cap.release()
        super().closeEvent(e)

