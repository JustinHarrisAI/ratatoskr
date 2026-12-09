"""Small, reversible text edits on HTML source. Each function returns the new text or raises EditError."""
from __future__ import annotations

import html
import json
import re


class EditError(Exception):
    pass


def _indent_of(text: str, pos: int) -> str:
    start = text.rfind("\n", 0, pos) + 1
    m = re.match(r"[ \t]*", text[start:])
    return m.group(0) if m else ""


def _insert_after(text: str, m: re.Match, snippet: str) -> str:
    ind = _indent_of(text, m.start())
    return text[:m.end()] + "\n" + ind + snippet + text[m.end():]


def _insert_before(text: str, m: re.Match, snippet: str) -> str:
    ind = _indent_of(text, m.start())
    line_start = text.rfind("\n", 0, m.start()) + 1
    if text[line_start:m.start()].strip() == "":
        return text[:line_start] + ind + snippet + "\n" + text[line_start:]
    return text[:m.start()] + snippet + text[m.start():]


HEAD_OPEN = re.compile(r"<head\b[^>]*>", re.I)
HEAD_CLOSE = re.compile(r"</head\s*>", re.I)
TITLE = re.compile(r"<title\b[^>]*>.*?</title\s*>", re.I | re.S)
META_DESC = re.compile(r"<meta\b(?=[^>]*\bname\s*=\s*[\"']description[\"'])[^>]*>", re.I)
CANON = re.compile(r"<link\b(?=[^>]*\brel\s*=\s*[\"']canonical[\"'])[^>]*>", re.I)
VIEWPORT = re.compile(r"<meta\b(?=[^>]*\bname\s*=\s*[\"']viewport[\"'])[^>]*>", re.I)
H1 = re.compile(r"<h1\b[^>]*>(.*?)</h1\s*>", re.I | re.S)
IMG = re.compile(r"<img\b[^>]*>", re.I)
LD = re.compile(r"<script\b[^>]*type\s*=\s*[\"']application/ld\+json[\"'][^>]*>(.*?)</script\s*>", re.I | re.S)
MAIN_OPEN = re.compile(r"<main\b[^>]*>", re.I)
BODY_OPEN = re.compile(r"<body\b[^>]*>", re.I)


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def set_title(text: str, new: str) -> str:
    tag = f"<title>{esc(new)}</title>"
    m = TITLE.search(text)
    if m:
        return text[:m.start()] + tag + text[m.end():]
    h = HEAD_OPEN.search(text)
    if not h:
        raise EditError("no <head> to put a title in")
    return _insert_after(text, h, tag)


def set_meta_description(text: str, new: str) -> str:
    tag = f'<meta name="description" content="{esc(new)}">'
    m = META_DESC.search(text)
    if m:
        return text[:m.start()] + tag + text[m.end():]
    t = TITLE.search(text)
    if t:
        return _insert_after(text, t, tag)
    h = HEAD_OPEN.search(text)
    if not h:
        raise EditError("no <head> to put a description in")
    return _insert_after(text, h, tag)


def set_canonical(text: str, href: str) -> str:
    tag = f'<link rel="canonical" href="{esc(href)}">'
    m = CANON.search(text)
    if m:
        return text[:m.start()] + tag + text[m.end():]
    c = HEAD_CLOSE.search(text)
    if not c:
        raise EditError("no </head> to put a canonical in")
    return _insert_before(text, c, tag)


def add_viewport(text: str) -> str:
    if VIEWPORT.search(text):
        raise EditError("viewport already present")
    h = HEAD_OPEN.search(text)
    if not h:
        raise EditError("no <head> to put a viewport in")
    return _insert_after(text, h, '<meta name="viewport" content="width=device-width, initial-scale=1">')


def insert_h1(text: str, new: str) -> str:
    tag = f"<h1>{esc(new)}</h1>"
    m = MAIN_OPEN.search(text) or BODY_OPEN.search(text)
    if not m:
        raise EditError("no <main> or <body> to put an H1 in")
    return _insert_after(text, m, tag)


def replace_single_h1(text: str, new: str) -> str:
    found = list(H1.finditer(text))
    if len(found) != 1:
        raise EditError("expected exactly one H1")
    m = found[0]
    if "<" in m.group(1):
        raise EditError("the H1 holds markup; edit it by hand")
    whole = m.group(0)
    start = whole.index(">") + 1
    end = whole.lower().rindex("</h1")
    return text[:m.start()] + whole[:start] + esc(new) + whole[end:] + text[m.end():]


def demote_extra_h1(text: str) -> str:
    seen = [0]

    def sub(m: re.Match) -> str:
        seen[0] += 1
        if seen[0] == 1:
            return m.group(0)
        w = m.group(0)
        w = re.sub(r"^<h1", "<h2", w, flags=re.I)
        return re.sub(r"</h1(\s*)>$", r"</h2\1>", w, flags=re.I)

    new = H1.sub(sub, text)
    if new == text:
        raise EditError("only one H1 found")
    return new


def add_alts(text: str, alt_for) -> str:
    """alt_for(src) -> alt text. Adds alt to every <img> that has no alt attribute."""
    def sub(m: re.Match) -> str:
        tag = m.group(0)
        if re.search(r"\balt\s*=", tag, re.I):
            return tag
        src = re.search(r"\bsrc\s*=\s*[\"']([^\"']*)[\"']", tag, re.I)
        alt = alt_for(src.group(1) if src else "")
        end = "/>" if tag.rstrip().endswith("/>") else ">"
        body = tag.rstrip()[: -len(end)].rstrip()
        return f'{body} alt="{esc(alt)}"{" /" if end == "/>" else ""}>'

    new = IMG.sub(sub, text)
    if new == text:
        raise EditError("no image without alt found")
    return new


def jsonld_script(obj: dict) -> str:
    return '<script type="application/ld+json">\n' + json.dumps(obj, indent=2, ensure_ascii=False) + "\n</script>"


def insert_jsonld(text: str, obj: dict) -> str:
    c = HEAD_CLOSE.search(text)
    if not c:
        raise EditError("no </head> to put JSON-LD in")
    return _insert_before(text, c, jsonld_script(obj))


def replace_jsonld_block(text: str, index: int, obj: dict) -> str:
    blocks = list(LD.finditer(text))
    if index >= len(blocks):
        raise EditError("JSON-LD block not found")
    m = blocks[index]
    return text[:m.start()] + jsonld_script(obj) + text[m.end():]
