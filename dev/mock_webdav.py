"""本地 Mock WebDAV 服务器（仅用于离线测试坚果云云备份）。

支持坚果云用到的全部方法：PROPFIND（Depth 0/1）、MKCOL、PUT、GET、HEAD、DELETE，以及 Basic 认证。
行为尽量贴近坚果云：MKCOL 已存在目录返回 201；PROPFIND 不存在的路径返回 404；xlsx 等无关方法返回 501。
"""
from __future__ import annotations

import base64
import threading
import urllib.parse
from datetime import datetime, timezone
from email.utils import formatdate
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from xml.sax.saxutils import escape


class _Store:
    def __init__(self, username: str, password: str, prefix: str):
        self.lock = threading.Lock()
        self.files: dict[str, dict] = {}          # 逻辑路径 → {"data": bytes, "modified": float}
        self.dirs: set[str] = {""}                # 逻辑目录路径（"" 为根）
        self.auth = "Basic " + base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
        self.prefix = prefix.rstrip("/")

    def children(self, logical: str) -> list[tuple[str, bool]]:
        """返回 logical 目录下直接子项 (子路径, 是否目录)。"""
        out: list[tuple[str, bool]] = []
        pre = (logical + "/") if logical else ""
        for d in self.dirs:
            if not d or d == logical:
                continue
            if d.startswith(pre) and "/" not in d[len(pre):]:
                out.append((d, True))
        for f in self.files:
            if f.startswith(pre) and "/" not in f[len(pre):]:
                out.append((f, False))
        return out


def _mk_handler(store: _Store):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):  # 静默
            return

        # ---- 工具 ----
        def _full_path(self) -> str:
            return urllib.parse.urlsplit(self.path).path

        def _logical(self) -> str:
            path = urllib.parse.unquote(self._full_path())
            pre = store.prefix + "/"
            if path.startswith(pre):
                return path[len(pre):].strip("/")
            if path == store.prefix:
                return ""
            return path.lstrip("/")

        def _send(self, status: int, body: bytes = b"", ctype: str = "text/plain; charset=utf-8",
                  extra: dict | None = None):
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            if body and self.command != "HEAD":
                self.wfile.write(body)

        def _read_body(self) -> bytes:
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                n = 0
            return self.rfile.read(n) if n > 0 else b""

        def _check_auth(self) -> bool:
            if self.headers.get("Authorization") == store.auth:
                return True
            self._send(401, b"unauthorized", extra={"WWW-Authenticate": 'Basic realm="mock-webdav"'})
            return False

        def _href(self, logical: str, is_dir: bool) -> str:
            path = store.prefix + "/" + (logical or "")
            if is_dir and not path.endswith("/"):
                path += "/"
            return urllib.parse.quote(path)

        def _entry_xml(self, logical: str, is_dir: bool) -> str:
            name = logical.rsplit("/", 1)[-1] if logical else "dav"
            if is_dir:
                mtime = 0.0
                size = 0
                rt = "<d:resourcetype><d:collection/></d:resourcetype>"
            else:
                f = store.files[logical]
                mtime, size = f["modified"], len(f["data"])
                rt = "<d:resourcetype/>"
            lm = formatdate(mtime, usegmt=True) if mtime else formatdate(0, usegmt=True)
            return (f"<d:response><d:href>{escape(self._href(logical, is_dir))}</d:href>"
                    f"<d:propstat><d:prop><d:displayname>{escape(name)}</d:displayname>"
                    f"<d:getcontenttype>{'httpd/unix-directory' if is_dir else 'application/json'}</d:getcontenttype>"
                    f"{rt}<d:getcontentlength>{size}</d:getcontentlength>"
                    f"<d:getlastmodified>{lm}</d:getlastmodified></d:prop>"
                    f"<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>")

        # ---- 方法 ----
        def do_PROPFIND(self):
            self._read_body()
            if not self._check_auth():
                return
            logical = self._logical()
            depth = str(self.headers.get("Depth") or "1").strip()
            with store.lock:
                if logical in store.dirs:
                    items = [(logical, True)]
                    if depth != "0":
                        items += store.children(logical)
                elif logical in store.files:
                    items = [(logical, False)]
                else:
                    self._send(404, b"<d:error xmlns:d=\"DAV:\"><d:not-found/></d:error>",
                               ctype="application/xml; charset=utf-8")
                    return
                xml = ('<?xml version="1.0" encoding="UTF-8"?>'
                       '<d:multistatus xmlns:d="DAV:">'
                       + "".join(self._entry_xml(p, d) for p, d in items)
                       + "</d:multistatus>")
            self._send(207, xml.encode("utf-8"), ctype="application/xml; charset=utf-8")

        def do_MKCOL(self):
            self._read_body()
            if not self._check_auth():
                return
            logical = self._logical()
            parent = logical.rsplit("/", 1)[0] if "/" in logical else ""
            with store.lock:
                if logical in store.dirs or logical in store.files:
                    self._send(201)            # 与坚果云一致：已存在也返回 201
                    return
                if parent not in store.dirs:
                    self._send(409)
                    return
                store.dirs.add(logical)
            self._send(201)

        def do_PUT(self):
            body = self._read_body()
            if not self._check_auth():
                return
            logical = self._logical()
            parent = logical.rsplit("/", 1)[0] if "/" in logical else ""
            with store.lock:
                if parent not in store.dirs:
                    self._send(409)
                    return
                store.files[logical] = {"data": body, "modified": datetime.now(timezone.utc).timestamp()}
            self._send(201)

        def do_GET(self):
            if not self._check_auth():
                return
            logical = self._logical()
            with store.lock:
                f = store.files.get(logical)
                if f is None:
                    self._send(404)
                    return
                data = f["data"]
                lm = formatdate(f["modified"], usegmt=True)
            self._send(200, data, ctype="application/json; charset=utf-8", extra={"Last-Modified": lm})

        do_HEAD = do_GET

        def do_DELETE(self):
            if not self._check_auth():
                return
            logical = self._logical()
            with store.lock:
                if logical in store.files:
                    del store.files[logical]
                elif logical in store.dirs and logical:
                    store.dirs = {d for d in store.dirs if d != logical and not d.startswith(logical + "/")}
                    store.files = {k: v for k, v in store.files.items() if not k.startswith(logical + "/")}
                else:
                    self._send(404)
                    return
            self._send(204)

    return Handler


class MockWebDAVServer:
    """启动一个监听 127.0.0.1 随机端口的 Mock WebDAV 服务。

    用法::

        srv = MockWebDAVServer().start()
        url = srv.url          # http://127.0.0.1:<port>/dav/
        ...
        srv.stop()
    """

    def __init__(self, username: str = "demo@example.com", password: str = "app-password", prefix: str = "/dav"):
        self.store = _Store(username, password, prefix)
        self.username = username
        self.password = password
        self.prefix = "/" + prefix.strip("/")
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    @property
    def url(self) -> str:
        assert self._httpd is not None, "server not started"
        host, port = self._httpd.server_address[:2]
        return f"http://{host}:{port}{self.prefix}/"

    def start(self) -> "MockWebDAVServer":
        handler = _mk_handler(self.store)
        self._httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self._httpd.daemon_threads = True
        self._thread = threading.Thread(target=self._httpd.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        self._thread.start()
        return self

    def stop(self) -> None:
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None
        if self._thread is not None:
            self._thread.join(timeout=3)
            self._thread = None

    def snapshot(self) -> dict:
        """返回当前存储快照：{"dirs": [...], "files": {路径: 字节数}}（便于断言）。"""
        with self.store.lock:
            return {"dirs": sorted(self.store.dirs),
                    "files": {k: len(v["data"]) for k, v in sorted(self.store.files.items())}}
