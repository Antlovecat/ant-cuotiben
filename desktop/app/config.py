"""全局配置与路径管理。"""
from __future__ import annotations

import json
import os
from pathlib import Path

APP_NAME = "CuotiStudio"
APP_TITLE = "Ant错题本 — 原生错题整理与打印工具"
VERSION = "4.3.0"


def app_data_dir() -> Path:
    """数据目录：优先使用程序旁边的 data，便于便携版携带。"""
    env = os.environ.get("CUOTI_DATA_DIR")
    if env:
        p = Path(env)
    else:
        p = Path(__file__).resolve().parent.parent / "data"
    p.mkdir(parents=True, exist_ok=True)
    return p


def images_dir() -> Path:
    p = app_data_dir() / "images"
    p.mkdir(parents=True, exist_ok=True)
    return p


def db_path() -> Path:
    return app_data_dir() / "cuoti.db"


def config_path() -> Path:
    return app_data_dir() / "settings.json"


DEFAULT_SETTINGS = {
    "auto_enhance": True,
    "auto_deskew": True,
    "auto_remove_handwriting": True,
    "handwriting_strength": 0,       # 0=智能AI(保印刷体), 1=标准, 2=加强, 3=仅彩色
    "page_bleach": True,             # 扫描全能王式页面漂白
    "formula_engine": "auto",        # auto / rapidlatexocr / pix2text / ocr_fallback
    "search_engine": "study_all",    # 学习网站优先（学科网/小猿搜题/作业帮等）
    "search_top_n": 8,
    "undo_depth": 15,                # 撤销栈：默认记忆最近 15 步
    "print_columns": 2,              # 1=单页（一页一列） 2=分栏（一页两列）
    "print_page_size": "A4",         # A4 / B5 / A3L（A3 横版 420×297mm）
    "print_a3_cols": 2,              # A3 横版分栏：2=两列，3=三列
    "print_show_text": True,
    "print_blank_lines": 2,
    "print_blank_ruled": True,       # 作答留白是否绘制横线：True=有线，False=无线（纯空白）
    "print_figure_position": "below",  # 附图位置：below=题上图下（先题干后附图），above=图上题下
    "camera_index": 0,
    "question_categories": ["未分类"],   # 题目分类（可自定义）：入库 / 编辑题目 / 组卷筛选共用
    "question_tags_custom": [],          # 自定义题型标签（在预设之外，全局可用）
    "question_tag_order": ["填空", "判断", "选择", "计算", "操作", "解决问题", "几何"],  # 题型自定义排序顺序（按题型分组时生效）
    "erase_white_cover": True,       # 涂抹擦除方式：True=白色覆盖（直接涂白） False=智能修复（inpaint）
    "erase_brush_size": 1,           # 涂抹笔刷力度：0=细 1=中 2=粗（按屏幕所见宽度映射到原图像素）
    # —— 坚果云（WebDAV）云备份，v4.3.0 ——
    "jianguoyun_url": "https://dav.jianguoyun.com/dav/",
    "jianguoyun_user": "",           # 坚果云账号（邮箱）
    "jianguoyun_app_pwd": "",        # 应用密码（DPAPI 加密保存，不是登录密码）
    "jianguoyun_dir": "Ant错题本",   # 坚果云 dav 根下的备份目录
    "jianguoyun_device_id": "",      # 设备标识（首次打开云备份自动生成 8 位十六进制）
    "jianguoyun_keep": 20,           # 云端每台设备保留最近 N 份备份
    "jianguoyun_last_backup": "",    # 上次上传成功时间
    "jianguoyun_auto_backup": False, # 退出程序时自动上传备份
}


def load_settings() -> dict:
    p = config_path()
    cfg = dict(DEFAULT_SETTINGS)
    if p.exists():
        try:
            cfg.update(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            pass
    # 防止调用方修改列表类默认值污染 DEFAULT_SETTINGS
    for k, v in list(cfg.items()):
        if isinstance(v, list):
            cfg[k] = list(v)
    return cfg


def save_settings(data: dict) -> None:
    cfg = load_settings()
    cfg.update(data)
    config_path().write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
