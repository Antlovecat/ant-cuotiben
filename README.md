# Ant错题本（ant-cuotiben）

**拍一张试卷 → 去手写漂白 → 自动分题 → 入库错题本 → 组卷打印。**

一个**离线优先**的 Windows 桌面错题整理工具：照片与题库都在本机，不依赖云端账号；云备份只上传到你自己的坚果云（WebDAV）。桌面端使用 Python + PySide6（Qt Widgets）+ OpenCV + ONNX Runtime，当前版本 **v4.4.0**。

> 仓库同时保留了早期 Android 原型的源码（`android/`，Kotlin + Compose），便于后续迁移参考。

## 界面预览

| 智能分题 | 组卷打印（两列） |
| --- | --- |
| ![智能分题](docs/screenshots/03_split.png) | ![两列组卷](docs/screenshots/07_paper_two_col.png) |
| 错题本管理 | 原题检索 |
| ![错题本](docs/screenshots/09_notebook.png) | ![原题检索](docs/screenshots/05_reverse_search.png) |

> 截图为 v4.0 测试环境离屏渲染，界面文案在后续版本有更新。

## 功能

| 模块 | 能力 |
| --- | --- |
| 第 1 步 · 导入与预处理 | 拍照 / 图片文件 / **同屏多页导入**；旋转、裁剪、透视矫正、纠偏与清晰化；「一键矫正 + 去手写 + 漂白」 |
| 去手写与漂白 | 两个离线 ONNX 手写分割模型融合（4 类分割 + DIS 二分类）擦除黑笔与彩色笔迹并漂白页面；**漂白保护**：框选区域保持原样不漂白；「涂抹擦除」手动补擦（白笔覆盖 / 智能修复） |
| 第 2 步 · 智能分题 | RapidOCR（PP-OCRv6，离线）识别题号并分题；手动框选；**跨页拼合**；「框选为附图」 |
| 第 3 步 · 题目重排 | OCR 文本可改；公式片段转 LaTeX；选项排版（单行平分整行，放不下则一行一个）；附图位置可调 |
| 第 4 步 · 入库 | 错题本 / 分类 / 题型标签；**快速分组**：选中题目后外侧直接显示最常用的 4 个分类与题型标签，点一下即保存；支持自定义分类与题型标签 |
| 错题本管理 | 按分类 / 题型筛选；编号升降序、最新入库、**按题型分组**（题型顺序可自定义）、按分类分组；「重新排序」修复跳号 / 空号并自动往前递补；**错题移动**：把一道或多道题批量移动到另一个错题本（来源自动递补、目标末尾连续编号、分类 / 题型 / 附图 / 空行随题保留）；为单题增加附图；导出 / 导入备份（JSON，内嵌图片） |
| 组卷打印 | 左侧按分类 / 题型筛选并分组排序凑卷；纸张 A4 / B5 / **A3 横版**；1–3 列；留空行数（有线横线 / 无线空白）与**单题空行数**；附图位置「题上图下 / 图上题下」；预览随窗口放大；导出 PDF / PNG / 打印 |
| 原题检索 | 按题干文字检索学习网站题目页并抓取题目配图；以图搜图（搜狗 / 百度识图）按清晰度打分排序；离线测试环境默认不发请求 |
| 坚果云备份 | WebDAV：测试连接、上传整库备份（默认保留最近 20 份，旧的自动清理）、列出本机与其他设备的云端备份、从云端恢复（合并导入，重复题跳过）、退出程序时自动备份；应用密码用 Windows DPAPI 加密保存，`settings.json` 中不出现明文 |
| 其它 | 全流程撤销栈；`--selftest` 自检；数据全部保存在本机 SQLite 与 `data/images` |

## 下载（Windows）

在仓库的 **Releases** 页面下载（当前最新 v4.4.0）：

- `CuotiStudio-Windows-v4.4.0.zip`：完整包（Windows 10/11 x64，解压即用，不含任何个人数据）
- `CuotiStudio-Windows-v4.4.0-update.zip`：覆盖更新包（含 `覆盖安装.bat`，自动备份并保留原有题库 / 设置 / 图片，只替换程序文件）
- `latest.json`：自动更新清单（版本、文件名、大小、SHA-256）

历史版本（v4.3.0 起）同样保留在 Releases 中。

> 可执行文件名目前仍为 `CuotiStudio.exe`（显示名与图标为“Ant错题本”），以便老用户一键覆盖升级。安装包未做代码签名，SmartScreen 可能提示“未知发布者”。

## 源码说明

- `desktop/app/`：桌面端全部逻辑——界面（`ui_v4.py` / `ui_widgets.py`）、数据库（`db.py`）、图像处理与去手写（`image_processing.py`）、OCR（`ocr_engine.py`）、检索（`search_engine.py`）、排版导出（`reflow.py` / `print_export.py` / `text_export.py`）、云备份（`cloud_backup.py`）等。
- `desktop/CuotiStudio.spec`：PyInstaller 打包配置；`desktop/smoke_test.py`：冒烟测试。
- `dev/test_v4_gui.py`：离屏 Qt 端到端 GUI 回归（65 项，覆盖从导入到导出、云备份、错题移动的全流程）；`dev/mock_webdav.py`：离线测试用的 Mock WebDAV 服务。
- `docs/`：方案与迭代记录、路线图与外部对接清单。
- `android/`：Android 原型源码（不含模型文件与 `local.properties`）。

## 本地运行

需要 Python 3.10+（开发环境为 3.13，Windows 11 x64）。

```powershell
cd desktop
python -m venv .venv
.venv\Scripts\pip install -r ..\requirements.txt
.venv\Scripts\python main.py
```

### 模型文件（不随仓库分发）

去手写依赖两个约 169 MB 的 ONNX 模型，单文件超过 GitHub 限制，请自行下载后放到 `assets/models/`：

| 文件 | 来源 | 说明 |
| --- | --- | --- |
| `handwriting_segmenter.onnx` | `guoguo27/handwriting-segmenter`（Apache-2.0，基于 `Inoob/DIS-Handwriting-Remover` 的 IS-Net） | 4 类试卷手写分割（背景 / 印刷 / 手写 / 重叠） |
| `inoob_dis_handwriting.onnx` | `Inoob/DIS-Handwriting-Remover`（Apache-2.0）导出版 | 手写 / 印刷二分类分割，与 4 类模型融合决策 |

OCR 模型由 `rapidocr` 包自带（PP-OCRv6 det / rec / cls ONNX），无需另外准备。缺少手写模型时去手写会退化为传统彩色笔迹 + 漂白兜底。

### 打包 EXE

```powershell
cd desktop
.venv\Scripts\pyinstaller.exe --noconfirm --distpath dist_v4 --workpath build_v4 CuotiStudio.spec
```

`CuotiStudio.spec` 会引用 `..\assets\models\*.onnx`、`..\assets\logo.png` 与 `..\assets\logo.ico`，请先备齐这些文件（`assets/` 下随仓库提供了 Logo）。

## 自检与回归

```powershell
# 源码自检（离屏，不打开窗口）
$env:QT_QPA_PLATFORM = "offscreen"; $env:CUOTI_DATA_DIR = "$env:TEMP\cuoti_selftest"
desktop\.venv\Scripts\python desktop\main.py --selftest

# 65 项 GUI 端到端回归
$env:QT_QPA_PLATFORM = "offscreen"
desktop\.venv\Scripts\python dev\test_v4_gui.py

# 冒烟测试
desktop\.venv\Scripts\python desktop\smoke_test.py
```

`--selftest` 末尾会输出 `SELFTEST OK | OCR: … | Formula: … | Resequence: True | … | CloudBackup: True | MovedQ: True`；打包后的 EXE 也支持 `--selftest`（可用环境变量 `CUOTI_SELFTEST_OUT` 指定输出文件）。

## 数据与隐私

- 题库、图片、设置全部保存在程序目录的 `data/`（源码运行时为 `desktop/data/`），可用环境变量 `CUOTI_DATA_DIR` 指定其他目录。
- 坚果云应用密码仅在 Windows 上用 DPAPI 加密后存于 `settings.json`（`dpapi:` 密文）；换电脑或换 Windows 用户后需要重新填写。
- 仓库与 Release 中不包含任何真实题库、账号、应用密码或 API Key。

## 更新记录

- **v4.4.0**：错题本管理新增「错题移动」——工具栏「移动题目」或题目右键菜单，可把一道或多道题移动到另一个错题本；来源错题本自动递补编号，目标错题本末尾连续编号，分类 / 题型 / 附图 / 空行随题保留。
- **v4.3.0**：新增坚果云（WebDAV）云备份（上传 / 列出 / 恢复 / 退出自动备份，应用密码 DPAPI 加密）；品牌升级为「Ant错题本」；首次公开发布。
- 更早的 v4.0–v4.2 迭代见 `docs/方案说明与准备清单.md`。

## 路线图

- 文档见 [`docs/Ant错题本-路线图与外部对接清单.md`](docs/Ant错题本-路线图与外部对接清单.md) 与 [`docs/方案说明与准备清单.md`](docs/方案说明与准备清单.md)。
- 计划中：GitHub Release 自动升级接口；AI 搜题 / 以图搜图接入百度、腾讯等（替换现用的 360 站内检索）；共享题库（用户编号 `AN-XXXX-XXXX`、按编号导出、总库哈希去重）。

## 第三方组件与许可

本项目代码采用 [MIT License](LICENSE)。打包产物与源码依赖的第三方组件（PySide6 / Qt、OpenCV、ONNX Runtime、RapidOCR / PaddleOCR、pypdfium2、reportlab、python-docx 等）及参考过的开源项目见 [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)。

## 参与贡献

欢迎提交 Issue 和 Pull Request。提交前请确认：

- 不要提交真实题库、个人照片、坚果云账号 / 应用密码或其他密钥。
- 涉及界面 / 导出的改动，请附上 `main.py --selftest` 与 `dev/test_v4_gui.py` 的验证结果。
