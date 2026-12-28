"""搜题与清晰配图检索：优先在学科网 / 第一试卷网 / 小猿搜题 / 作业帮等学习网站检索。

说明：
- 学习网站多数有登录/动态渲染/反爬，桌面端通过 360 搜索的 `site:` 站内检索拿到各站题目页
  （360 结果里带 data-mdurl 真实地址），再抓取页面里的题目图片；页面为动态渲染拿不到图时，
  用该站结果标题去 360 图片检索匹配同题图片。
- 同时保留 百度图片 / Bing 图片 / 本地题库包（margrop/wrong-notebook-question-bank）作备选。
"""
from __future__ import annotations

import html
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from urllib.parse import quote, urljoin

import cv2
import numpy as np
import requests

from .image_processing import clarity_score

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}

# 学习类网站（名称, 主域名）
STUDY_SITES: list[tuple[str, str]] = [
    ("学科网", "zxxk.com"),
    ("第一试卷网", "shijuan1.com"),
    ("小猿搜题", "yuanfudao.com"),
    ("作业帮", "zuoyebang.com"),
]
_SITE_ENGINES = {"zxxk": ("学科网", "zxxk.com"), "shijuan1": ("第一试卷网", "shijuan1.com"),
                 "yuanfudao": ("小猿搜题", "yuanfudao.com"), "zuoyebang": ("作业帮", "zuoyebang.com")}

# 界面下拉框文字 → 内部引擎名
ENGINE_MAP = {
    "学习网站（学科网/第一试卷网/小猿搜题/作业帮）": "study_all",
    "仅学科网": "zxxk",
    "仅第一试卷网": "shijuan1",
    "仅小猿搜题": "yuanfudao",
    "仅作业帮": "zuoyebang",
    "百度图片": "baidu",
    "Bing 图片": "bing",
    "本地题库包": "local_bank",
}


@dataclass
class SearchCandidate:
    url: str
    title: str
    image: np.ndarray | None = None
    score: float = 0.0
    source: str = ""
    page_url: str = ""
    answer: str = ""        # 搜题结果：答案（作业帮等题目页解析出的参考答案）
    analysis: str = ""      # 搜题结果：解析
    snippet: str = ""       # 搜题结果：题干摘要 / 页面摘要


def _decode_image(data: bytes) -> np.ndarray | None:
    try:
        arr = np.frombuffer(data, np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        return img
    except Exception:
        return None


def _fetch(url: str, timeout: int = 10, referer: str = "") -> bytes | None:
    try:
        h = dict(HEADERS)
        if referer:
            h["Referer"] = referer
        r = requests.get(url, headers=h, timeout=timeout)
        if r.status_code == 200 and r.content:
            return r.content
    except Exception:
        pass
    return None


def _get(url: str, params: dict | None = None, timeout: int = 10) -> requests.Response | None:
    try:
        r = requests.get(url, params=params, headers=HEADERS, timeout=timeout)
        if r.status_code == 200:
            r.encoding = r.apparent_encoding or "utf-8"
            return r
    except Exception:
        pass
    return None


def _score_candidate(img: np.ndarray) -> float:
    h, w = img.shape[:2]
    if w < 180 or h < 90:
        return 0.0
    ratio = w / max(1, h)
    if ratio < 0.4 or ratio > 6.0:
        return 0.0
    focus = clarity_score(img)
    # 归一化清晰度 + 分辨率加权
    return focus * min(1.0, w / 700.0)


def _download_and_rank(entries: list[tuple[str, str, str]], top_n: int, source: str,
                       referer: str = "", max_check: int = 16) -> list[SearchCandidate]:
    """entries: [(图片地址, 标题, 页面地址)] → 下载、评分、按清晰度排序。"""
    uniq: list[tuple[str, str, str]] = []
    seen = set()
    for u, t, p in entries:
        if not u or u in seen:
            continue
        seen.add(u)
        uniq.append((u, t, p))
    uniq = uniq[:max_check]
    if not uniq:
        return []

    def work(e):
        u, t, p = e
        data = _fetch(u, timeout=7, referer=referer or p)
        if not data:
            return None
        img = _decode_image(data)
        if img is None:
            return None
        s = _score_candidate(img)
        if s <= 0:
            return None
        return SearchCandidate(url=u, title=t, image=img, score=round(s, 1),
                               source=source, page_url=p)

    cands: list[SearchCandidate] = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        for res in ex.map(work, uniq):
            if res is not None:
                cands.append(res)
    cands.sort(key=lambda c: c.score, reverse=True)
    return cands[:top_n]


# ---------------- 学习类网站 ----------------
def _compact_query(query: str) -> str:
    """站内检索用短检索词：取第一行、去题号/多余标点，最多约 42 字。"""
    s = (query or "").replace("\r", " ").strip()
    first = s.split("\n")[0].strip()
    first = re.sub(r"^\s*(?:第\s*\d{1,3}\s*题|[（(]?\s*\d{1,3}\s*[.．、)）])\s*", "", first)
    first = re.sub(r"[，。、；：！？（）()\[\]【】\"“”'‘’]", " ", first)
    first = re.sub(r"\s+", " ", first).strip()
    return first[:42] if len(first) > 42 else first


def _resolve_so_link(href: str) -> str:
    """把 360 跳转链接解析为真实地址（页面里是 location.replace("...")）。"""
    if not href:
        return ""
    if "so.com/link" not in href:
        return href
    r = _get(href, timeout=7)
    if r is not None:
        m = re.search(r'location\.replace\("([^"]+)"\)', r.text)
        if m:
            return m.group(1)
        m = re.search(r'URL=[\'"]([^\'"]+)[\'"]', r.text, re.I)
        if m:
            return m.group(1)
    return href


def _so_web_pages(query: str, domain: str, limit: int = 4) -> list[dict]:
    """360 站内网页检索：返回该域名下的题目页 [{title, url}]。"""
    r = _get("https://www.so.com/s", {"q": f"site:{domain} {query}"}, timeout=10)
    if r is None:
        return []
    blocks = re.findall(r'<h3[^>]*class="res-title[^"]*"[^>]*>(.*?)</h3>', r.text, re.S)
    pages: list[dict] = []
    seen = set()
    for b in blocks:
        m_a = re.search(r"<a[^>]+>", b)
        attrs = m_a.group(0) if m_a else b
        md = re.search(r'data-mdurl="([^"]+)"', attrs)
        href = re.search(r'href="([^"]+)"', attrs)
        url = html.unescape(md.group(1)) if md else (html.unescape(href.group(1)) if href else "")
        title = html.unescape(re.sub(r"<[^>]+>", "", b)).strip()
        if not url:
            continue
        url = _resolve_so_link(url)
        if url in seen:
            continue
        seen.add(url)
        pages.append({"title": title[:80], "url": url})
        if len(pages) >= limit:
            break
    return pages


_BAD_IMG = re.compile(r"logo|icon|avatar|qrcode|orcode|erweima|sprite|banner|ad[_-]|ad\d|loading|blank|default|nopic|share|wechat|weixin|openapp|download", re.I)


def _extract_page_images(url: str, limit: int = 4) -> list[str]:
    """抓取学习网站题目页里的候选图片（og:image + img[src/data-src/...])。"""
    r = _get(url, timeout=7)
    if r is None or len(r.text) < 400:
        return []
    t = r.text
    urls: list[str] = []
    urls += re.findall(r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\'][^>]+content=["\']([^"\']+)', t, re.I)
    urls += [m[0] if isinstance(m, tuple) else m for m in re.findall(
        r'<img[^>]+(?:src|data-src|data-original|data-echo|data-lazy-src)=["\']([^"\']+)["\']', t, re.I)]
    out: list[str] = []
    seen = set()
    for u in urls:
        u = html.unescape((u or "").strip())
        if not u or u.startswith("data:") or _BAD_IMG.search(u):
            continue
        full = urljoin(url, u)
        if not full.startswith("http"):
            continue
        if not re.search(r"\.(?:jpg|jpeg|png|webp|bmp)", full, re.I) and "image" not in full.lower():
            continue
        if full in seen:
            continue
        seen.add(full)
        out.append(full)
        if len(out) >= limit:
            break
    return out


def _so_image_search(query: str, top_n: int = 4) -> list[tuple[str, str, str]]:
    """360 图片检索（作为学习网站动态页取不到图时的同题图片兜底）。"""
    r = _get("https://image.so.com/j", {"q": query[:28], "src": "srp", "sn": 0, "pn": 12}, timeout=8)
    if r is None:
        return []
    try:
        data = r.json()
    except Exception:
        return []
    if not isinstance(data, dict):
        return []
    out = []
    for it in data.get("list", []):
        img = it.get("img") or it.get("thumb") or ""
        title = str(it.get("title") or query)
        link = str(it.get("link") or "")
        if img.startswith("http"):
            out.append((img, title, link))
        if len(out) >= top_n:
            break
    return out


def _search_one_site(query: str, name: str, domain: str, top_n: int = 4) -> list[SearchCandidate]:
    pages = _so_web_pages(query, domain, limit=4)
    page_imgs: list[tuple[str, str, str]] = []
    if pages:
        # 并行抓各题目页的候选图
        with ThreadPoolExecutor(max_workers=min(4, len(pages[:3]))) as ex:
            futs = {ex.submit(_extract_page_images, pg["url"], 3): pg for pg in pages[:3]}
            for f in as_completed(futs):
                pg = futs[f]
                try:
                    imgs = f.result()
                except Exception:
                    imgs = []
                for u in imgs:
                    page_imgs.append((u, pg["title"], pg["url"]))
    cands = _download_and_rank(page_imgs, top_n, name)

    # 学习网站题目页多为动态渲染（如学科网）或页面无图：用该站结果标题做同题图片检索兜底
    if len(cands) < 2 and pages:
        used = {c.url for c in cands}
        for pg in pages[:2]:
            entries2 = _so_image_search(pg["title"], 2)
            extra = _download_and_rank(
                [(u, f"{t}（{name}）"[:64], link or pg["url"]) for u, t, link in entries2],
                2, name)
            if not extra:
                # 360 图片接口被限流时改用百度图片按标题检索
                try:
                    for c2 in search_baidu_images(pg["title"], 2):
                        c2.source = name
                        c2.title = f"{c2.title or pg['title']}（{name}）"[:64]
                        c2.page_url = pg["url"]
                        extra.append(c2)
                except Exception:
                    extra = []
            for c in extra:
                if c.url not in used:
                    used.add(c.url)
                    cands.append(c)
            if len(cands) >= top_n:
                break
        cands.sort(key=lambda c: c.score, reverse=True)
    return cands[:top_n]


def search_study_sites(query: str, top_n: int = 8,
                       sites: list[tuple[str, str]] | None = None) -> list[SearchCandidate]:
    """在学科网 / 第一试卷网 / 小猿搜题 / 作业帮等学习网站检索原题图片。"""
    q = _compact_query(query)
    if not q:
        return []
    use_sites = sites or STUDY_SITES
    q = q[:60]
    per: dict[str, list[SearchCandidate]] = {}
    per_n = max(2, top_n)
    with ThreadPoolExecutor(max_workers=max(1, len(use_sites))) as ex:
        futs = {ex.submit(_search_one_site, q, name, dom, per_n): name for name, dom in use_sites}
        for f in as_completed(futs):
            nm = futs[f]
            try:
                per[nm] = f.result()
            except Exception:
                per[nm] = []
    # 各站轮流取，保证每个学习网站都有候选
    out: list[SearchCandidate] = []
    seen_url = set()
    max_len = max([len(v) for v in per.values()] + [0])
    for i in range(max_len):
        for name, _ in use_sites:
            lst = per.get(name, [])
            if i < len(lst):
                c = lst[i]
                if c.url not in seen_url:
                    seen_url.add(c.url)
                    out.append(c)
            if len(out) >= top_n:
                return out
    if out:
        return out
    # 各站都有结果页但图片都拿不到时，返回学习网站题目页链接（界面里可点击打开原页面）
    links: list[SearchCandidate] = []
    for name, dom in use_sites:
        for pg in _so_web_pages(q[:40], dom, limit=2):
            links.append(SearchCandidate(url=pg["url"], title=pg["title"], image=None,
                                         score=0.0, source=name, page_url=pg["url"]))
    return links[:top_n]


def site_search_urls(query: str) -> list[tuple[str, str]]:
    """各学习网站在浏览器中打开的检索地址（手动核对原题用）。"""
    q = _compact_query(query)
    if not q:
        return []
    qq = quote(q)
    return [
        ("学科网", f"https://search.zxxk.com/?q={qq}"),
        ("第一试卷网", f"https://www.so.com/s?q={quote('site:shijuan1.com ' + q)}"),
        ("小猿搜题", f"https://www.so.com/s?q={quote('site:yuanfudao.com ' + q)}"),
        ("作业帮", f"https://www.so.com/s?q={quote('site:zuoyebang.com ' + q)}"),
    ]


# ---------------- 百度 / Bing / 本地题库 ----------------
def search_bing_images(query: str, top_n: int = 6) -> list[SearchCandidate]:
    """Bing 图片搜索，解析 m 属性中的 murl。"""
    r = _get("https://www.bing.com/images/search",
             {"q": query, "form": "HDRSC2", "first": 1}, timeout=12)
    if r is None:
        return []
    entries: list[tuple[str, str, str]] = []
    for m in re.finditer(r'\bm="(\{[^"]+\})"', r.text):
        try:
            obj = json.loads(html.unescape(m.group(1)))
            u = obj.get("murl")
            t = obj.get("t", "")
            p = obj.get("purl", "")
            if u and u.startswith("http"):
                entries.append((u, t, p))
        except Exception:
            continue
    if not entries:
        for u in re.findall(r'"murl":"(https?[^"\\]+)"', r.text):
            entries.append((u.replace("\\/", "/"), "", ""))
    return _download_and_rank(entries[:20], top_n, "Bing")


def search_baidu_images(query: str, top_n: int = 6) -> list[SearchCandidate]:
    """百度图片 acjson 接口。"""
    r = _get("https://image.baidu.com/search/acjson",
             {"tn": "resultjson_com", "word": query, "pn": 0, "rn": 30}, timeout=12)
    if r is None:
        return []
    try:
        data = r.json()
    except Exception:
        return []
    entries: list[tuple[str, str, str]] = []
    for item in data.get("data", []):
        if not isinstance(item, dict):
            continue
        u = item.get("hoverURL") or item.get("middleURL") or item.get("thumbURL")
        if u and u.startswith("http"):
            entries.append((u, str(item.get("fromPageTitleEnc", "")), str(item.get("fromURL", ""))))
    return _download_and_rank(entries[:24], top_n, "百度")


def search_local_bank(query: str, bank_dir: str | Path, top_n: int = 6) -> list[SearchCandidate]:
    """离线题库包（兼容 margrop/wrong-notebook-question-bank 的 JSON 结构）。"""
    import difflib
    out: list[SearchCandidate] = []
    bank = Path(bank_dir)
    if not bank.exists():
        return out
    terms = set(re.findall(r"[\u4e00-\u9fff]{2,}|\d+", query))
    for fp in bank.rglob("*.json"):
        try:
            data = json.loads(fp.read_text(encoding="utf-8"))
        except Exception:
            continue
        items = data if isinstance(data, list) else data.get("questions", data.get("items", []))
        if not isinstance(items, list):
            continue
        for it in items[:2000]:
            stem = str(it.get("stem", it.get("question", it.get("title", ""))))
            sim = difflib.SequenceMatcher(None, query, stem).ratio()
            q_terms = set(re.findall(r"[\u4e00-\u9fff]{2,}|\d+", stem))
            overlap = len(terms & q_terms) / max(1, len(terms))
            score = 0.6 * sim + 0.4 * overlap
            if score < 0.25:
                continue
            img_rel = it.get("image") or it.get("image_path") or ""
            img_path = (fp.parent / img_rel) if img_rel else None
            img = None
            if img_path and img_path.exists():
                from .image_processing import load_image
                try:
                    img = load_image(img_path)
                except Exception:
                    img = None
            if img is not None:
                out.append(SearchCandidate(url=str(img_path), title=stem[:60],
                                           image=img, score=round(score * 100, 1),
                                           source="本地题库"))
        if len(out) >= top_n * 4:
            break
    out.sort(key=lambda c: c.score, reverse=True)
    return out[:top_n]


def search_question(query: str, engine: str = "study_all", top_n: int = 6,
                    bank_dir: str | Path | None = None) -> list[SearchCandidate]:
    """统一搜题入口。engine：study_all / zxxk / shijuan1 / yuanfudao / zuoyebang / baidu / bing / local_bank。"""
    q = re.sub(r"\s+", " ", query).strip()[:120]
    if not q:
        return []
    eng = (engine or "study_all").lower()
    if eng in ("study_all", "study", "学习网站"):
        return search_study_sites(q, top_n)
    if eng in _SITE_ENGINES:
        return search_study_sites(q, top_n, sites=[_SITE_ENGINES[eng]])
    if eng == "baidu":
        return search_baidu_images(q, top_n)
    if eng == "local_bank":
        return search_local_bank(q, bank_dir or Path.cwd(), top_n)
    res = search_bing_images(q, top_n)
    if not res:
        res = search_baidu_images(q, top_n)
    return res


# ---------------- 以图搜图（全网）----------------
def _encode_jpeg(image: np.ndarray, max_side: int = 900, quality: int = 86) -> bytes:
    """把 BGR 图像压成适合上传的 JPEG 字节（长边不超过 max_side）。"""
    if image is None or getattr(image, "size", 0) == 0:
        return b""
    img = image
    h, w = img.shape[:2]
    scale = min(1.0, float(max_side) / max(h, w, 1))
    if scale < 1.0:
        img = cv2.resize(img, (max(1, int(w * scale)), max(1, int(h * scale))),
                         interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), int(quality)])
    return buf.tobytes() if ok else b""


def _sogou_reverse(image: np.ndarray, top_n: int = 8) -> list[SearchCandidate]:
    """搜狗识图：上传图片 → /napi/pc/searchList（带 X-Time 头）→ 相似图候选。"""
    data = _encode_jpeg(image)
    if not data:
        return []
    try:
        s = requests.Session()
        s.headers.update(HEADERS)
        s.get("https://pic.sogou.com/", timeout=8)
        r = s.post("https://pic.sogou.com/pic/upload_pic.jsp",
                   files={"pic_path": ("q.jpg", data, "image/jpeg")},
                   headers={"Referer": "https://pic.sogou.com/"}, timeout=10)
        url = (r.text or "").strip()
        if not url.startswith("http"):
            return []
        ref = "https://pic.sogou.com/pics?query=" + quote(url, safe="")
        try:
            s.get(ref, headers={"Referer": "https://pic.sogou.com/"}, timeout=8)
        except Exception:
            pass
        r2 = s.get("https://pic.sogou.com/napi/pc/searchList",
                   params={"mode": 1, "start": 0, "xml_len": max(24, top_n * 2), "query": url},
                   headers={"X-Time": str(int(time.time() * 1000)), "Referer": ref}, timeout=10)
        j = r2.json()
        d = j.get("data") or {}
        items = d.get("items") or []
        entries: list[tuple[str, str, str]] = []
        for it in items:
            if not isinstance(it, dict):
                continue
            pic = it.get("originImage") or it.get("image") or it.get("thumbUrl") or it.get("picUrl") or ""
            if pic:
                entries.append((pic, str(it.get("title") or ""), str(it.get("pageUrl") or "")))
        return _download_and_rank(entries, top_n, "搜狗识图")
    except Exception:
        return []


def _baidu_graph_reverse(image: np.ndarray, top_n: int = 8) -> list[SearchCandidate]:
    """百度识图：上传 graph.baidu.com/upload（部分网络环境会被风控拒绝，失败时返回空）。"""
    data = _encode_jpeg(image)
    if not data:
        return []
    try:
        s = requests.Session()
        s.headers.update(HEADERS)
        s.get("https://graph.baidu.com/pcpage/index?tpl_from=pc", timeout=8)
        r = s.post("https://graph.baidu.com/upload",
                   params={"tn": "pc", "from": "pc", "image_source": "PC_UPLOAD_SEARCH_FILE",
                           "uptime": int(time.time() * 1000)},
                   files={"image": ("image.jpg", data, "image/jpeg")},
                   data={"tn": "pc", "from": "pc", "image_source": "PC_UPLOAD_SEARCH_FILE",
                         "imageType": "jpg"},
                   headers={"Referer": "https://graph.baidu.com/pcpage/index?tpl_from=pc",
                            "Origin": "https://graph.baidu.com"}, timeout=12)
        j = r.json()
        if j.get("status") != 0:
            return []
        page_url = (j.get("data") or {}).get("url") or ""
        if not page_url:
            return []
        page = s.get(page_url, headers={"Referer": "https://graph.baidu.com/"}, timeout=12).text
        entries: list[tuple[str, str, str]] = []
        seen: set[str] = set()
        for pat in (r'"thumbUrl":"(https?:[^"]+)"', r'"objurl":"(https?:[^"]+)"',
                    r'"thumburl":"(https?:[^"]+)"'):
            for m in re.finditer(pat, page):
                u = m.group(1).replace("\\/", "/")
                if u not in seen:
                    seen.add(u)
                    entries.append((u, "百度识图相似图", page_url))
        return _download_and_rank(entries, top_n, "百度识图")
    except Exception:
        return []


def _ocr_terms(image: np.ndarray, ocr_engine=None) -> str:
    if image is None or ocr_engine is None:
        return ""
    try:
        lines = ocr_engine.recognize(image)
        return " ".join(l.text for l in lines if (l.text or "").strip())
    except Exception:
        return ""


def reverse_image_search(image: np.ndarray, top_n: int = 8, query_hint: str = "",
                         ocr_engine=None) -> list[SearchCandidate]:
    """以图搜图（全网）。

    1) 先尝试真正的识图上传：搜狗识图、百度识图（返回相似图片，按清晰度排序）；
    2) 识图索引无命中（试卷/配图类图片很常见）时，自动降级为：
       图像 OCR 关键词 + 题干关键词 → 百度图片 / Bing 图片 / 学科网等学习网站检索，
       候选图的 source 会带上「识图·」前缀，界面会说明来源。
    """
    cands: list[SearchCandidate] = []
    for fn in (_sogou_reverse, _baidu_graph_reverse):
        try:
            cands += fn(image, top_n)
        except Exception:
            continue
    if cands:
        cands.sort(key=lambda c: c.score, reverse=True)
        out: list[SearchCandidate] = []
        seen: set[str] = set()
        for c in cands:
            if c.url not in seen:
                seen.add(c.url)
                out.append(c)
        return out[:top_n]

    # —— 识图索引无命中：图像/题干 OCR 关键词全网检索兜底 ——
    base = _compact_query(query_hint) if query_hint else ""
    ocr_q = _compact_query(_ocr_terms(image, ocr_engine))
    parts = [p for p in (base[:26], ocr_q[:16]) if p]
    q = " ".join(parts).strip() or base or ocr_q
    if not q:
        return []
    fallback: list[SearchCandidate] = []
    for fn, src in ((lambda: search_baidu_images(q, top_n), "百度"),
                    (lambda: search_bing_images(q, top_n), "Bing")):
        try:
            fallback += fn()
        except Exception:
            continue
        if len(fallback) >= top_n:
            break
    if len(fallback) < 2:
        try:
            for u, t, link in _so_image_search(base[:24] or q[:24], top_n):
                got = _download_and_rank([(u, t, link)], 1, "360图片")
                fallback += got
        except Exception:
            pass
    if len(fallback) < 2 and (base or ocr_q):
        try:
            fallback += search_study_sites(base or ocr_q, max(2, top_n - len(fallback)))
        except Exception:
            pass
    out2: list[SearchCandidate] = []
    seen2: set[str] = set()
    for c in fallback:
        if c.url in seen2 or c.image is None:
            continue
        seen2.add(c.url)
        if not str(c.source).startswith("识图·"):
            c.source = "识图·" + str(c.source)
        out2.append(c)
    out2.sort(key=lambda c: c.score, reverse=True)
    return out2[:top_n]


# =====================================================================
# 题干搜题：作业帮 / 小猿搜题（第 3 步题干出现后自动尝试）
# =====================================================================
# 说明：
# - 作业帮题目页 qb.zuoyebang.com/xfe-question/question/<id>.html（= www.zybang.com/question/<id>.html 跳转后）
#   可直连抓取，页面 SSR 内含题干、答案（reply.content）与解析（analysis）；
#   题目页链接通过移动搜索引擎（夸克 / 360 移动 / Bing）检索「作业帮 <题干>」获得。
# - 小猿搜题官方网页（yuansouti.com / yuanfudao.com）仅提供 App 下载介绍、没有公开的网页题库检索，
#   先按「小猿搜题 <题干>」检索其域下页面；没有命中时退一步用同一题干在公开题库里找同题并如实标注来源。
# - 搜索入口均做了内存缓存与请求间隔限制，避免频繁请求触发风控；任一入口失败自动换下一个。
import threading as _threading
from urllib.parse import unquote as _unquote

_MOBILE_UA = ("Mozilla/5.0 (Linux; Android 12; Pixel 6) AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/124.0.0.0 Mobile Safari/537.36")
_QSEARCH_CACHE: dict[str, tuple[float, str]] = {}
_QSEARCH_LOCK = _threading.Lock()
_QSEARCH_LAST = {"t": 0.0}
_QSEARCH_TTL = 600.0


def _http_text(url: str, mobile: bool = False, timeout: float = 10.0,
               min_interval: float = 1.0, cache: bool = True) -> str:
    """带缓存与节流的文本抓取：强制 identity 编码避免个别站点 gzip 头异常导致解码失败。"""
    now = time.time()
    if cache:
        with _QSEARCH_LOCK:
            ent = _QSEARCH_CACHE.get(url)
            if ent and now - ent[0] < _QSEARCH_TTL:
                return ent[1]
    with _QSEARCH_LOCK:
        wait = min_interval - (time.time() - _QSEARCH_LAST["t"])
        if wait > 0:
            time.sleep(min(3.0, wait))
        _QSEARCH_LAST["t"] = time.time()
    h = {"User-Agent": _MOBILE_UA if mobile else HEADERS["User-Agent"],
         "Accept-Language": "zh-CN,zh;q=0.9",
         "Accept-Encoding": "identity"}
    text = ""
    try:
        r = requests.get(url, headers=h, timeout=timeout)
        if r.status_code == 200 and r.content:
            raw = r.content
            enc = ""
            m_cs = re.search(rb"charset=[\"']?([A-Za-z0-9_\-]+)", raw[:3000], re.I)
            if m_cs:
                enc = m_cs.group(1).decode("ascii", "ignore").lower()
            if not enc:
                m_hd = re.search(r"charset=([A-Za-z0-9_\-]+)", str(r.headers.get("Content-Type") or ""), re.I)
                if m_hd:
                    enc = m_hd.group(1).lower()
            if enc in ("gbk", "gb2312", "gb-2312"):
                enc = "gb18030"
            if enc:
                text = raw.decode(enc, "ignore")
            else:
                text = raw.decode("utf-8", "ignore")
                if text.count("\ufffd") > 20:      # 未声明编码且不是 UTF-8：按 GB18030 再试
                    try:
                        gb = raw.decode("gb18030", "ignore")
                        if gb.count("\ufffd") < text.count("\ufffd"):
                            text = gb
                    except Exception:
                        pass
    except Exception:
        text = ""
    if cache and text:
        with _QSEARCH_LOCK:
            if len(_QSEARCH_CACHE) > 96:
                _QSEARCH_CACHE.clear()
            _QSEARCH_CACHE[url] = (time.time(), text)
    return text


def _html_clean(s: str, limit: int = 400) -> str:
    """HTML 片段 → 纯文本（<br> 保留换行，去标签、反转义、压缩空白）。"""
    s = html.unescape(s or "")
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"<sup>\s*", "^", s, flags=re.I)
    s = re.sub(r"<sub>\s*", "_", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = s.replace("\xa0", " ")
    s = re.sub(r"[ \t\r\f\v]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n", s).strip()
    return s[:limit]


def _js_unescape(s: str) -> str:
    """解 JS 字符串里的 \\uXXXX 与常见转义。"""
    s = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), s or "")
    return (s.replace("\\/", "/").replace('\\"', '"').replace("\\n", "\n")
             .replace("\\t", " ").replace("\\\\", "\\"))


def _stem_compact(q: str) -> str:
    """题干归一化：去题号、去空白与标点，用于相似度比较。"""
    s = (q or "").strip()
    s = re.sub(r"^\s*(?:第\s*\d{1,3}\s*题\s*[：:、.]?|[（(]?\s*\d{1,3}\s*[.．、)）])\s*", "", s)
    s = re.sub(r"[，。、；：！？（）()\[\]【】\"“”'‘’．.,;:!?—\-_/\\_|]+", "", s)
    return re.sub(r"\s+", "", s)


def stem_similarity(a: str, b: str) -> float:
    """题干相似度 0~1：字二元组 Dice 系数 + 题干覆盖率 + 数字重合（题干里的数值最敏感）。"""
    ca, cb = _stem_compact(a), _stem_compact(b)
    if len(ca) < 2 or len(cb) < 2:
        return 0.0
    if ca == cb:
        return 1.0
    if len(ca) > len(cb):
        ca, cb = cb, ca

    def grams(x: str) -> set[str]:
        return {x[i:i + 2] for i in range(len(x) - 1)}

    ga, gb = grams(ca), grams(cb)
    inter = len(ga & gb)
    dice = 2.0 * inter / max(1, len(ga) + len(gb))
    cover = inter / max(1, len(ga))
    na = set(re.findall(r"\d+(?:\.\d+)?", ca))
    nb = set(re.findall(r"\d+(?:\.\d+)?", cb))
    num = (len(na & nb) / max(1, len(na))) if na else 1.0
    return round(0.45 * dice + 0.35 * cover + 0.20 * num, 4)


def _parse_search_links(text: str, limit: int = 12) -> list[tuple[str, str]]:
    """从搜索结果页提取 [(url, title)]：优先解析夸克 data-reco JSON，再兜底解析 <a> 链接。"""
    if not text:
        return []
    raw = text
    out: list[tuple[str, str]] = []
    seen: set[str] = set()

    def add(u: str, t: str = ""):
        u = html.unescape(u or "").strip().strip("\"'")
        if not u.startswith("http") or u in seen:
            return
        seen.add(u)
        out.append((u, _html_clean(t, 120)))

    # 夸克：<div data-reco="{&quot;article_title&quot;:...,&quot;norm_url&quot;:...}">
    for m in re.finditer(r'data-reco="([^"]+)"', raw):
        try:
            js = json.loads(html.unescape(m.group(1)))
        except Exception:
            continue
        if isinstance(js, dict):
            add(str(js.get("norm_url") or js.get("url") or ""),
                str(js.get("article_title") or js.get("title") or ""))
        if len(out) >= limit:
            return out
    # 通用 <a> 链接（Bing / 360 移动 / 夸克链接等）
    for m in re.finditer(r'<a\b[^>]*?href="([^"]+)"[^>]*>(.*?)</a>', raw, re.S | re.I):
        href = html.unescape(m.group(1))
        title = _html_clean(m.group(2), 120)
        add(href, title)
        # 跳转链接里可能带 url=<目标地址>
        if ("url=" in href or "http%3A" in href or "%2F%2F" in href) and "baidu.com" not in href[:40]:
            dec = _unquote(href)
            for mm in re.finditer(r'https?://[^\s&"\'<>]+', dec):
                add(mm.group(0), title)
        if len(out) >= limit:
            return out
    # 页面里裸的 URL（有些移动结果页把真实地址放在 script / data 属性里）
    pool = html.unescape(raw)
    if len(pool) < 900000:
        pool2 = pool + "\n" + _unquote(pool)
        for mm in re.finditer(r'https?://(?:[\w-]+\.)+(?:com|cn|net|org)/[^\s"\'<>\\]+', pool2):
            add(mm.group(0).rstrip(").,;"), "")
            if len(out) >= limit + 8:
                break
    return out[:limit + 8]


def _engine_quark(query: str, limit: int = 12) -> list[tuple[str, str]]:
    return _parse_search_links(_http_text("https://quark.sm.cn/s?q=" + quote(query), mobile=True, timeout=9), limit)


def _engine_so(query: str, limit: int = 12) -> list[tuple[str, str]]:
    return _parse_search_links(_http_text("https://m.so.com/s?q=" + quote(query), mobile=True, timeout=9), limit)


def _engine_sogou(query: str, limit: int = 12) -> list[tuple[str, str]]:
    """搜狗移动搜索：结果以 <script type="application/json"> 内嵌 {url,title,content}。"""
    text = _http_text("https://m.sogou.com/web/searchList.jsp?keyword=" + quote(query), mobile=True, timeout=9)
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    for m in re.finditer(r'<script[^>]*type="application/json"[^>]*>(.*?)</script>', text, re.S):
        try:
            js = json.loads(m.group(1))
        except Exception:
            continue
        items = js if isinstance(js, list) else [js]
        for it in items:
            if not isinstance(it, dict):
                continue
            u = str(it.get("url") or "")
            t = str(it.get("title") or "")
            if u.startswith("http") and t and u not in seen:
                seen.add(u)
                out.append((u, _html_clean(t, 120)))
        if len(out) >= limit:
            break
    return out[:limit] or _parse_search_links(text, limit)


def _engine_bing(query: str, limit: int = 12) -> list[tuple[str, str]]:
    text = _http_text("https://cn.bing.com/search?q=" + quote(query) + "&mkt=zh-CN", timeout=9)
    out: list[tuple[str, str]] = []
    for blk in re.findall(r'<li class="b_algo".*?</li>', text, re.S):
        m = re.search(r'<h2[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', blk, re.S)
        if m:
            out.append((html.unescape(m.group(1)), _html_clean(m.group(2), 120)))
        if len(out) >= limit:
            break
    return out or _parse_search_links(text, limit)


# 搜索引擎顺序：夸克移动最稳定，其次 360 移动、Bing（任一处限流/改版自动换下一个）
_LINK_ENGINES = (("搜狗", _engine_sogou), ("夸克", _engine_quark), ("360", _engine_so), ("Bing", _engine_bing))
_ZB_URL_RE = re.compile(r"(?:zuoyebang|zybang)\.com/(?:xfe-question/)?question/([0-9a-fA-F]{32})\.html")
_SEARCH_HOST_RE = re.compile(r"(?:quark\.sm\.cn|sm\.cn|so\.com|bing\.com|baidu\.com|sogou\.com|toutiao\.com|"
                             r"yandex\.|google\.|so\.360\.cn|haosou\.com)")


_ENGINE_COOLDOWN: dict[str, float] = {}


def _collect_links(queries: list[str], accept, limit: int = 8,
                   enough: int = 0) -> list[tuple[str, str, str]]:
    """按 queries → 搜索引擎顺序收集符合 accept(url) 的链接 [(url, title, engine)]。

    - 某个入口返回空（被限流 / 改版）→ 本进程冷却 4 分钟，后续检索直接跳过，避免每次搜题都白等；
    - enough > 0 时，拿到 enough 条合格链接即提前返回（不必把所有入口 / 检索词都试一遍）。
    """
    out: list[tuple[str, str, str]] = []
    seen: set[str] = set()
    now = time.time()
    for q in queries:
        for ename, fn in _LINK_ENGINES:
            if _ENGINE_COOLDOWN.get(ename, 0.0) > now:
                continue
            got_here = 0
            try:
                res = fn(q)
            except Exception:
                res = []
            if not res:
                _ENGINE_COOLDOWN[ename] = now + 240.0
                continue
            for u, t in res:
                try:
                    if accept(u) and u not in seen:
                        seen.add(u)
                        out.append((u, t, ename))
                        got_here += 1
                except Exception:
                    continue
            if len(out) >= limit:
                return out
            if enough and got_here >= enough:
                return out
    return out


def parse_zuoyebang_question(page_html: str) -> dict:
    """解析作业帮题目页：返回 {stem, answer, analysis}。

    页面是 Nuxt SSR：题干在 <div class="question_xxx">，答案在 __NUXT__ 的 reply.content（DOM 兜底：
    “答案解析”与“为你推荐”之间的正文），解析在 analysis:"..."。
    """
    t = page_html or ""
    stem = answer = analysis = ""
    m = re.search(r'<div[^>]+class="question_[^"]*"[^>]*>(.*?)</div>', t, re.S)
    if m:
        stem = _html_clean(m.group(1), 400)
    if not stem:
        m = re.search(r"<title[^>]*>(.*?)</title>", t, re.S)
        if m:
            stem = _html_clean(re.sub(r"[_\-—|]?\s*作业帮.*$", "", html.unescape(m.group(1))), 400)
    m = re.search(r'reply:\{[^{}]*?content:"((?:[^"\\]|\\.)*)"', t, re.S)
    if m:
        answer = _html_clean(_js_unescape(m.group(1)), 1200)
    if not answer:
        i = t.find("答案解析")
        if i >= 0:
            seg = t[i:]
            k = seg.find("为你推荐")
            if k > 0:
                seg = seg[:k]
            seg = re.sub(r"<script.*?</script>", " ", seg, flags=re.S | re.I)
            txt = _html_clean(seg, 1500)
            lines = []
            for ln in txt.splitlines():
                ln = ln.strip()
                if not ln or ln in ("答案解析", "举报"):
                    continue
                ln = re.sub(r"^结果\d+\s*", "", ln).strip()
                if ln and ln != "举报":
                    lines.append(ln)
            answer = "\n".join(lines)[:1200]
    m = re.search(r'analysis:"((?:[^"\\]|\\.)*)"', t)
    if m:
        analysis = _html_clean(_js_unescape(m.group(1)), 800)
    # 答案清洗：去掉 DOM 版块标题 / “解答一 举报”等噪声行，保留真正解题内容
    if answer:
        clean_lines = []
        for ln in answer.splitlines():
            ln = ln.strip()
            if not ln or ln in ("答案解析", "查看更多优质解析", "查看更优质解析", "举报", "分析", "解答", "题目"):
                continue
            ln = re.sub(r"^解答[一二三四五六七八九十\d]+[：:\s]*", "", ln)
            ln = re.sub(r"^结果\d+\s*", "", ln)
            ln = re.sub(r"^举报\s*", "", ln)
            if ln and ln not in ("查看更多优质解析", "举报"):
                clean_lines.append(ln)
        answer = "\n".join(clean_lines)[:1200]
    return {"stem": stem, "answer": answer, "analysis": analysis}


def parse_generic_question_page(page_html: str) -> dict:
    """通用题目/答案页解析：标题、描述与正文纯文本（用于小猿/公开题库等页面）。"""
    t = page_html or ""
    title = desc = ""
    m = re.search(r"<title[^>]*>(.*?)</title>", t, re.S | re.I)
    if m:
        title = _html_clean(m.group(1), 160)
    m = re.search(r'<meta[^>]+(?:name|property)=["\'](?:description|og:description)["\'][^>]+content=["\']([^"\']+)',
                  t, re.I)
    if m:
        desc = _html_clean(html.unescape(m.group(1)), 400)
    body = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", t, flags=re.S | re.I)
    text = _html_clean(body, 2500)
    return {"title": title, "desc": desc, "text": text}


def _zb_id(url: str) -> str:
    m = _ZB_URL_RE.search(url or "")
    return m.group(1).lower() if m else ""


def _zb_page_url(qid: str) -> str:
    return f"https://qb.zuoyebang.com/xfe-question/question/{qid}.html"


def search_zuoyebang(query: str, top_n: int = 4) -> list[SearchCandidate]:
    """在作业帮检索题干：搜索引擎找题目页链接 → 抓取并解析题干 / 答案 / 解析 → 按题干相似度排序。"""
    q = _compact_query(query)
    if not q:
        return []
    accept = lambda u: bool(_ZB_URL_RE.search(u))
    queries = [f"作业帮 {q}"]
    q2 = q[:24]
    if q2 and q2 != q:
        queries.append(f"作业帮 {q2}")
    queries.append(f"site:zuoyebang.com {q}")

    def _search_once(qq: str) -> list[SearchCandidate]:
        links = _collect_links([qq], accept, limit=max(6, top_n * 2), enough=max(3, top_n))
        ids: list[str] = []
        for u, _t, _e in links:
            qid = _zb_id(u)
            if qid and qid not in ids:
                ids.append(qid)
        ids = ids[:max(top_n * 2, 4)]
        if not ids:
            return []

        def work(qid: str):
            page = _http_text(_zb_page_url(qid), timeout=9, min_interval=0.3)
            if not page:
                return None
            info = parse_zuoyebang_question(page)
            if not info["stem"] and not info["answer"]:
                return None
            return qid, info, stem_similarity(query, info["stem"])

        got: list[tuple[str, dict, float]] = []
        with ThreadPoolExecutor(max_workers=min(3, len(ids))) as ex:
            for r in ex.map(work, ids):
                if r is not None:
                    got.append(r)
        res_c: list[SearchCandidate] = []
        for qid, info, sim in got:
            if sim < 0.26:
                continue
            url = _zb_page_url(qid)
            res_c.append(SearchCandidate(
                url=url, title=(info["stem"] or "作业帮题目")[:60], image=None,
                score=round(sim * 100, 1), source="作业帮", page_url=url,
                answer=info["answer"], analysis=info["analysis"], snippet=info["stem"][:300]))
        # 相似度优先；同分时有答案解析的在前
        res_c.sort(key=lambda c: (c.score, 1 if (c.answer or c.analysis) else 0), reverse=True)
        return res_c[:top_n]

    for qq in queries:
        try:
            res = _search_once(qq)
        except Exception:
            res = []
        if res:
            return res
    return []


def _public_same_question(query: str, top_n: int = 3,
                          exclude_hosts: tuple[str, ...] = ("zuoyebang.com", "zybang.com")) -> list[SearchCandidate]:
    """公开题库同题兜底：用同一题干检索非作业帮的题目页，抓取后按题干相似度过滤。"""
    q = _compact_query(query)
    if not q:
        return []

    def accept(u: str) -> bool:
        if not u.startswith("http") or _SEARCH_HOST_RE.search(u):
            return False
        low = u.lower()
        if re.search(r"\.(?:js|css|png|jpe?g|gif|ico|svg|woff2?|json)(?:\?|$)", low):
            return False
        if any(x in low for x in ("ssl.", "qhres", "qhimg", "cdn.", "bdstatic", "bcebos", "w3.org", "schema.org")):
            return False
        return not any(h in low for h in exclude_hosts)

    links = _collect_links([f"{q} 答案 解析", f"{q[:22]} 答案"], accept, limit=7)
    urls: list[tuple[str, str]] = []
    seen = set()
    for u, t, _e in links:
        base = u.split("#")[0]
        if base in seen:
            continue
        seen.add(base)
        urls.append((u, t))
        if len(urls) >= 6:
            break
    if not urls:
        return []

    def work(item):
        u, t = item
        page = _http_text(u, timeout=6, min_interval=0.3)
        if not page:
            return None
        info = parse_generic_question_page(page)
        hay = " ".join(x for x in (info["title"], t, info["desc"]) if x)
        sim = stem_similarity(query, hay)
        if sim < 0.45:
            sim = max(sim, stem_similarity(query, hay + " " + info["text"][:300]) - 0.05)
        if sim < 0.45:
            return None
        title = (info["title"] or t or hay)[:60]
        desc = info["desc"] or info["text"][:200]
        return SearchCandidate(url=u, title=title, image=None, score=round(sim * 100, 1),
                               source="公开题库", page_url=u, snippet=desc)

    out: list[SearchCandidate] = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        for r in ex.map(work, urls):
            if r is not None:
                out.append(r)
    out.sort(key=lambda c: c.score, reverse=True)
    return out[:top_n]


def search_yuanfudao(query: str, top_n: int = 4) -> list[SearchCandidate]:
    """在小猿搜题检索题干。

    小猿搜题官方网页（yuansouti.com / yuanfudao.com）目前只提供 App 下载介绍，没有公开的网页搜题入口：
    先按「小猿搜题 <题干>」检索其域下页面；没有命中时用同一题干在公开题库找同题（source 标为
    「小猿搜题·公开同题」，并如实保留原页面地址，说明它不是小猿搜题官方页面）。
    """
    q = _compact_query(query)
    if not q:
        return []
    site_accept = lambda u: (("yuanfudao.com" in u) or ("yuansouti.com" in u)) and not re.search(
        r"/(?:common|robots|sitemap)", u)
    links = _collect_links([f"小猿搜题 {q}", f"site:yuanfudao.com {q}", f"site:yuansouti.com {q}"],
                           site_accept, limit=max(6, top_n * 2))
    cands: list[SearchCandidate] = []
    if links:
        def work(item):
            u, t, _e = item
            page = _http_text(u, timeout=7, min_interval=0.4)
            if not page:
                return None
            info = parse_generic_question_page(page)
            if not info["title"] and not info["text"]:
                return None
            hay = " ".join(x for x in (info["title"], info["desc"], info["text"][:300]) if x)
            sim = stem_similarity(query, hay)
            if sim < 0.3:
                return None
            return SearchCandidate(url=u, title=(info["title"] or t or hay)[:60], image=None,
                                   score=round(sim * 100, 1), source="小猿搜题", page_url=u,
                                   snippet=(info["desc"] or info["text"])[:240])

        with ThreadPoolExecutor(max_workers=min(3, len(links))) as ex:
            for r in ex.map(work, links[:max(top_n * 2, 4)]):
                if r is not None:
                    cands.append(r)
        if cands:
            cands.sort(key=lambda c: c.score, reverse=True)
            return cands[:top_n]
    # 小猿搜题无公开网页题目页：用同一题干在公开题库匹配同题
    fb = _public_same_question(query, top_n)
    for c in fb:
        c.source = "小猿搜题·公开同题"
    return fb


def search_question_sources(query: str, sites: tuple[str, ...] | list[str] = ("zuoyebang", "yuanfudao"),
                            top_n: int = 4) -> dict:
    """题干搜题统一入口：返回 {query, sites, zuoyebang: [...], yuanfudao: [...], notes: {...}}。"""
    q = re.sub(r"\s+", " ", (query or "")).strip()
    sites = tuple(sites or ())
    out: dict = {"query": q, "sites": list(sites), "zuoyebang": [], "yuanfudao": [], "notes": {}}
    if len(_stem_compact(q)) < 4:
        out["notes"]["all"] = "题干文字太少，补全题干后再搜题"
        return out
    jobs: dict[str, object] = {}
    if "zuoyebang" in sites:
        jobs["zuoyebang"] = search_zuoyebang
    if "yuanfudao" in sites:
        jobs["yuanfudao"] = search_yuanfudao
    with ThreadPoolExecutor(max_workers=max(1, len(jobs))) as ex:
        futs = {ex.submit(fn, q, top_n): key for key, fn in jobs.items()}
        for f in as_completed(futs):
            key = futs[f]
            try:
                out[key] = f.result()
            except Exception as exc:
                out[key] = []
                out["notes"][key] = f"{'作业帮' if key == 'zuoyebang' else '小猿搜题'}搜索出错：{type(exc).__name__}"
    return out
