"""识别后「重新排版」：把 OCR 的断行/碎片文本整理成通顺、可直接阅读与打印的题面。

针对整页识别常见问题：
- 一行被拆成多行、填空括号被手写/擦除打断（如 "先向" + "）方向行" + "驶到（公园）..."）；
- 半角/全角标点混用、题号格式不统一（"3.把..." / "3、把..."）；
- 多个小问 "（1）（2）（3）" 挤在同一行；
- 行尾残留句点、"、" 等碎片；
- 选择题选项另起一行平分整行，放不下时一个选项一行（format_choices）。
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_CJK = r"\u4e00-\u9fff"
_CJK_RE = re.compile(f"[{_CJK}]")
_SENT_END = "。？！?!；;：:"
_FILL_CUE = set("向到在往从为是至于给用叫称填写答")
_FILL_OPEN = "（("
_FILL_CLOSE = "）)"

_SUB_HEAD_RE = re.compile(r"^\s*[（(]\s*\d{1,2}\s*[)）]")
_BIG_HEAD_RE = re.compile(r"^\s*[一二三四五六七八九十]{1,3}\s*[、.．]")
_NUM_HEAD_RE = re.compile(r"^\s*(?:第\s*)?\d{1,3}\s*(?:[.、．)）]|\s*题\b)")
_LEAD_NUM_RE = re.compile(r"^\s*(?:第\s*)?\d{1,3}\s*(?:[.、．)）]|\s*题\s*[.、．:：]?)\s*")


@dataclass
class ReflowOptions:
    join_lines: bool = True        # 合并 OCR 断行
    normalize_punct: bool = True   # 规范标点/括号
    sub_newline: bool = True       # 小问（1）（2）另起一行
    fix_blank: bool = True         # 补全被打断的填空括号
    unify_number: bool = True      # 统一题号格式为 "N. "
    keep_number: bool = True       # 保留/补上题号前缀
    choice_layout: bool = True     # 选择题选项另起一行，平分整行 / 放不下则一选项一行

    @classmethod
    def from_dict(cls, d: dict | None) -> "ReflowOptions":
        d = d or {}
        o = cls()
        for k in ("join_lines", "normalize_punct", "sub_newline", "fix_blank",
                  "unify_number", "keep_number", "choice_layout"):
            if k in d:
                setattr(o, k, bool(d[k]))
        return o


def _is_cjk(ch: str) -> bool:
    return bool(ch) and bool(_CJK_RE.match(ch))


def _ends_sentence(line: str) -> bool:
    return bool(line) and line[-1] in _SENT_END


def _ends_blank_close(line: str) -> bool:
    """行尾是填空右括号/计分括号（如 "（　　）"、"（15分）"），下一行多为印刷续行或新小问。"""
    return bool(re.search(r"[（(][^（）()]{0,8}[)）]$", line or ""))


def _is_new_item(line: str) -> bool:
    """该行是否应以新段落开始（小问号 / 大题号 / 题号 / 大题标题）。"""
    return bool(_SUB_HEAD_RE.match(line) or _NUM_HEAD_RE.match(line) or _BIG_HEAD_RE.match(line))


def _clean_spaces(line: str) -> str:
    s = line.replace("\u3000", " ").replace("\xa0", " ").strip()
    # 汉字之间多余的空格去掉（OCR 常在字间插空格）
    s = re.sub(f"(?<=[{_CJK}，。；：、？！（）【】《》])\\s+(?=[{_CJK}，。；：、？！（）【】《》])", "", s)
    s = re.sub(r"[ \t]{2,}", " ", s)
    return s


def _to_fullwidth_punct(s: str) -> str:
    # 半角 , ; : ? ! 紧邻汉字时转全角（不动小数点/时间/比例）
    s = re.sub(f"(?<=[{_CJK}）)])\\s*,\\s*(?=[{_CJK}（(])", "，", s)
    s = re.sub(f"(?<=[{_CJK}）)])\\s*;", "；", s)
    s = re.sub(f"(?<=[{_CJK}）)])\\s*:", "：", s)
    s = re.sub(f"(?<=[{_CJK}）)])\\s*\\?", "？", s)
    s = re.sub(f"(?<=[{_CJK}）)])\\s*!", "！", s)
    s = re.sub(r"，\s*", "，", s)
    s = s.replace("。。", "。").replace("，，", "，")
    # OCR 常把全角括号识别成直角引号
    s = s.replace("「", "（").replace("」", "）").replace("『", "（").replace("』", "）")
    # 括号内有汉字/数字时统一全角括号（不含 (1) 这类小问号由 sub_newline 处理）
    s = re.sub(f"\\(\\s*([{_CJK}][^()（）]{{0,30}}?)\\s*\\)", r"（\1）", s)
    # "（3.分）" / "(3.分)" 这类 OCR 多点的写法
    s = re.sub(r"[（(]\s*(\d{1,2})\s*[.．]\s*分\s*[）)]", r"（\1分）", s)
    s = re.sub(r"[（(]\s*(\d{1,2})\s*分\s*[.．]\s*[）)]", r"（\1分）", s)
    s = re.sub(r"[（(]\s*(\d{1,2})\s*分\s*[）)]", r"（\1分）", s)
    return s


def _normalize_number(text: str, number: str, opts: ReflowOptions) -> str:
    if not opts.keep_number:
        return text
    body = text
    if opts.unify_number:
        body = _LEAD_NUM_RE.sub("", body, count=1).lstrip()
    if number:
        return f"{number}. {body}".rstrip()
    return body


_OPTION_LINE_RE = re.compile(r"^\s*([A-F])\s*[.．、:：)）]\s*(\S.*)$")
_OPTION_MARK_RE = re.compile(r"(?:^|(?<=[\s，。；：、）(【]))([A-F])\s*[.．、:：)）]\s*(?=\S)")


def _text_units(s: str) -> int:
    """按半角宽度估算文本占位：ASCII 计 1，汉字/全角计 2。"""
    return sum(1 if ord(ch) < 128 else 2 for ch in (s or ""))


def format_choices(text: str, line_units: int = 44) -> str:
    """选择题选项排版：选项另起一行平分整行；一行放不下则一个选项一行。

    line_units 为一行可用宽度（半角字符计 1、全角/汉字计 2）。
    仅识别从 A 开始连续出现的选项（A/B/C…），非选择题保持原样；幂等。
    """
    s = (text or "").replace("\r\n", "\n").strip()
    if not s:
        return ""
    lines = [ln.strip() for ln in s.split("\n") if ln.strip()]
    if not lines:
        return ""
    line_units = max(16, int(line_units))

    # 末尾若已是一个选项一行，先合并回同行按当前可用宽度重新排版
    tail_letters: list[str] = []
    k = len(lines) - 1
    while k >= 0:
        m = _OPTION_LINE_RE.match(lines[k])
        if not m:
            break
        tail_letters.append(m.group(1))
        k -= 1
    tail_letters.reverse()
    if len(tail_letters) >= 2 and tail_letters == [chr(ord("A") + i) for i in range(len(tail_letters))]:
        stem_lines = lines[:k]
        merged = (stem_lines[-1] + " " if stem_lines else "") + " ".join(lines[k:])
        lines = (stem_lines[:-1] if stem_lines else []) + [merged]

    last = lines[-1]
    marks = list(_OPTION_MARK_RE.finditer(last))
    seq = []
    for i, m in enumerate(marks):
        if m.group(1) != "A":
            continue
        cand = [m]
        for j in range(i + 1, len(marks)):
            if marks[j].group(1) == chr(ord(cand[-1].group(1)) + 1):
                cand.append(marks[j])
            else:
                break
        if len(cand) >= 2:
            seq = cand
            break
    if not seq:
        return s

    stem = last[:seq[0].start()].strip()
    opts: list[str] = []
    for idx, m in enumerate(seq):
        end = seq[idx + 1].start() if idx + 1 < len(seq) else len(last)
        content = last[m.end():end].strip(" \t,，;；")
        if not content or _text_units(content) > 120:
            return s
        opts.append(f"{m.group(1)}.{content}")

    widths = [_text_units(o) for o in opts]
    gaps = len(opts) - 1
    body = lines[:-1] + ([stem] if stem else [])
    if sum(widths) + 2 * gaps <= line_units:
        extra = line_units - sum(widths)
        base = max(2, extra // gaps)
        rem = max(0, extra - base * gaps)
        opt_line = opts[0]
        for i in range(gaps):
            opt_line += " " * (base + (1 if i < rem else 0)) + opts[i + 1]
        return "\n".join(body + [opt_line])
    return "\n".join(body + opts)


def reflow_text(text: str, number: str = "", opts: ReflowOptions | None = None) -> str:
    """把一道题的 OCR 文本重新排版为通顺的题面文本（保留公式/符号原样）。"""
    opts = opts or ReflowOptions()
    if not text:
        return ""

    raw_lines = []
    for ln in str(text).replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        s = _clean_spaces(ln)
        if s:
            raw_lines.append(s)
    if not raw_lines:
        return ""

    # 1) 合并断行 + 补全被打断的括号
    lines: list[str] = []

    def _dedup_overlap(prev: str, rest: str) -> str:
        """拼接处 OCR 重复识别的 1~3 个字（如 "行驶" + "行驶到"）去重。"""
        for k in range(min(3, len(prev), len(rest)), 0, -1):
            if prev.endswith(rest[:k]):
                return rest[k:]
        return rest

    if opts.join_lines:
        for s in raw_lines:
            if not lines:
                lines.append(s)
                continue
            prev = lines[-1]
            if s[0] in _FILL_CLOSE:
                # 行首右括号：多为填空答案被擦除后、印刷后半句换行
                rest = s[1:].lstrip()
                if rest[:1] in ("，", ","):
                    rest = rest[1:].lstrip()
                elif rest[:1] == "。":
                    rest = rest[1:].lstrip() if rest[1:2] not in ("。", "") else rest[1:]
                rest = _dedup_overlap(prev, rest)
                if opts.fix_blank and prev[-1] in _FILL_CUE:
                    lines[-1] = prev + "（　　）" + rest          # "先向" + "）方向行" → "先向（　　）方向行"
                elif opts.fix_blank and prev[-1] in _FILL_OPEN:
                    lines[-1] = prev + "　　）" + rest            # "（" + "）方向行" → "（　　）方向行"
                elif prev[-1] in ")）":
                    lines[-1] = prev + rest                      # 上一行已以括号收尾，不重复补 "）"
                else:
                    lines[-1] = prev + "）" + rest               # "（东" + "）行驶到" → "（东）行驶到"
                continue
            if _is_new_item(s) or _BIG_HEAD_RE.match(s):
                lines.append(s)
                continue
            if opts.fix_blank and s and _is_cjk(s[0]) and prev[-1] in _FILL_OPEN:
                lines[-1] = prev + "　　）" + s                   # "行驶到（" + "最后向…" → "行驶到（　　）最后向…"
                continue
            if opts.fix_blank and s and _is_cjk(s[0]) and prev[-1] in _FILL_CUE:
                lines[-1] = prev + "（　　）" + _dedup_overlap(prev, s)
                continue
            if _ends_sentence(prev):
                lines.append(s)
                continue
            # 上一行以括号收尾：若下一行不是新小问/新题号，则视为续行（如 "…（　　）" + "方向行"）
            # 上一行与下一行是同句断行 → 直接拼接（英文数字之间补空格）
            rest = _dedup_overlap(prev, s)
            if (prev[-1].isascii() and prev[-1].isalnum()) and rest[:1].isascii() and rest[:1].isalnum():
                lines[-1] = prev + " " + rest
            else:
                lines[-1] = prev + rest
    else:
        lines = raw_lines[:]

    # 行尾孤立的 "、" "，" 清理（多为填空/手写擦除残留）
    lines = [re.sub(r"[、，,]+$", "。", l) if re.search("。", l) else l for l in lines]
    out = "\n".join(lines)

    # 补全"空括号被识别丢半边"：左括号后直接是标点或行尾 → 补成 "（　　）"
    if opts.fix_blank:
        out = re.sub(r"[（(](?=[ \t]*(?:[，。；、,.;：:）)]|$))", "（　　）", out, flags=re.M)
        out = re.sub(r"[（(]　　）(?=[）)])", "（　　）", out)

    # 2) 小问另起一行
    if opts.sub_newline:
        out = re.sub(r"(?<!^)[ \t]*[（(]\s*(\d{1,2})\s*[)）]\s*", lambda m: "\n（%s）" % m.group(1), out)
        # 题号前缀后的第一个小问不应顶掉题号行：把 "1. \n（1）" 合并为 "1. \n（1）" 保留（无影响）
        out = out.replace("\n\n", "\n")

    # 3) 标点规范化（逐行）
    if opts.normalize_punct:
        fixed = []
        for ln in out.split("\n"):
            ln = _to_fullwidth_punct(ln)
            # 括号前的提示字后若紧跟空格+文字（漏了左括号）不动，避免误改
            fixed.append(ln.strip())
        out = "\n".join(fixed)

    # 4) 题号统一
    if opts.keep_number:
        body_lines = out.split("\n")
        # 去掉正文首行里可能重复的裸题号（如 "3. 3. xxx"）
        if body_lines:
            first = body_lines[0]
            if number and re.match(rf"^\s*{re.escape(str(number))}\s*[.、．]\s*{re.escape(str(number))}\s*[.、．]", first):
                first = _LEAD_NUM_RE.sub("", first, count=1).lstrip()
            if opts.unify_number:
                first = _LEAD_NUM_RE.sub("", first, count=1).lstrip()
            body_lines[0] = f"{number}. {first}".rstrip() if (number and first) else (first if not number else f"{number}.")
            out = "\n".join(body_lines)
    out = re.sub(r"\n{3,}", "\n\n", out).strip()
    if opts.choice_layout:
        out = format_choices(out, line_units=44)
    return out


def reflow_blocks(blocks: list[dict], opts: ReflowOptions | None = None) -> list[dict]:
    """批量重新排版（用于整本/整页电子文本导出）。"""
    out = []
    for b in blocks:
        nb = dict(b)
        nb["text"] = reflow_text(str(b.get("text", "")), str(b.get("number", "") or ""), opts)
        out.append(nb)
    return out
