"""SQLite 错题本数据层。

v3.2：题目支持绑定附图（figure_paths，JSON 列表）；入库/导入时支持题目查重。
v4.0.5：题目增加入库自动编号 seq（按入库时间从 1 递增）、自定义分类 category、
        题型标签 question_tags（选择 / 判断 / 计算 / 几何 / 解决问题 / 填空 / 操作，可自定义）、纯图题标记 image_only。
"""
from __future__ import annotations

import base64
import difflib
import json
import mimetypes
import re
import sqlite3
import unicodedata
import uuid
from datetime import datetime
from pathlib import Path

from .config import db_path, images_dir

# 题目标签预设（组卷筛选常用题型）—— 用户也可追加自定义标签
QUESTION_TAG_PRESETS = ("选择", "判断", "计算", "几何", "解决问题", "填空", "操作")

SCHEMA = """
CREATE TABLE IF NOT EXISTS notebooks (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    subject TEXT DEFAULT '',
    grade TEXT DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS questions (
    id TEXT PRIMARY KEY,
    notebook_id TEXT NOT NULL,
    number TEXT DEFAULT '',
    title_text TEXT DEFAULT '',
    latex_text TEXT DEFAULT '',
    image_path TEXT DEFAULT '',
    enhanced_path TEXT DEFAULT '',
    original_path TEXT DEFAULT '',
    figure_paths TEXT DEFAULT '',
    source TEXT DEFAULT '',
    image_url TEXT DEFAULT '',
    tags TEXT DEFAULT '',
    category TEXT DEFAULT '',
    question_tags TEXT DEFAULT '',
    image_only INTEGER DEFAULT 0,
    seq INTEGER DEFAULT 0,
    blank_lines INTEGER DEFAULT 2,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(notebook_id) REFERENCES notebooks(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_questions_notebook ON questions(notebook_id);
"""


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _ensure_columns(con: sqlite3.Connection) -> None:
    """老库迁移：补齐新增列，并按入库时间回填自动编号 seq。"""
    try:
        cols = {r[1] for r in con.execute("PRAGMA table_info(questions)").fetchall()}
        added = False
        for col, ddl in (("figure_paths", "TEXT DEFAULT ''"),
                         ("category", "TEXT DEFAULT ''"),
                         ("question_tags", "TEXT DEFAULT ''"),
                         ("image_only", "INTEGER DEFAULT 0"),
                         ("seq", "INTEGER DEFAULT 0")):
            if col not in cols:
                con.execute(f"ALTER TABLE questions ADD COLUMN {col} {ddl}")
                added = True
        if added:
            con.commit()
        # 回填：按入库时间（created_at，其次 rowid）在每个错题本内从 1 递增
        rows = con.execute(
            "SELECT id, notebook_id FROM questions WHERE COALESCE(seq, 0) = 0 "
            "ORDER BY notebook_id, created_at ASC, rowid ASC").fetchall()
        if rows:
            next_seq: dict[str, int] = {}
            for nid in {r["notebook_id"] for r in rows}:
                cur = con.execute(
                    "SELECT COALESCE(MAX(seq), 0) FROM questions WHERE notebook_id=?", (nid,)).fetchone()[0]
                next_seq[nid] = int(cur or 0)
            for r in rows:
                nid = r["notebook_id"]
                next_seq[nid] = next_seq.get(nid, 0) + 1
                con.execute("UPDATE questions SET seq=? WHERE id=?", (next_seq[nid], r["id"]))
            con.commit()
    except Exception:
        pass


def parse_question_tags(v) -> list[str]:
    """把题型标签（逗号/顿号/空格分隔的字符串或列表）解析为去重列表。"""
    if not v:
        return []
    if isinstance(v, (list, tuple, set)):
        parts = [str(x) for x in v]
    else:
        parts = re.split(r"[,，、;；\s]+", str(v))
    out: list[str] = []
    for p in parts:
        s = p.strip()
        if s and s not in out:
            out.append(s)
    return out


def join_question_tags(tags) -> str:
    """规范题型标签为逗号分隔字符串（去重、去空白）。"""
    return ",".join(parse_question_tags(tags))


def connect() -> sqlite3.Connection:
    con = sqlite3.connect(str(db_path()))
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    _ensure_columns(con)
    return con


def new_id() -> str:
    return uuid.uuid4().hex[:12]


# ---------------- 附图路径与查重工具 ----------------
def dump_figure_paths(v) -> str:
    """把附图列表（list[str] / JSON 字符串）规范成 JSON 字符串存储。"""
    if not v:
        return ""
    if isinstance(v, str):
        s = v.strip()
        if not s:
            return ""
        if s.startswith("["):
            try:
                v = json.loads(s)
            except Exception:
                return s
        else:
            return json.dumps([s], ensure_ascii=False)
    if isinstance(v, (list, tuple)):
        out = [str(x) for x in v if x]
        return json.dumps(out, ensure_ascii=False) if out else ""
    return ""


def load_figure_paths(q) -> list[str]:
    """从题目行或字段值解析附图路径列表。"""
    v = q.get("figure_paths", "") if isinstance(q, dict) else q
    if not v:
        return []
    if isinstance(v, (list, tuple)):
        return [str(x) for x in v if x]
    s = str(v).strip()
    if not s:
        return []
    if s.startswith("["):
        try:
            arr = json.loads(s)
            return [str(x) for x in arr if x]
        except Exception:
            return []
    return [s]


_PUNCT_RE = re.compile(r"[\s\u3000]+")
_STRIP_CHARS = set("，。、；：！？（）()【】[]{}<>《》〈〉“”\"'‘’·,.!?;:-—_…~`|/\\＋+=*#@$%^&")


def normalize_text_key(text: str) -> str:
    """查重用的归一化题干：去题号、空白、标点、全半角差异，转小写。"""
    s = (text or "").strip()
    if not s:
        return ""
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r"^\s*(?:第\s*\d{1,3}\s*题|[（(]?\s*\d{1,3}\s*[.．、)）])\s*", "", s)
    s = _PUNCT_RE.sub("", s)
    s = "".join(ch for ch in s if ch not in _STRIP_CHARS)
    return s.lower()


def text_similarity(a: str, b: str) -> float:
    """两段题干的相似度 0~1（归一化后完全一致=1.0）。"""
    ka, kb = normalize_text_key(a), normalize_text_key(b)
    if not ka or not kb:
        return 0.0
    if ka == kb:
        return 1.0
    if len(ka) < 4 or len(kb) < 4:
        return 0.0
    ratio = difflib.SequenceMatcher(None, ka, kb).ratio()
    # 包含关系（OCR 多识别/少识别一小段）适当加权
    if ka in kb or kb in ka:
        ratio = max(ratio, 0.9 * min(len(ka), len(kb)) / max(len(ka), len(kb)) + 0.1)
    return round(ratio, 4)


def _find_dup_row(con: sqlite3.Connection, notebook_id: str, text: str,
                  exclude_id: str | None = None, threshold: float = 0.84):
    key = normalize_text_key(text)
    if len(key) < 4:
        return None
    rows = con.execute("SELECT * FROM questions WHERE notebook_id=?", (notebook_id,)).fetchall()
    best = None
    for r in rows:
        if exclude_id and r["id"] == exclude_id:
            continue
        sc = text_similarity(text, r["title_text"] or "")
        if sc >= threshold and (best is None or sc > best[1]):
            best = (dict(r), sc)
    return best


def find_duplicates(notebook_id: str, text: str, exclude_id: str | None = None,
                    threshold: float = 0.84) -> list[dict]:
    """在当前错题本中查找与 text 重复/高度相似的题目，返回 [{'q': 题目行, 'score': 0~1}]（降序）。"""
    key = normalize_text_key(text)
    if len(key) < 4 or not notebook_id:
        return []
    with connect() as con:
        rows = con.execute("SELECT * FROM questions WHERE notebook_id=?", (notebook_id,)).fetchall()
    out = []
    for r in rows:
        if exclude_id and r["id"] == exclude_id:
            continue
        sc = text_similarity(text, r["title_text"] or "")
        if sc >= threshold:
            out.append({"q": dict(r), "score": sc})
    out.sort(key=lambda x: x["score"], reverse=True)
    return out


# ---------------- 错题本 ----------------
def list_notebooks() -> list[dict]:
    with connect() as con:
        rows = con.execute(
            """SELECT n.*, (SELECT COUNT(*) FROM questions q WHERE q.notebook_id=n.id) AS count
               FROM notebooks n ORDER BY n.created_at DESC"""
        ).fetchall()
    return [dict(r) for r in rows]


def create_notebook(name: str, subject: str = "", grade: str = "",
                    nb_id: str | None = None, created_at: str | None = None) -> dict:
    """新建错题本；nb_id / created_at 供备份导入保留原始标识。"""
    item = {"id": str(nb_id).strip() if nb_id else new_id(),
            "name": name.strip() or "未命名错题本",
            "subject": subject, "grade": grade, "created_at": created_at or _now()}
    with connect() as con:
        con.execute("INSERT INTO notebooks (id,name,subject,grade,created_at) VALUES (?,?,?,?,?)",
                    (item["id"], item["name"], subject, grade, item["created_at"]))
    return item


def rename_notebook(nb_id: str, name: str, subject: str = "", grade: str = "") -> None:
    with connect() as con:
        con.execute("UPDATE notebooks SET name=?, subject=?, grade=? WHERE id=?",
                    (name, subject, grade, nb_id))


def delete_notebook(nb_id: str) -> None:
    with connect() as con:
        con.execute("DELETE FROM questions WHERE notebook_id=?", (nb_id,))
        con.execute("DELETE FROM notebooks WHERE id=?", (nb_id,))


# ---------------- 题目 ----------------
def list_questions(notebook_id: str | None = None) -> list[dict]:
    """列出题目：默认按编号（seq）升序自动排列（No.1 → N；未编号的排最后）。"""
    _order = ("ORDER BY CASE WHEN COALESCE(seq, 0) > 0 THEN seq ELSE 2147483647 END, "
              "created_at ASC, rowid ASC")
    with connect() as con:
        if notebook_id:
            rows = con.execute(f"SELECT * FROM questions WHERE notebook_id=? {_order}",
                               (notebook_id,)).fetchall()
        else:
            rows = con.execute(f"SELECT * FROM questions {_order}").fetchall()
    return [dict(r) for r in rows]


def get_question(qid: str) -> dict | None:
    with connect() as con:
        row = con.execute("SELECT * FROM questions WHERE id=?", (qid,)).fetchone()
    return dict(row) if row else None


def add_question(data: dict) -> dict:
    qid = data.get("id") or new_id()
    now = _now()
    item = {
        "id": qid,
        "notebook_id": data["notebook_id"],
        "number": str(data.get("number", "")),
        "title_text": data.get("title_text", ""),
        "latex_text": data.get("latex_text", ""),
        "image_path": data.get("image_path", ""),
        "enhanced_path": data.get("enhanced_path", ""),
        "original_path": data.get("original_path", ""),
        "figure_paths": dump_figure_paths(data.get("figure_paths", "")),
        "source": data.get("source", ""),
        "image_url": data.get("image_url", ""),
        "tags": data.get("tags", ""),
        "category": str(data.get("category", "") or "").strip(),
        "question_tags": join_question_tags(data.get("question_tags", "")),
        "image_only": int(bool(data.get("image_only", 0))),
        "seq": int(data.get("seq") or 0),
        "blank_lines": int(data.get("blank_lines", 2)),
        "created_at": data.get("created_at") or now,
        "updated_at": data.get("updated_at") or now,
    }
    with connect() as con:
        # 自动编号：按入库时间从 1 开始递增（每个错题本各自编号；导入备份时保留不冲突的编号）
        mx = con.execute("SELECT COALESCE(MAX(seq), 0) FROM questions WHERE notebook_id=?",
                         (item["notebook_id"],)).fetchone()[0]
        if item["seq"] <= int(mx or 0):
            item["seq"] = int(mx or 0) + 1
        con.execute("""INSERT INTO questions
            (id,notebook_id,number,title_text,latex_text,image_path,enhanced_path,
             original_path,figure_paths,source,image_url,tags,category,question_tags,
             image_only,seq,blank_lines,created_at,updated_at)
            VALUES (:id,:notebook_id,:number,:title_text,:latex_text,:image_path,:enhanced_path,
             :original_path,:figure_paths,:source,:image_url,:tags,:category,:question_tags,
             :image_only,:seq,:blank_lines,:created_at,:updated_at)""", item)
    return item


def update_question(qid: str, fields: dict) -> None:
    allowed = {"number", "title_text", "latex_text", "image_path", "enhanced_path",
               "original_path", "figure_paths", "source", "image_url", "tags",
               "category", "question_tags", "image_only",
               "blank_lines", "notebook_id"}
    data = {k: v for k, v in fields.items() if k in allowed}
    if not data:
        return
    if "figure_paths" in data:
        data["figure_paths"] = dump_figure_paths(data["figure_paths"])
    if "question_tags" in data:
        data["question_tags"] = join_question_tags(data["question_tags"])
    if "image_only" in data:
        data["image_only"] = int(bool(data["image_only"]))
    if "category" in data:
        data["category"] = str(data["category"] or "").strip()
    data["updated_at"] = _now()
    sql = "UPDATE questions SET " + ",".join(f"{k}=:{k}" for k in data) + " WHERE id=:id"
    data["id"] = qid
    with connect() as con:
        con.execute(sql, data)


def resequence_questions(notebook_id: str | None = None) -> int:
    """按当前编号顺序重新连续编号（1..N），删除题目后的空号由后序题目往前递补。

    只调整 seq，不改题目本身；返回实际发生变化的题目数。
    """
    changed = 0
    with connect() as con:
        if notebook_id:
            nb_ids = [notebook_id]
        else:
            nb_ids = [r["id"] for r in con.execute("SELECT id FROM notebooks").fetchall()]
        for nid in nb_ids:
            rows = con.execute(
                "SELECT id, seq FROM questions WHERE notebook_id=? "
                "ORDER BY CASE WHEN COALESCE(seq, 0) > 0 THEN seq ELSE 2147483647 END, "
                "created_at ASC, rowid ASC", (nid,)).fetchall()
            for i, r in enumerate(rows, start=1):
                if int(r["seq"] or 0) != i:
                    con.execute("UPDATE questions SET seq=? WHERE id=?", (i, r["id"]))
                    changed += 1
    return changed


def delete_question(qid: str) -> None:
    """删除题目，并把同一错题本中后续题目编号往前递补（重新连续排序）。"""
    with connect() as con:
        row = con.execute("SELECT notebook_id FROM questions WHERE id=?", (qid,)).fetchone()
        con.execute("DELETE FROM questions WHERE id=?", (qid,))
    if row and row["notebook_id"]:
        resequence_questions(row["notebook_id"])


def move_questions(qids: list[str], target_notebook_id: str) -> dict:
    """把若干题目移动到另一个错题本（v4.4.0）。

    - 题目本身内容（题干 / 分类 / 题型 / 错因 / 附图 / 原图路径 / 单题空行）随题一起走，不复制、不丢字段；
    - 目标错题本：按原错题本内的先后顺序（编号小的在前）追加到末尾，编号接着目标当前最大编号往后排；
    - 来源错题本：移走后的空号自动由后序题目往前递补（重新连续编号 1..N）；
    - 已经在目标错题本里的题目忽略不计。
    返回 {"moved": 实际移动题数, "sources": [来源错题本 id...], "target": 目标 id,
          "target_seqs": [移动后在目标中的编号...], "resequenced_sources": {来源 id: 递补调整题数}}
    """
    ids = [str(x) for x in dict.fromkeys(qids or []) if str(x or "").strip()]
    if not ids:
        return {"moved": 0, "sources": [], "target": target_notebook_id,
                "target_seqs": [], "resequenced_sources": {}}
    with connect() as con:
        tgt = con.execute("SELECT id FROM notebooks WHERE id=?", (target_notebook_id,)).fetchone()
        if not tgt:
            raise ValueError("目标错题本不存在")
        marks = ",".join("?" for _ in ids)
        rows = con.execute(
            f"SELECT id, notebook_id, seq, created_at FROM questions WHERE id IN ({marks})",
            ids).fetchall()
        moving = [r for r in rows if r["notebook_id"] != target_notebook_id]
        moving.sort(key=lambda r: (int(r["seq"] or 0) or 2147483647,
                                   r["created_at"] or "", r["id"]))
        sources = sorted({r["notebook_id"] for r in moving if r["notebook_id"]})
        mx = con.execute("SELECT COALESCE(MAX(seq), 0) FROM questions WHERE notebook_id=?",
                         (target_notebook_id,)).fetchone()[0]
        now = _now()
        new_seqs: list[int] = []
        for i, r in enumerate(moving, start=1):
            seq = int(mx or 0) + i
            con.execute("UPDATE questions SET notebook_id=?, seq=?, updated_at=? WHERE id=?",
                        (target_notebook_id, seq, now, r["id"]))
            new_seqs.append(seq)
    resequenced = {sid: resequence_questions(sid) for sid in sources}
    return {"moved": len(moving), "sources": sources, "target": target_notebook_id,
            "target_seqs": new_seqs, "resequenced_sources": resequenced}


def _backup_image_paths(data: dict) -> set[str]:
    """收集备份中引用的本地图片绝对路径（不含网址与内嵌 data URI）。"""
    out: set[str] = set()
    for q in data.get("questions", []):
        for k in ("image_path", "enhanced_path", "original_path"):
            v = (q.get(k) or "").strip() if isinstance(q.get(k), str) else ""
            if v and not v.startswith(("http://", "https://", "data:")):
                out.add(v)
        for p in load_figure_paths(q):
            if p and not p.startswith(("http://", "https://", "data:")):
                out.add(p)
    return out


def export_backup(out_file: str | Path, embed_images: bool = True) -> str:
    """导出备份；默认把本地图片以 data URI 内嵌，换目录/换版本导入也不丢图。"""
    data = {"format": 2, "notebooks": list_notebooks(), "questions": list_questions()}
    if embed_images:
        blobs: dict[str, str] = {}
        for p in sorted(_backup_image_paths(data)):
            fp = Path(p)
            try:
                if not fp.is_file() or fp.stat().st_size > 20 * 1024 * 1024:
                    continue
                mime = mimetypes.guess_type(fp.name)[0] or "image/png"
                blobs[fp.name] = f"data:{mime};base64," + base64.b64encode(fp.read_bytes()).decode("ascii")
            except Exception:
                continue
        if blobs:
            data["image_blobs"] = blobs
    Path(out_file).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(out_file)


def import_backup(in_file: str | Path) -> tuple[int, int, int]:
    """导入备份，返回 (新增错题本数, 新增题目数, 因查重跳过的题目数)。

    v4.0.8：保留备份中的错题本原始 id（否则题目 notebook_id 全部失配被跳过）；
    支持从备份内嵌 image_blobs 或旧路径恢复图片到当前数据目录，兼容旧版纯 JSON 备份。
    """
    data = json.loads(Path(in_file).read_text(encoding="utf-8"))
    blobs: dict[str, str] = data.get("image_blobs") or {}
    img_dir = images_dir()

    def _relocate(v):
        if not isinstance(v, str) or not v.strip():
            return v
        s = v.strip()
        if s.startswith(("http://", "https://", "data:")):
            return v
        fp = Path(s)
        name = fp.name
        if not name:
            return v
        target = img_dir / name
        uri = blobs.get(name) or blobs.get(s)
        if uri and ";base64," in uri:
            try:
                raw = base64.b64decode(uri.split(";base64,", 1)[1])
                if not target.exists() or target.stat().st_size != len(raw):
                    target.write_bytes(raw)
                return str(target)
            except Exception:
                pass
        src = fp if fp.is_file() else (img_dir / name if (img_dir / name).is_file() else None)
        if src is not None:
            if src.resolve() != target.resolve():
                try:
                    if not target.exists() or target.stat().st_size != src.stat().st_size:
                        target.write_bytes(src.read_bytes())
                except Exception:
                    return v
            return str(target)
        return v

    nb_cnt, q_cnt, dup_cnt = 0, 0, 0
    nb_map: dict[str, str] = {}
    for nb in data.get("notebooks", []):
        old_id = str(nb.get("id") or "").strip()
        if old_id and get_notebook(old_id):
            nb_map[old_id] = old_id
            continue
        created = create_notebook(nb.get("name", ""), nb.get("subject", ""), nb.get("grade", ""),
                                  nb_id=old_id or None, created_at=nb.get("created_at"))
        nb_map[old_id] = created["id"]
        nb_cnt += 1
    with connect() as con:
        for q in data.get("questions", []):
            qid = str(q.get("id") or "").strip()
            if qid and get_question(qid):
                continue
            nb_id = nb_map.get(q.get("notebook_id", "")) or q.get("notebook_id", "")
            if not get_notebook(nb_id):
                continue
            item = dict(q)
            item["notebook_id"] = nb_id
            for k in ("image_path", "enhanced_path", "original_path"):
                if item.get(k):
                    item[k] = _relocate(item[k])
            if item.get("figure_paths"):
                item["figure_paths"] = dump_figure_paths([_relocate(p) for p in load_figure_paths(item)])
            if _find_dup_row(con, nb_id, item.get("title_text", "")):
                dup_cnt += 1
                continue
            add_question(item)
            q_cnt += 1
    # 导入后同样保证每个错题本编号连续（旧备份可能带空洞或重复编号）
    for nid in set(nb_map.values()):
        resequence_questions(nid)
    return nb_cnt, q_cnt, dup_cnt


def get_notebook(nb_id: str) -> dict | None:
    with connect() as con:
        row = con.execute("SELECT * FROM notebooks WHERE id=?", (nb_id,)).fetchone()
    return dict(row) if row else None
