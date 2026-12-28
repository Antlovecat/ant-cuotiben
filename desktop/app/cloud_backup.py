"""坚果云（Jianguoyun）WebDAV 云备份 —— 仅用 Python 标准库，无额外依赖。

远端目录结构（默认根目录 ``Ant错题本``，位于坚果云 WebDAV ``/dav/`` 下）::

    Ant错题本/devices/<device_id>/cuoti_backup_YYYYMMDD_HHMMSS.json   # 每次上传一份完整备份（内嵌图片）
    Ant错题本/devices/<device_id>/latest.json                          # 该设备最新一份备份的副本

- 每台电脑首次使用自动生成 ``device_id``（8 位十六进制），各设备互不覆盖；换电脑后用「从云端恢复」可看到所有设备的备份。
- 每次上传后按 ``keep`` 只保留最新 N 份历史备份，更旧的自动清理。
- 应用密码使用 Windows DPAPI（当前 Windows 用户）加密保存到 settings.json，非 Windows 或加密失败时退化为本地混淆；
  密文前缀 ``dpapi:`` / ``obf:``；兼容直接填写明文。
- 设置项：``jianguoyun_url / jianguoyun_user / jianguoyun_app_pwd / jianguoyun_dir / jianguoyun_device_id /
  jianguoyun_keep / jianguoyun_last_backup / jianguoyun_auto_backup``。
"""
from __future__ import annotations

import base64
import json
import shutil
import socket
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path

DEFAULT_BASE_URL = "https://dav.jianguoyun.com/dav/"
DEFAULT_REMOTE_DIR = "Ant错题本"
BACKUP_PREFIX = "cuoti_backup_"
LATEST_NAME = "latest.json"
DEFAULT_KEEP = 20
USER_AGENT = "AntCuoti/4.3 WebDAV"
_DAV = "{DAV:}"


class WebDAVError(RuntimeError):
    """坚果云 WebDAV 调用失败（网络 / 认证 / 服务端错误）。"""


class WebDAVAuthError(WebDAVError):
    """账号或应用密码错误（HTTP 401 / 403）。"""


class WebDAVNotFound(WebDAVError):
    """远端文件或目录不存在（HTTP 404）。"""


# ---------------------------------------------------------------------------
# 应用密码本地加密（DPAPI，失败时本地混淆）
# ---------------------------------------------------------------------------
_SECRET_KEY = b"AntCuoti-4.3-local-obfuscation-key"
_DPAPI_ENTROPY = b"AntCuoti-CloudBackup"


def _xor_bytes(data: bytes) -> bytes:
    k = _SECRET_KEY
    return bytes(b ^ k[i % len(k)] for i, b in enumerate(data))


def _dpapi(data: bytes, protect: bool) -> bytes | None:
    """用 Windows DPAPI 加密/解密（绑定当前 Windows 用户）；不可用时返回 None。"""
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class DATA_BLOB(ctypes.Structure):
            _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

        crypt32 = ctypes.windll.crypt32
        kernel32 = ctypes.windll.kernel32
        crypt32.CryptProtectData.argtypes = [
            ctypes.POINTER(DATA_BLOB), wintypes.LPCWSTR, ctypes.POINTER(DATA_BLOB),
            ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(DATA_BLOB)]
        crypt32.CryptProtectData.restype = wintypes.BOOL
        crypt32.CryptUnprotectData.argtypes = [
            ctypes.POINTER(DATA_BLOB), ctypes.c_void_p, ctypes.POINTER(DATA_BLOB),
            ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(DATA_BLOB)]
        crypt32.CryptUnprotectData.restype = wintypes.BOOL

        in_buf = ctypes.create_string_buffer(data, len(data))
        blob_in = DATA_BLOB(len(data), ctypes.cast(in_buf, ctypes.POINTER(ctypes.c_char)))
        ent_buf = ctypes.create_string_buffer(_DPAPI_ENTROPY, len(_DPAPI_ENTROPY))
        blob_ent = DATA_BLOB(len(_DPAPI_ENTROPY), ctypes.cast(ent_buf, ctypes.POINTER(ctypes.c_char)))
        blob_out = DATA_BLOB()
        if protect:
            ok = crypt32.CryptProtectData(ctypes.byref(blob_in), "AntCuoti", ctypes.byref(blob_ent),
                                          None, None, 0, ctypes.byref(blob_out))
        else:
            ok = crypt32.CryptUnprotectData(ctypes.byref(blob_in), None, ctypes.byref(blob_ent),
                                            None, None, 0, ctypes.byref(blob_out))
        if not ok:
            return None
        try:
            return ctypes.string_at(blob_out.pbData, blob_out.cbData)
        finally:
            kernel32.LocalFree(blob_out.pbData)
    except Exception:
        return None


def encode_secret(secret: str) -> str:
    """把应用密码加密成可写入 settings.json 的字符串。"""
    s = (secret or "").strip()
    if not s:
        return ""
    raw = s.encode("utf-8")
    blob = _dpapi(raw, True)
    if blob:
        return "dpapi:" + base64.b64encode(blob).decode("ascii")
    return "obf:" + base64.b64encode(_xor_bytes(raw)).decode("ascii")


def decode_secret(value: str) -> str:
    """还原 settings.json 里的应用密码；无法解密（如换电脑 / 换 Windows 用户）时返回空串。"""
    v = (value or "").strip()
    if not v:
        return ""
    if v.startswith("dpapi:"):
        try:
            blob = _dpapi(base64.b64decode(v[6:]), False)
        except Exception:
            blob = None
        return blob.decode("utf-8", "ignore") if blob else ""
    if v.startswith("obf:"):
        try:
            return _xor_bytes(base64.b64decode(v[4:])).decode("utf-8", "ignore")
        except Exception:
            return ""
    return v


# ---------------------------------------------------------------------------
# 配置与路径工具
# ---------------------------------------------------------------------------
def normalize_remote_dir(value) -> str:
    """规范化远端目录：去掉首尾斜杠，拒绝 ``..``；空则回落到默认目录 ``Ant错题本``。"""
    raw = str(value or "").replace("\\", "/").strip()
    parts = [p.strip() for p in raw.split("/") if p.strip() and p.strip() not in (".", "..")]
    return "/".join(parts) if parts else DEFAULT_REMOTE_DIR


def _safe_device_id(value) -> str:
    s = str(value or "").strip()
    ok = 1 <= len(s) <= 40 and all(c.isalnum() or c in "-_" for c in s)
    return s if ok else "default"


def cloud_config(settings: dict | None = None) -> dict:
    """从应用设置中解析坚果云连接参数（密码已解密）。"""
    s = settings or {}
    url = str(s.get("jianguoyun_url") or "").strip() or DEFAULT_BASE_URL
    if not url.lower().startswith(("http://", "https://")):
        url = "https://" + url
    try:
        keep = int(s.get("jianguoyun_keep") or DEFAULT_KEEP)
    except (TypeError, ValueError):
        keep = DEFAULT_KEEP
    return {
        "url": url,
        "user": str(s.get("jianguoyun_user") or "").strip(),
        "pwd": decode_secret(str(s.get("jianguoyun_app_pwd") or "")),
        "dir": normalize_remote_dir(s.get("jianguoyun_dir") or DEFAULT_REMOTE_DIR),
        "device_id": _safe_device_id(s.get("jianguoyun_device_id")),
        "keep": max(1, min(200, keep)),
    }


def backup_filename(dt: datetime | None = None) -> str:
    dt = dt or datetime.now()
    return f"{BACKUP_PREFIX}{dt.strftime('%Y%m%d_%H%M%S')}.json"


def _name_time(name: str) -> str:
    """从 ``cuoti_backup_20261228_213005.json`` 解析出 ``2026-12-28 21:30:05``；解析失败返回空串。"""
    try:
        core = name[len(BACKUP_PREFIX):-len(".json")] if name.startswith(BACKUP_PREFIX) else ""
        dt = datetime.strptime(core, "%Y%m%d_%H%M%S")
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return ""


def _fmt_ts(ts: float) -> str:
    try:
        return datetime.fromtimestamp(float(ts)).strftime("%Y-%m-%d %H:%M") if ts else "—"
    except Exception:
        return "—"


# ---------------------------------------------------------------------------
# WebDAV 客户端（PROPFIND / MKCOL / PUT / GET / DELETE）
# ---------------------------------------------------------------------------
def parse_multistatus(raw, logical_dir: str = "", self_path: str | None = None) -> list[dict]:
    """解析 PROPFIND 的 207 multistatus XML → 条目列表。

    每个条目：``{"name", "path", "is_dir", "size", "modified"}``；``path`` 为相对 WebDAV 根的逻辑路径。
    ``self_path`` 为被查询目录的 URL 路径（已解码），用于跳过目录自身条目。
    """
    text = raw.decode("utf-8", "replace") if isinstance(raw, (bytes, bytearray)) else str(raw)
    root = ET.fromstring(text.encode("utf-8"))
    out: list[dict] = []
    for resp in root.findall(f".//{_DAV}response"):
        href = resp.findtext(f"{_DAV}href") or ""
        href_path = urllib.parse.unquote(urllib.parse.urlsplit(href).path)
        if self_path is not None and href_path.rstrip("/") == str(self_path).rstrip("/"):
            continue
        prop = resp.find(f"{_DAV}propstat/{_DAV}prop")
        if prop is None:
            prop = resp.find(f".//{_DAV}prop")
        is_dir, size, modified, name = False, 0, 0.0, ""
        if prop is not None:
            rt = prop.find(f"{_DAV}resourcetype")
            is_dir = rt is not None and rt.find(f"{_DAV}collection") is not None
            try:
                size = int((prop.findtext(f"{_DAV}getcontentlength") or "0").strip() or 0)
            except ValueError:
                size = 0
            lm = (prop.findtext(f"{_DAV}getlastmodified") or "").strip()
            if lm:
                try:
                    modified = parsedate_to_datetime(lm).timestamp()
                except Exception:
                    modified = 0.0
            name = (prop.findtext(f"{_DAV}displayname") or "").strip()
        if not name:
            name = urllib.parse.unquote(href_path.rstrip("/").rsplit("/", 1)[-1])
        if not name:
            continue
        path = f"{logical_dir}/{name}" if logical_dir else name
        out.append({"name": name, "path": path, "is_dir": is_dir, "size": size, "modified": modified})
    return out


class WebDAVClient:
    """极简 WebDAV 客户端（坚果云兼容）。"""

    def __init__(self, base_url: str, username: str, password: str, timeout: float = 30.0):
        self.base_url = (base_url or DEFAULT_BASE_URL).strip()
        if not self.base_url.endswith("/"):
            self.base_url += "/"
        self.username = username or ""
        self._auth = "Basic " + base64.b64encode(f"{self.username}:{password or ''}".encode("utf-8")).decode("ascii")
        self.timeout = float(timeout)

    # -- 底层请求 ----------------------------------------------------------
    def _url(self, path: str, dir_url: bool = False) -> str:
        rel = "/".join(urllib.parse.quote(seg, safe="")
                       for seg in str(path or "").replace("\\", "/").split("/") if seg)
        url = self.base_url + rel
        if dir_url and not url.endswith("/"):
            url += "/"
        return url

    def _request(self, method: str, path: str, data=None, headers: dict | None = None,
                 timeout: float | None = None, allow: tuple[int, ...] = (), dir_url: bool = False):
        url = self._url(path, dir_url=dir_url)
        if isinstance(data, str):
            data = data.encode("utf-8")
        hdrs = {"Authorization": self._auth, "User-Agent": USER_AGENT}
        if headers:
            hdrs.update(headers)
        req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout or self.timeout) as resp:
                return resp.status, dict(resp.headers), resp.read()
        except urllib.error.HTTPError as exc:
            status = exc.code
            try:
                body = exc.read() or b""
            except Exception:
                body = b""
            if status in allow:
                return status, dict(exc.headers or {}), body
            if status in (401, 403):
                raise WebDAVAuthError(
                    "坚果云认证失败：请检查账号与应用密码（需在坚果云网页「账户信息 → 安全选项 → 应用密码」中生成，"
                    "不是登录密码）") from None
            if status == 404:
                raise WebDAVNotFound(f"云端不存在：{path or '/'}") from None
            if status == 507:
                raise WebDAVError("坚果云空间不足（HTTP 507），请清理网盘空间后重试") from None
            if status >= 500:
                raise WebDAVError(f"坚果云服务暂时不可用（HTTP {status}），请稍后重试") from None
            snippet = body[:160].decode("utf-8", "replace").replace("\n", " ").strip()
            raise WebDAVError(f"坚果云返回异常（HTTP {status}）：{snippet or method}") from None
        except (socket.timeout, TimeoutError):
            raise WebDAVError("连接坚果云超时，请检查网络后重试") from None
        except urllib.error.URLError as exc:
            reason = getattr(exc, "reason", exc)
            if isinstance(reason, (socket.timeout, TimeoutError)):
                raise WebDAVError("连接坚果云超时，请检查网络后重试") from None
            raise WebDAVError(f"无法连接坚果云：{reason}") from None
        except OSError as exc:
            raise WebDAVError(f"网络错误：{exc}") from None

    # -- 对外操作 ----------------------------------------------------------
    def test_connection(self) -> str:
        status, _h, _b = self._request("PROPFIND", "", headers={"Depth": "0"}, dir_url=True, allow=(207,))
        if status != 207:
            raise WebDAVError(f"坚果云 WebDAV 响应异常（HTTP {status}）")
        return f"坚果云 WebDAV 可用（{self.base_url}）"

    def ensure_collection(self, path: str) -> None:
        """逐级创建远端目录（MKCOL）；目录已存在时坚果云也返回 201 / 405，均视为成功。"""
        cur = ""
        for part in [p for p in normalize_remote_dir(path).split("/") if p]:
            cur = f"{cur}/{part}" if cur else part
            self._request("MKCOL", cur, dir_url=True, allow=(200, 201, 405))

    def put(self, path: str, data: bytes) -> None:
        self._request("PUT", path, data=bytes(data), headers={"Content-Type": "application/json; charset=utf-8"})

    def get(self, path: str) -> bytes:
        _st, _h, body = self._request("GET", path)
        return body

    def delete(self, path: str, missing_ok: bool = True) -> None:
        self._request("DELETE", path, allow=(200, 204, 404) if missing_ok else (200, 204))

    def list_dir(self, path: str) -> list[dict]:
        """列目录（Depth: 1）；目录不存在时返回空列表。"""
        body = b'<?xml version="1.0" encoding="utf-8"?><d:propfind xmlns:d="DAV:"><d:allprop/></d:propfind>'
        status, _h, raw = self._request(
            "PROPFIND", path, data=body, dir_url=True, allow=(207, 404),
            headers={"Depth": "1", "Content-Type": "application/xml; charset=utf-8"})
        if status == 404:
            return []
        self_path = urllib.parse.unquote(urllib.parse.urlsplit(self._url(path, dir_url=True)).path)
        logical = "/".join(p for p in str(path or "").split("/") if p)
        return parse_multistatus(raw, logical_dir=logical, self_path=self_path)


# ---------------------------------------------------------------------------
# 云端备份业务
# ---------------------------------------------------------------------------
def make_client(settings: dict | None = None, timeout: float = 30.0) -> WebDAVClient:
    cfg = cloud_config(settings)
    if not cfg["user"]:
        raise WebDAVError("尚未填写坚果云账号（邮箱）")
    if not cfg["pwd"]:
        raise WebDAVError("尚未填写坚果云应用密码（在坚果云网页「账户信息 → 安全选项 → 添加应用密码」生成，不是登录密码）")
    return WebDAVClient(cfg["url"], cfg["user"], cfg["pwd"], timeout=timeout)


def test_connection(settings: dict | None = None, client: WebDAVClient | None = None) -> str:
    """测试连接；成功返回说明文字，失败抛出 WebDAVError（含认证失败）。"""
    cfg = cloud_config(settings)
    client = client or make_client(settings)
    client.test_connection()
    return f"连接成功：{cfg['user']} · {cfg['url']}"


def upload_backup(settings: dict | None = None, keep: int | None = None,
                  client: WebDAVClient | None = None, now: datetime | None = None) -> dict:
    """导出整库备份（内嵌图片）并上传到坚果云；返回上传结果摘要。"""
    from . import db

    settings = settings or {}
    cfg = cloud_config(settings)
    client = client or make_client(settings)
    keep = max(1, min(200, int(keep or cfg["keep"] or DEFAULT_KEEP)))
    now = now or datetime.now()
    dev_dir = f"{cfg['dir']}/devices/{cfg['device_id']}"
    tmp_dir = Path(tempfile.mkdtemp(prefix="cuoti_cloud_"))
    try:
        tmp = tmp_dir / backup_filename(now)
        db.export_backup(tmp, embed_images=True)
        raw = tmp.read_bytes()
        data = json.loads(raw.decode("utf-8"))
        client.ensure_collection(dev_dir)
        remote_path = f"{dev_dir}/{tmp.name}"
        client.put(remote_path, raw)
        client.put(f"{dev_dir}/{LATEST_NAME}", raw)
        # 只保留最新 keep 份（文件名内时间戳定宽，字典序即时间序）
        pruned = 0
        try:
            names = sorted([e["name"] for e in client.list_dir(dev_dir)
                            if not e["is_dir"] and e["name"].startswith(BACKUP_PREFIX)
                            and e["name"].endswith(".json")], reverse=True)
            for old in names[keep:]:
                try:
                    client.delete(f"{dev_dir}/{old}", missing_ok=True)
                    pruned += 1
                except WebDAVError:
                    pass
        except WebDAVError:
            pass
        return {
            "path": remote_path, "name": tmp.name, "size": len(raw),
            "notebooks": len(data.get("notebooks") or []), "questions": len(data.get("questions") or []),
            "uploaded_at": now.strftime("%Y-%m-%d %H:%M:%S"), "pruned": pruned,
            "device": cfg["device_id"], "dir": cfg["dir"],
        }
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def list_remote_backups(settings: dict | None = None, all_devices: bool = True,
                        client: WebDAVClient | None = None) -> list[dict]:
    """列出云端备份（最新在前）；``all_devices=True`` 时汇总所有设备的备份。"""
    settings = settings or {}
    cfg = cloud_config(settings)
    client = client or make_client(settings)
    devices_dir = f"{cfg['dir']}/devices"
    dev_ids = [e["name"] for e in client.list_dir(devices_dir) if e["is_dir"]]
    if all_devices:
        if cfg["device_id"] not in dev_ids:
            dev_ids.append(cfg["device_id"])
    else:
        dev_ids = [cfg["device_id"]]
    out: list[dict] = []
    for did in dev_ids:
        for e in client.list_dir(f"{devices_dir}/{did}"):
            if e["is_dir"] or not (e["name"].startswith(BACKUP_PREFIX) and e["name"].endswith(".json")):
                continue
            out.append({
                "device": did, "name": e["name"], "path": e["path"], "size": e.get("size") or 0,
                "modified": e.get("modified") or 0.0, "is_current": did == cfg["device_id"],
                "time_text": _name_time(e["name"]) or _fmt_ts(e.get("modified") or 0.0),
            })
    out.sort(key=lambda r: (r["name"], r["modified"]), reverse=True)
    return out


def download_backup(settings: dict | None = None, remote_path: str = "", dest: str | Path | None = None,
                    client: WebDAVClient | None = None) -> Path:
    """下载远端备份到本地临时文件（或指定路径），返回本地路径。"""
    client = client or make_client(settings)
    raw = client.get(remote_path)
    if dest is None:
        dest = Path(tempfile.mkdtemp(prefix="cuoti_cloud_dl_")) / (Path(remote_path).name or "cuoti_backup.json")
    dest = Path(dest)
    dest.write_bytes(raw)
    return dest


def restore_backup(settings: dict | None = None, remote_path: str = "",
                   client: WebDAVClient | None = None) -> dict:
    """下载云端备份并导入本地题库（与本地合并，重复题自动跳过）。"""
    from . import db

    local = download_backup(settings, remote_path, client=client)
    try:
        total = len(json.loads(local.read_text(encoding="utf-8")).get("questions") or [])
        n_nb, n_q, n_dup = db.import_backup(local)
        return {"path": remote_path, "notebooks": n_nb, "questions": n_q, "duplicates": n_dup, "total": total}
    finally:
        shutil.rmtree(local.parent, ignore_errors=True)
