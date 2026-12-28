"""桌面界面入口（兼容旧导入路径）：v4.0 向导式实现位于 ui_v4.py。"""
from .ui_v4 import (  # noqa: F401
    SEARCH_MODES, STYLE, MainWindow, _selftest_output, main,
)
from .ui_widgets import CameraDialog, PhotoCanvas, qpixmap  # noqa: F401
