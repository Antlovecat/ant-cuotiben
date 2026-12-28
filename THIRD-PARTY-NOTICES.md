# 第三方组件与许可说明

本项目自身代码采用 [MIT License](LICENSE)。下面列出源码依赖、打包产物内置以及设计与实现时参考过的第三方组件；它们各自遵循原有许可证，本项目不修改其许可条款。以各组件官方仓库 / 发行包中的 LICENSE 为准。

## 一、源码直接依赖（Python 包）

| 组件 | 用途 | 许可证 |
| --- | --- | --- |
| [PySide6 / Qt for Python](https://pypi.org/project/PySide6/) | 桌面界面（Qt Widgets） | LGPL-3.0（Qt 另有商业许可可选） |
| [OpenCV (opencv-python)](https://github.com/opencv/opencv-python) | 图像预处理、透视 / 纠偏、笔画检测 | Apache-2.0；OpenCV 本体 Apache-2.0（部分旧模块 BSD-3-Clause） |
| [NumPy](https://numpy.org/) | 数值与图像数组运算 | BSD-3-Clause |
| [ONNX Runtime](https://onnxruntime.ai/) | 离线推理手写分割模型 | MIT |
| [RapidOCR](https://github.com/RapidAI/RapidOCR) | 离线 OCR 推理框架（PP-OCRv6） | Apache-2.0 |
| [RapidOCR (onnxruntime) 1.x](https://pypi.org/project/rapidocr-onnxruntime/) | 旧版 PP-OCRv4 OCR 引擎（回退） | Apache-2.0 |
| [PaddleOCR / PP-OCR 模型](https://github.com/PaddlePaddle/PaddleOCR) | OCR 检测 / 识别 / 方向分类模型（经 rapidocr 分发） | Apache-2.0 |
| [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) / PDFium | PDF 页面渲染为 PNG | Apache-2.0 / BSD-3-Clause（PDFium） |
| [python-docx](https://python-docx.readthedocs.io/) | 电子文本导出 Word | MIT |
| [ReportLab](https://www.reportlab.com/) | PDF 排版（组卷打印） | BSD-3-Clause |
| [Pillow](https://python-pillow.org/) | 图片编解码 | MIT-CMU（HPND） |
| [Requests](https://requests.readthedocs.io/) | HTTP 检索与 WebDAV 调用 | Apache-2.0 |
| [PyYAML](https://pyyaml.org/) | 配置解析（rapidocr 依赖链） | MIT |
| [lxml](https://lxml.de/) | HTML / XML 解析 | BSD-3-Clause |
| [Shapely](https://shapely.readthedocs.io/) | 几何判断（rapidocr 依赖链） | BSD-3-Clause |
| [pyclipper](https://github.com/fonttools/pyclipper) | 多边形裁剪（rapidocr 依赖链） | MIT |
| [OmegaConf](https://omegaconf.readthedocs.io/) / [colorlog](https://github.com/borntyping/python-colorlog) / [tqdm](https://tqdm.github.io/) | rapidocr 配置与日志 / 进度 | BSD-3-Clause / MIT / MPL-2.0 & MIT |
| [PyInstaller](https://pyinstaller.org/) | 打包为 Windows EXE（仅构建期） | GPL-2.0 with PyInstaller exception（打包产物不受 GPL 约束） |

可选公式引擎（未安装时软件自动回退为 OCR 结构化结果，不随包分发）：`rapidlatexocr`（MIT）、`pix2text`（MIT）。

## 二、模型文件（不随仓库分发，需自行下载）

| 模型 | 来源 | 许可证 | 用途 |
| --- | --- | --- | --- |
| `handwriting_segmenter.onnx` | `guoguo27/handwriting-segmenter`（基于 `Inoob/DIS-Handwriting-Remover`、IS-Net） | Apache-2.0 | 4 类试卷手写分割（背景 / 印刷 / 手写 / 重叠） |
| `inoob_dis_handwriting.onnx` | `Inoob/DIS-Handwriting-Remover`（中文试卷标注训练的 IS-Net 二分类分割，导出为 ONNX） | Apache-2.0 | 手写 / 印刷二分类，与 4 类模型融合决策 |

## 三、设计参考（未复制代码）

以下开源项目仅在算法思路与交互设计上参考，本项目用 Python / Kotlin 独立实现：

- `gitstq/ClearMark`、`asp2809/Removing-Hand-Written-Annotations`：彩色笔迹 HSV / 色差检测与背景修补。
- `hiroi-sora/Umi-OCR`：离线 OCR 流水线与排版还原思路。
- `breezedeus/pix2text`：公式识别插件式接口设计。
- `catouse/wrong-notebook`、`DevMeteor/ErrorBook`、`margrop/wrong-notebook`：错题本数据模型与分类归档方式。
- `jrosebr1/imutils`、`Dodo8964/Image-Cleaner`：四点透视、投影纠偏、清晰度评分。
- `zongyi1999/TextRemoval`、`KadirKess/Python-Text-Remover`：无模型时的黑色长笔画检测兜底。
- `guoguo27/handwriting-segmenter`、`Inoob/DIS-Handwriting-Remover`：手写分割模型与预处理约定。

## 四、其它

- 原题检索会访问公开的搜索引擎与学习网站页面（360 站内检索、搜狗 / 百度识图等），相关页面与内容版权归各自站点所有；检索结果仅用于题目配图参考，请遵守目标站点的使用条款。
- 坚果云（WebDAV）为可选的用户自备服务，账号与应用密码只保存在本机。
