# Ant错题本 · 路线图与外部对接清单（2026-12-28，更新至 v4.4.0）

> 本文对应 v4.4.0：**坚果云 WebDAV 云备份已落地并真实上传验证**（见第三节）；v4.4.0 新增错题本间错题移动（本地功能，见《方案说明与准备清单.md》「1u. v4.4.0 修正明细」），以下外部对接项（GitHub 升级接口 / 共享题库 / AI 搜题）待对应凭据与选型。
> 本文回答：软件技术栈、能否用 Rust 重写；并给出 GitHub 发布与升级接口、共享题库云、AI 搜题 / 以图搜图对接的设计与待办（需要你提供仓库 / 密钥 / 选型后即可实施）。

## 一、这个软件是用什么开发的？能不能用 Rust 写？

### 1. 现状技术栈（纯 Python 桌面应用）

| 层 | 现在用的 | 说明 |
|---|---|---|
| 语言 / 运行时 | Python 3.13 | 打包后最终用户无需安装 Python |
| 界面 | PySide6（Qt 6） | 四步向导、错题本管理、组卷打印、实时预览 |
| 图像处理 | OpenCV（透视 / 裁剪 / 去手写 / 漂白 / 涂抹）+ NumPy | `image_processing.py`、`ui_widgets.py` |
| OCR / 手写分离 | RapidOCR（PP-OCRv6 / v4，ONNX Runtime）+ 自训练手写分割 ONNX 模型 | `ocr_engine.py`、`assets/models/*.onnx` |
| 公式 | RapidLaTeXOCR / Pix2Text（可选）+ 规则回退 | `ocr_engine.py` |
| 打印 / 导出 | ReportLab（PDF 排版：A4 / B5 / A3 横版、分栏、题卡、留白）+ pypdfium2（PDF→PNG / 预览） | `print_export.py` |
| 题库 | SQLite（`cuoti.db`） | `db.py`，单文件、便携 |
| 打包 | PyInstaller（`CuotiStudio.spec` → `dist_v4/CuotiStudio/CuotiStudio.exe`） | 已经是单文件夹绿色 exe 发行 |

### 2. 能否用 Rust 编写？

**可以，但不建议推倒重来，推荐「渐进式迁移」：**

- 完全重写（UI + 图像处理 + OCR 管线 + PDF 排版）成本约等于重做一个新产品，且会损失已经稳定的 OCR / 手写分离模型接入与 60+ 项 GUI 回归保护。
- Rust 生态现状：
  - 界面：`egui` / `iced` / `Tauri`（Web 前端）均可用，但表格、拖拽、画布框选等复杂交互需要重写；PySide6 的现有 UI 代码无法直接复用。
  - 图像：`image` + `opencv` crate 可覆盖现有 OpenCV 能力。
  - OCR：RapidOCR 本身有 ONNX 模型，可用 `ort`（ONNX Runtime Rust 绑定）直接加载现有 `assets/models/*.onnx` 与 PP-OCR 模型，这部分可复用模型资产。
  - PDF：`printpdf` / `typst` 可替代 ReportLab，但排版细节（题卡、选项均分、留白横线）要重新实现。
  - SQLite：`rusqlite` 与现有 `cuoti.db` 完全兼容。
- **推荐的 Rust 切入顺序**：① 先把「共享题库服务端 / 升级接口 / 同步」用 Rust（axum + SQLite/Postgres）编写，独立于桌面端；② 桌面端把 OCR 管线或 PDF 渲染改成 Rust 动态库（PyO3）逐步替换；③ 若坚持全 Rust 客户端，用 Tauri（前端可复用部分 Web 技术）+ `ort` + `rusqlite` 另起 v5 分支，与 Python 版并行维护一段时间。
- 结论：**近期（v4.x）继续 Python 快速迭代；云端 / 服务端可以直接用 Rust；全 Rust 客户端列为 v5 长期选项。**

## 二、本轮（v4.2.0）已落地

1. 错题本管理页「筛选 / 排序」栏：分类筛选（例如「面积」只显示面积题）、题型筛选、编号升序 / 降序 / 最新入库 / **按题型分组（自定义顺序）** / 按分类分组、显示 N / 总数。
2. 题型自定义顺序：默认 填空 → 判断 → 选择 → 计算 → 操作 → 解决问题 → 几何；「题型排序…」对话框可上移 / 下移 / 恢复默认，设置保存为 `question_tag_order`。
3. 组卷页左侧排序新增「按题型分组（自定义顺序）」「按分类分组」，配合分类筛选 + 全选「加入组卷」快速凑完整试卷。
4. 组卷新增 **A3 横版**（420×297mm）：两列 / 三列（选「单页」时为一列），预览 / PDF / PNG 同步。
5. 品牌：窗口标题与关于显示 **Ant错题本**；新增「蚂蚁背错题本」Logo（`assets/logo.png`、`assets/logo.ico`，源图 `assets/logo_src/ant_logo.png`），exe 图标已嵌入；内部文件夹 / exe 文件名暂保留 `CuotiStudio` 以兼容老用户覆盖安装。

## 三、坚果云备份（WebDAV）— 已实现（v4.3.0）

- 坚果云 WebDAV：`https://dav.jianguoyun.com/dav/`，使用「账号（邮箱）+ 应用密码」（应用密码在坚果云网页 → 账户信息 → 安全选项 → 第三方应用管理 →「添加应用密码」生成，不是登录密码）。
- 已实现 `desktop/app/cloud_backup.py`（仅用 Python 标准库，无额外依赖）：
  - 设置项：`jianguoyun_url / jianguoyun_user / jianguoyun_app_pwd`（Windows DPAPI 加密，密文前缀 `dpapi:`；不可用时本地混淆 `obf:`，不落明文）、`jianguoyun_dir`（默认 `Ant错题本`）、`jianguoyun_device_id`（首次打开云备份自动生成 8 位十六进制）、`jianguoyun_keep`（默认 20）、`jianguoyun_last_backup`、`jianguoyun_auto_backup`。
  - 入口：工具栏「坚果云备份」、错题本管理页「云备份」→ 对话框：
    - **测试连接**：PROPFIND 根目录，校验账号 / 应用密码（401/403 提示用应用密码而非登录密码）；
    - **立即上传备份**：复用 `db.export_backup(embed_images=True)` 生成完整 JSON（内嵌图片）→ `PUT {dir}/devices/{device_id}/cuoti_backup_YYYYMMDD_HHMMSS.json` + `latest.json` → 列出目录只保留最新 `keep` 份，更旧的自动 `DELETE`；
    - **从云端恢复…**：列出 `{dir}/devices/*` 下所有设备的备份（本机 / 其他设备、时间、大小，最新在前）→ 选择 → 确认 → 下载到临时文件 → `db.import_backup()` 合并导入（重复题自动跳过，不覆盖本地修改）→ 刷新错题本并提示新增题本 / 题目 / 重复数；
    - **退出程序时自动备份**：勾选后 `closeEvent` 用后台线程上传（最多等 25 秒，网络失败不影响退出）；
    - 关闭对话框自动保存设置；网络操作在 `CloudTask(QThread)` 后台线程执行，不冻结界面。
- 真实验证（2026-12-28）：账号 `user@example.com` 连接成功；上传 `Ant错题本/devices/1a2b3c4d/cuoti_backup_20261228_212505.json`（7.73 MB，1 个错题本 / 18 道题）；云端列表可见；下载到全新临时目录恢复得到 `1 本 / 18 题 / 0 重复`。`release/CuotiStudio/_internal/data/settings.json` 已写入该账号与应用密码（`dpapi:` 密文）。
- 注意：DPAPI 密文绑定当前 Windows 用户；把整个 `CuotiStudio` 文件夹拷到另一台电脑 / 另一个 Windows 用户时密码无法解密，首次打开云备份在密码框重新填写应用密码即可（题库与其它设置不受影响）。
- 离线回归：`dev/mock_webdav.py` 本地 Mock WebDAV 服务 + `dev/test_v4_gui.py` [64]（加密、连接、错误密码、3 次上传保留 2 份、旧备份清理、多设备列表、退出自动备份、全新目录恢复、关闭自动保存）。

## 四、GitHub 发布 + 软件升级接口

> **已发布（2026-12-28）**：仓库 <https://github.com/Antlovecat/ant-cuotiben>（Public，MIT）；首个 Release <https://github.com/Antlovecat/ant-cuotiben/releases/tag/v4.3.0>，资产 `CuotiStudio-Windows-v4.3.0.zip`（489.8 MB）、`CuotiStudio-Windows-v4.3.0-update.zip`（489.8 MB）、`latest.json`。仓库含源码（`desktop/`、`dev/`、`android/` 原型、脱敏 `docs/`）、`README.md`、`LICENSE`、`THIRD-PARTY-NOTICES.md`、`requirements.txt`、`assets/logo*` 与 `docs/screenshots/`；发布脚本 `dev/publish_github.py`（`init` 推源码 / `release` 建 Release 传资产，空仓库会先用 Contents API 引导初始化）。

- 仓库：`Antlovecat/ant-cuotiben`，默认分支 `main`；发布流程：
  1. `release/` 下生成 `错题工坊-CuotiStudio-Windows-vX.Y.Z.zip` 与 `-覆盖更新.zip`；
  2. GitHub Releases 打 tag `vX.Y.Z`，上传两个 zip 与 `覆盖安装.bat`；
  3. 源码推送 + `LICENSE`（建议 MIT）+ `README.md` + `.gitignore`（排除 `dist*`、`build*`、`release/CuotiStudio/_internal/data`、`*.db`）。
- 升级接口（`updater.py`）：
  - `GET https://api.github.com/repos/{owner}/{repo}/releases/latest` → 读取 `tag_name`、`body`、`assets`；
  - 与 `config.VERSION` 做语义版本比较；有新版时弹窗显示更新说明 + 「打开下载页 / 下载覆盖更新包」；可选「启动时静默检查」（设置项 `update_check_on_start`、`update_repo`）。
  - 也支持自建 / Gitee 镜像：设置自定义 `update_manifest_url`（返回 `{version, url, notes, sha256}` 的 JSON）。
  - 待定：是否开启启动检查、是否需要自动下载并校验 SHA-256（仓库地址与命名规则已确定：`vX.Y.Z`）。

## 五、共享题库云（每个使用者独立编号 + 总库去重）

目标：所有用户上传的错题进入一个公共题库项目；每个上传者拥有独立编号；可按编号导出自己的备份；全量汇总进总库去重、只保留唯一项。

### 1. 数据结构（建议）

```jsonc
// 单题（贡献包 / 总库共用）
{
  "hash": "sha256(normalized_text + latex + figure_hashes)",  // 去重键
  "title_text": "…", "latex_text": "…", "question_tags": "计算,填空",
  "category": "面积", "source": "…", "subject": "数学",
  "figures": ["sha256:…"],              // 图片按内容哈希存对象存储，避免重复
  "contributor_id": "AN-8F3K-2Q9Z",     // 上传者编号（首次上传生成并本地保存）
  "seq": 12, "created_at": "2026-12-28T…Z"
}
```

- **用户编号**：`AN-XXXX-XXXX`（随机 8 位，客户端生成并保存于设置 `contributor_id`；上传时携带；服务端可做频率限制）。
- **贡献包**：客户端「导出贡献包」生成脱敏 JSON（去掉日期 / 来源等个人痕迹可选项）+ 内置图片文件。
- **用户导出**：`GET /v1/contributors/AN-XXXX-XXXX/backup` 返回仅该编号上传的题目（含图片），客户端用 `db.import_backup()` 即可恢复。

### 2. 总库去重规则

- 归一化题干 / LaTeX（去空白、全半角统一、去题号）后计算 `hash`；
- 图片按文件内容 SHA-256 去重，保留一份对象；
- 同一 `hash` 只保留最早一条为「主条目」，其余合并为 `sources`（记录 contributor_id 列表）与出现次数；
- 定时任务（每日）全量重算 + 唯一索引兜底，保证总库无重复项。

### 3. 服务端选型（三选一，待你决定）

| 方案 | 成本 | 优点 | 注意 |
|---|---|---|---|
| A. GitHub 仓库 + Actions 合并（纯开源零服务器） | 免费 | 完全透明、可 PR 审核；Actions 自动合并到总库 `library.json` | 需要仓库写权限 token；大文件 / 图片用 Releases 或 LFS；并发量大有瓶颈 |
| B. Cloudflare Workers + D1 + R2 | 低（免费额度足够起步） | 无需运维、全球加速、可做接口 | 需要 Cloudflare 账号；国内访问速度需自测 |
| C. 自建（Rust axum 或 Python FastAPI + SQLite/Postgres + 对象存储） | 需服务器 | 可控、国内访问快（国内服务器需备案） | 运维与费用 |

- 客户端侧：本轮已具备「导出脱敏贡献包 + 导入备份」能力，下一步只需加一个「上传到共享题库」按钮（POST 到上面的接口）与「按我的编号恢复」。

## 六、搜题 / 以图搜图 / AI 接口

- **现状**：`search_engine.py` 的「按题干搜学习网站」依赖 360 站内检索 + 页面解析，图片检索有 360 图片、百度图片、搜狗 / 百度识图。
- **本轮后续计划**：
  1. **弃用 360**：移除 `so.com` 站内 / 图片检索；改用百度网页检索 + 必应（或直接调用百度 / 腾讯的搜索接口）。
  2. **百度 / 腾讯接口**：
     - 百度：智能云「题目搜索 / 教育搜索」类 API（需 `API_KEY`、`SECRET_KEY` 换 `access_token`）与百度识图 `graph.baidu.com`；
     - 腾讯：腾讯云「图片内容/题目理解」类服务或混元大模型（需 `SecretId`、`SecretKey`）；
     - 抽象成 `ai_provider` 设置：`baidu` / `tencent` / `openai_compatible`（自定义 base_url + key + model），在「搜题换配图 / 以图搜图」时优先走已配置的 AI 接口，未配置时回退到免密钥的网页检索。
  3. **AI 解析**（可选）：把题干发给大模型，返回解题思路 / 答案，显示在右侧预览区（仅作参考）。
  4. **小猿搜题 / 作业帮**：官方没有开放的个人可用网页版搜索接口；**模拟安卓系统抓取 App 内数据属于绕过访问控制 / 逆向抓包**，存在封号、法律与稳定性风险，不建议做。可行替代：作业帮网页版 / 小猿公开页面按题干检索（现有能力）、或通过官方商务合作接口。若确有自定义需求，建议做成「用户在浏览器手动打开搜索结果 → 一键把题图导入」的半自动流程。
- **需要你提供**：百度智能云 / 腾讯云账号的 Key（或明确先只做免密钥的百度 / 必应检索，等有 Key 再接 AI 接口）。

## 七、需要你确认 / 提供的清单（按优先级）

1. ~~GitHub 仓库~~ → **已建并发布：`Antlovecat/ant-cuotiben` + Release v4.3.0**（见第四节）；升级接口 `updater.py` 待 v4.5.0 实现。
2. ~~坚果云账号 + 应用密码~~ → **已提供，v4.3.0 已实现并真实上传验证**（见第三节）。
3. 百度智能云 / 腾讯云的 API Key（做 AI 搜题 / 以图搜图）；是否同意先「移除 360 → 用百度 / 必应 + 搜狗 / 百度识图」过渡。
4. 共享题库服务端选型：A（GitHub Actions 合并）/ B（Cloudflare）/ C（自建 Rust 服务）。
5. 是否需要把可执行文件名也改为 `AntCuoti.exe`（当前仅显示名 / 图标 / 标题改为 Ant错题本，文件名保留 `CuotiStudio.exe` 以便老用户一键覆盖安装）。

## 八、版本进度

- **v4.3.0（已完成）**：坚果云 WebDAV 备份（上传 / 列表 / 恢复 / 测试连接 / 退出自动备份 / 应用密码 DPAPI 加密）+ 离线 Mock WebDAV 回归 [64] + 真实坚果云上传验证。
- **v4.4.0（已完成）**：错题本内错题移动（工具栏「移动题目」/ 右键菜单 → 批量勾选移动到另一错题本；来源编号自动递补、目标末尾连续编号、字段与附图随题保留）+ 回归 [65] 与自检 `MovedQ`。
- **v4.5.0（待你提供后实施）**：
  - GitHub 升级检查（最新 Release 对比 + 下载覆盖更新包 + 设置项）与开源仓库文档（README / LICENSE / release 工作流）；
  - 移除 360 依赖，接入百度 / 必应检索与可配置 AI 接口框架（OpenAI 兼容 / 百度 / 腾讯适配器）；
  - 共享题库：贡献包上传 / 按用户编号恢复（先按选定服务端出接口联调）。
