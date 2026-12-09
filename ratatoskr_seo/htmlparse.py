"""Small stdlib HTML reader that pulls out what the audit checks need."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from html.parser import HTMLParser

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
SKIP_TEXT = {"script", "style", "noscript", "template", "svg"}
CHROME = {"nav", "footer", "aside", "header"}
HERO_WORDS = ("hero", "banner")
SKIP_P_CLASSES = {"eyebrow", "subhead", "tagline", "breadcrumb", "disclaimer", "kicker", "lead-in"}


@dataclass
class Doc:
    lang: str | None = None
    title: str | None = None
    meta: dict = field(default_factory=dict)
    robots_meta: list = field(default_factory=list)
    nosnippet_share: float = 0.0  # share of the main text inside data-nosnippet elements
    canonical: str | None = None
    viewport: bool = False
    h1s: list = field(default_factory=list)
    h2s: list = field(default_factory=list)
    imgs: list = field(default_factory=list)
    links: list = field(default_factory=list)
    jsonld: list = field(default_factory=list)
    subresources: list = field(default_factory=list)
    lede: str | None = None
    main_text: str = ""
    full_text: str = ""

    @property
    def description(self) -> str | None:
        return self.meta.get("description")

    @property
    def main_words(self) -> int:
        return len(re.findall(r"[A-Za-z0-9']+", self.main_text))

    @property
    def snippet_blocked(self) -> list[str]:
        """Controls that keep most of the page's text out of Google snippets, AI Overviews and AI Mode."""
        why = [f"robots meta: {t}" for t in self.robots_meta if t == "nosnippet" or t.replace(" ", "") == "max-snippet:0"]
        if self.nosnippet_share >= 0.5:
            why.append(f"data-nosnippet covers {self.nosnippet_share:.0%} of the main text")
        return why

    @property
    def noindex(self) -> bool:
        return any("noindex" in t or t == "none" for t in self.robots_meta)


def clean(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


NOSNIP = "\x00nosnippet"  # marker kept in the open-tag stack for elements with data-nosnippet


class _Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.doc = Doc()
        self.stack: list[tuple[str, set]] = []
        self.cap: dict[str, list] = {}
        self.seen_h1 = False
        self.in_main_tag = False
        self.has_main = False
        self.body_text: list[str] = []
        self.main_text: list[str] = []
        self.ns_main: list[str] = []
        self.ns_body: list[str] = []
        self.all_text: list[str] = []
        self.p_buf: list[str] | None = None
        self.p_ok = False
        self.lede_set = False
        self.lede_fallback: str | None = None
        self.link_stack: list[dict] = []

    # helpers
    def _ancestors(self) -> set:
        return {t for t, _ in self.stack}

    def _classes(self) -> set:
        out: set = set()
        for _, c in self.stack:
            out |= c
        return out

    def _in_chrome(self) -> bool:
        return bool(self._ancestors() & CHROME)

    def _in_skip(self) -> bool:
        return bool(self._ancestors() & SKIP_TEXT)

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v if v is not None else "") for k, v in attrs}
        classes = set(a.get("class", "").lower().split())
        if "data-nosnippet" in a:
            classes = classes | {NOSNIP}
        if tag == "html":
            self.doc.lang = a.get("lang")
        elif tag == "meta":
            name = a.get("name", "").lower()
            if name == "robots" or name == "googlebot":
                self.doc.robots_meta += [t.strip().lower() for t in a.get("content", "").split(",") if t.strip()]
            elif name == "viewport":
                self.doc.viewport = True
                self.doc.meta.setdefault("viewport", a.get("content", ""))
            elif name and "content" in a:
                self.doc.meta.setdefault(name, clean(a["content"]))
        elif tag == "link":
            rel = a.get("rel", "").lower().split()
            if "canonical" in rel and self.doc.canonical is None:
                self.doc.canonical = a.get("href", "").strip()
            if "stylesheet" in rel and a.get("href"):
                self.doc.subresources.append(("link", a["href"]))
        elif tag == "img":
            self.doc.imgs.append({
                "src": a.get("src", ""),
                "alt": a.get("alt"),
                "decorative": a.get("role", "").lower() in ("presentation", "none") or a.get("aria-hidden", "").lower() == "true",
            })
            if a.get("src"):
                self.doc.subresources.append(("img", a["src"]))
        elif tag in ("script", "iframe", "source", "video", "audio", "embed") and a.get("src"):
            self.doc.subresources.append((tag, a["src"]))
        if tag == "script" and a.get("type", "").lower() == "application/ld+json":
            self.cap["jsonld"] = []
        if tag == "main":
            self.has_main = True
        if tag in VOID:
            return
        self.stack.append((tag, classes))
        if tag == "title":
            self.cap["title"] = []
        elif tag in ("h1", "h2"):
            self.cap[tag] = []
            if tag == "h1":
                self.seen_h1 = True
        elif tag == "a":
            self.link_stack.append({"href": a.get("href", ""), "text": [], "chrome": self._in_chrome()})
        elif tag == "p":
            self.p_buf = []
            allc = self._classes()
            bad_class = any(any(w in c for w in HERO_WORDS) for c in allc) or bool(classes & SKIP_P_CLASSES)
            self.p_ok = not bad_class and not (self._ancestors() & {"nav", "footer", "aside"})

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        idx = None
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                idx = i
                break
        if idx is None:
            return
        if tag == "title" and "title" in self.cap:
            self.doc.title = clean("".join(self.cap.pop("title")))
        elif tag in ("h1", "h2") and tag in self.cap:
            text = clean("".join(self.cap.pop(tag)))
            (self.doc.h1s if tag == "h1" else self.doc.h2s).append(text)
        elif tag == "script" and "jsonld" in self.cap:
            self.doc.jsonld.append("".join(self.cap.pop("jsonld")))
        elif tag == "a" and self.link_stack:
            ln = self.link_stack.pop()
            self.doc.links.append({"href": ln["href"], "text": clean("".join(ln["text"])), "chrome": ln["chrome"]})
        elif tag == "p" and self.p_buf is not None:
            text = clean("".join(self.p_buf))
            if self.p_ok and len(text.split()) >= 5:
                if self.seen_h1 and not self.lede_set:
                    self.doc.lede = text
                    self.lede_set = True
                elif self.lede_fallback is None and (self.has_main and "main" in self._ancestors() or not self.has_main):
                    self.lede_fallback = text
            self.p_buf = None
        del self.stack[idx:]

    def handle_data(self, data):
        if "jsonld" in self.cap:
            self.cap["jsonld"].append(data)
            return
        if self._in_skip():
            return
        for k in ("title", "h1", "h2"):
            if k in self.cap:
                self.cap[k].append(data)
        if self.link_stack:
            self.link_stack[-1]["text"].append(data)
        if self.p_buf is not None:
            self.p_buf.append(data)
        self.all_text.append(data)
        anc = self._ancestors()
        if "title" in anc or "head" in anc:
            return
        if not (anc & {"nav", "footer", "aside", "header"}):
            ns = NOSNIP in self._classes()
            self.body_text.append(data)
            if ns:
                self.ns_body.append(data)
            if "main" in anc:
                self.main_text.append(data)
                if ns:
                    self.ns_main.append(data)

    def result(self) -> Doc:
        d = self.doc
        if d.lede is None:
            d.lede = self.lede_fallback
        d.main_text = clean(" ".join(self.main_text if self.has_main else self.body_text))
        d.full_text = clean(" ".join(self.all_text))
        ns = clean(" ".join(self.ns_main if self.has_main else self.ns_body))
        words = lambda s: len(re.findall(r"[A-Za-z0-9']+", s))  # noqa: E731
        d.nosnippet_share = round(words(ns) / words(d.main_text), 3) if words(d.main_text) else 0.0
        return d


def parse_html(text: str) -> Doc:
    p = _Parser()
    p.feed(text)
    p.close()
    return p.result()
