# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_submodules

# PP-OCRv6（RapidOCR 3.x，首选） + PP-OCRv4（RapidOCR 1.x，兼容回退）
r3_datas, r3_binaries, r3_hidden = collect_all('rapidocr')
r1_datas, r1_binaries, r1_hidden = collect_all('rapidocr_onnxruntime')

# 电子文本 Word 导出（python-docx 自带模板）与 PDF 转 PNG（pypdfium2）
docx_datas = collect_data_files('docx')
pdfium_datas, pdfium_binaries, pdfium_hidden = collect_all('pypdfium2')

models = [
    ('..\\assets\\models\\handwriting_segmenter.onnx', 'models'),
    ('..\\assets\\models\\inoob_dis_handwriting.onnx', 'models'),
    ('..\\assets\\logo.png', 'assets'),
]

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=r3_binaries + r1_binaries + pdfium_binaries,
    datas=r3_datas + r1_datas + docx_datas + pdfium_datas + models,
    hiddenimports=(r3_hidden + r1_hidden + pdfium_hidden + collect_submodules('docx') + [
        'onnxruntime.capi.onnxruntime_pybind11_state',
        'PySide6.QtCore', 'PySide6.QtGui', 'PySide6.QtWidgets',
        'reportlab.pdfbase.cidfonts',
        'yaml', 'shapely', 'pyclipper', 'omegaconf', 'colorlog', 'tqdm', 'requests',
        'lxml._elementpath',
        'pypdfium2_raw',
    ]),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['torch', 'torchvision', 'tensorflow', 'matplotlib',
              'PySide6.QtWebEngineCore', 'PySide6.Qt3DCore', 'PySide6.QtQml', 'PySide6.QtQuick',
              'PIL.ImageTk', 'tkinter', 'onnx'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='CuotiStudio',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='..\\assets\\logo.ico',
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='CuotiStudio',
)
