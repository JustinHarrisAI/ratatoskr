"""The blog gate: should this post be written?

Wraps the pure decision functions copied from the JHAI blog-gate skill (blog_gate_reference.py).
A candidate comes from outside evidence (keyword suggestions, related keywords, People Also Ask,
Reddit or Quora questions) and carries a search volume. Search Console never sources a candidate.
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from ..crawl import http_get
from ..htmlparse import parse_html
from ..profile import Profile
from . import snowball_en
from .blog_gate_reference import CALIBRATED, OUTSIDE_SOURCES, decide_candidate

FM = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?", re.S)

REASONS = {
    "skip-1 reason=gsc-not-a-source": "No outside evidence. A post candidate must come from keyword suggestions, related keywords, People Also Ask, Reddit or Quora, never from Search Console alone. Pass --source and --volume.",
    "skip-1 reason=volume": "Outside search demand is under 30 searches a month, so a post would not earn its keep.",
    "skip-1 reason=single-stem": "The query is one word once variants are merged; it is too broad to write for.",
    "skip-2": "The query collides with a money term. The owner page for that term should hold this search, not a post.",
    "skip-3 reason=owner-serves": "An owner page already gets impressions for this query. Improve that page instead of writing a post.",
    "skip-3 reason=page-exists": "A page already covers this topic. Refresh it instead of writing a second one.",
    "skip-3": "A page or an earlier post already serves this query.",
    "skip-4": "No money term shares enough words with the query to be this post's parent. A post needs a page to link up to.",
    "skip-5 reason=no-research-intent": "The query shows no research intent (it is not a question and has no comparison or cost words).",
    "skip-5 reason=job-seeker": "The searcher is looking for a job or an income, not a customer's answer.",
    "skip-5": "The query is a place or 'near me' search. Location pages own those, not posts.",
    "skip-6 reason=brand": "The query is about a competitor's brand.",
    "skip-6 reason=person": "The query is about a named person.",
}
REVIEW_TEXT = {
    "regulated": "regulated field: the draft needs a compliance review before it ships",
    "brand-unchecked": "no competitor list in the profile, so the brand check was skipped",
}


def split_front_matter(text: str) -> tuple[dict, str]:
    m = FM.match(text)
    if not m:
        return {}, text
    try:
        meta = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError:
        meta = {}
    return (meta if isinstance(meta, dict) else {}), text[m.end():]


def load_candidate(post: str, timeout: float = 15.0) -> dict:
    """Read a post given as a markdown file, an html file or a URL. Returns meta, title and h1."""
    if re.match(r"https?://", post):
        f = http_get(post, timeout)
        if f.error or f.status != 200:
            raise ValueError(f"could not read {post}: {f.error or f.status}")
        d = parse_html(f.body)
        return {"meta": {}, "title": d.title or "", "h1": (d.h1s or [""])[0], "body": d.main_text}
    p = Path(post)
    if not p.is_file():
        raise ValueError(f"post not found: {post}")
    text = p.read_text(encoding="utf-8")
    if p.suffix.lower() in (".html", ".htm"):
        d = parse_html(text)
        return {"meta": {}, "title": d.title or "", "h1": (d.h1s or [""])[0], "body": d.main_text}
    meta, body = split_front_matter(text)
    h1 = next((ln[2:].strip() for ln in body.splitlines() if ln.startswith("# ")), "")
    return {"meta": meta, "title": str(meta.get("title") or h1), "h1": h1, "body": body}


def _stems(s: str) -> list[str]:
    return snowball_en.stems(s)


def _pages(profile: Profile, existing: str | None) -> tuple[list[dict], list[list[str]]]:
    pages, register = [], []
    for path, terms in sorted(profile.owner_paths().items()):
        pages.append({"url": path, "slug_stems": _stems(path.replace("/", " ").replace("-", " ")),
                      "h1_stems": _stems(" ".join(terms)), "impressions": 0, "is_owner": True})
    if existing:
        for f in sorted(Path(existing).glob("*.md")):
            meta, body = split_front_matter(f.read_text(encoding="utf-8"))
            h1 = next((ln[2:].strip() for ln in body.splitlines() if ln.startswith("# ")), str(meta.get("title") or ""))
            pages.append({"url": "/blog/" + f.stem + "/", "slug_stems": _stems(f.stem.replace("-", " ")),
                          "h1_stems": _stems(h1), "impressions": 0, "is_owner": False})
            if meta.get("query"):
                register.append(_stems(str(meta["query"])))
    return pages, register


def _listify(v) -> list[str]:
    if v is None:
        return []
    if isinstance(v, str):
        return [x.strip().lower() for x in v.split(",") if x.strip()]
    return [str(x).strip().lower() for x in v]


def parse_line(line: str) -> dict:
    m = re.match(r"gate:(.*?) (write parent=(\S+)(?: review=(\S+))?|skip-\d(?: reason=\S+)?|UNVERIFIED: (.*)|defer-\S+)$", line)
    if not m:
        return {"verdict": "unverified", "code": "unreadable", "parent": None, "review": []}
    body = m.group(2)
    if body.startswith("write"):
        return {"verdict": "write", "code": "write", "parent": m.group(3), "review": (m.group(4) or "").split(",") if m.group(4) else []}
    if body.startswith("skip"):
        return {"verdict": "skip", "code": body, "parent": None, "review": []}
    if body.startswith("UNVERIFIED"):
        return {"verdict": "unverified", "code": "unverified", "parent": None, "review": [], "detail": m.group(5)}
    return {"verdict": "skip", "code": body, "parent": None, "review": []}


def run_gate(profile: Profile, post: str, query: str | None = None, volume: int | None = None, sources=None,
             paa_serps: int | None = None, existing: str | None = None) -> dict:
    cand = load_candidate(post)
    meta = cand["meta"]
    q = (query or meta.get("query") or cand["title"] or cand["h1"] or "").strip()
    if not q:
        raise ValueError("no query: pass --query or put `query:` in the post front matter")
    vol = volume if volume is not None else meta.get("volume")
    vol = int(vol) if vol is not None and str(vol).strip() != "" else None
    srcs = [s for s in _listify(sources if sources is not None else meta.get("sources", meta.get("source")))]
    pages, register = _pages(profile, existing)
    qtokens = re.findall(r"[a-z0-9]+", q.lower())
    d = {
        "query": q, "query_stems": _stems(q), "impressions_28d": 0, "dates_with_impr": 0,
        "money_terms": [{"term": t["term"], "stems": _stems(t["term"]), "owner": t["owner_page"], "primary": bool(t.get("primary"))}
                        for t in profile.money_terms],
        "pages": pages, "register_stems": register, "location_tokens": profile.location_tokens(), "query_tokens": qtokens,
        "near_me": "near me" in q.lower(), "used_this_month": 0, "accepted_before": 0, "unverified": None,
        "sources": srcs, "volume": vol, "paa_serps": int(paa_serps if paa_serps is not None else meta.get("paa_serps", 0) or 0),
        "regulated": profile.regulated, "brand_names": profile.competitor_names(), "own_names": [profile.name],
    }
    line = decide_candidate(d, dict(CALIBRATED)).replace("review=R10", "review=regulated").replace("R10,", "regulated,")
    out = parse_line(line)
    key = out["code"]
    reason = REASONS.get(key) or REASONS.get(key.split(" reason=")[0], "")
    if out["verdict"] == "write":
        reason = f"Write it as a post under {out['parent']}, linked up to that owner page."
    elif out["verdict"] == "unverified":
        reason = f"Cannot decide: {out.get('detail', 'input unreadable')}. Pass --volume with the outside search volume."
    out.update({"query": q, "volume": vol, "sources": srcs, "line": line, "reason": reason,
                "review_notes": [REVIEW_TEXT.get(r, r) for r in out["review"]],
                "outside_sources_allowed": sorted(OUTSIDE_SOURCES)})
    return out


def render(res: dict) -> str:
    lines = [f"{res['verdict'].upper()}: {res['query']}", res["reason"]]
    lines += [f"Note: {n}" for n in res["review_notes"]]
    lines.append(f"Decision line: {res['line']}")
    return "\n".join(lines)
