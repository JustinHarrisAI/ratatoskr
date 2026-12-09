"""Deterministic on-site checks. Every check has an id, a severity, evidence and a fix kind."""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

from .crawl import Page, Site
from .profile import Profile

# One list, easy to update: AI crawlers that decide whether answer engines can read the site.
AI_CRAWLERS = [
    "GPTBot", "OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "ClaudeBot", "Claude-SearchBot",
    "Google-Extended", "GoogleOther", "Google-CloudVertexBot",
]
# Search crawlers: blocking these removes pages from search and from the AI answers built on it. Google's AI
# Overviews and AI Mode use Googlebot; Google-Extended only controls Gemini training and grounding (Google's
# crawler docs, read 2026-12-08: developers.google.com/crawling/docs/crawlers-fetchers/google-common-crawlers).
SEARCH_CRAWLERS = ["Googlebot", "Bingbot"]
# Model-training crawlers: blocking them is the owner's choice and does not remove the site from AI search answers.
TRAINING_CRAWLERS = {"GPTBot", "ClaudeBot", "Google-Extended", "Google-CloudVertexBot"}
NON_LOCAL = {"organization", "corporation", "ngo", "educationalorganization"}
BUSINESS_TYPES = {
    "organization", "localbusiness", "dentist", "physician", "medicalbusiness", "medicalclinic", "plumber",
    "homeandconstructionbusiness", "generalcontractor", "electrician", "hvacbusiness", "locksmith",
    "roofingcontractor", "housepainter", "movingcompany", "legalservice", "attorney", "accountingservice",
    "financialservice", "insuranceagency", "realestateagent", "autorepair", "automotivebusiness", "restaurant",
    "foodestablishment", "store", "healthandbeautybusiness", "beautysalon", "hairsalon", "daycare", "gym",
    "sportsactivitylocation", "professionalservice", "veterinarycare", "corporation", "ngo", "educationalorganization",
}
STOP = {"in", "the", "a", "an", "for", "and", "of", "at", "near", "me", "to", "on", "with", "your", "our"}
FLUFF = re.compile(
    r"^(welcome\b|at\s+\w+(\s+\w+){0,3},\s*we\b|are you (looking|searching|tired|worried)|looking for\b|have you ever\b|"
    r"in today's\b|when it comes to\b|if you('re| are) (looking|searching))", re.I)
PHONE = re.compile(r"(?<!\d)\(?(\d{3})\)?[\s.\-]?(\d{3})[\s.\-]?(\d{4})(?!\d)")
UTILITY = re.compile(r"/(contact|thank|privacy|terms|login|cart|404|search)", re.I)
SEV_RANK = {"high": 0, "medium": 1, "low": 2}
TITLE_MAX = 60
OWNER_MIN_WORDS = 120
OTHER_MIN_WORDS = 50

FIXABLE = {
    "title-missing": ["title"], "title-too-long": ["title"], "title-duplicate": ["title"],
    "meta-description-missing": ["meta-description"], "meta-description-duplicate": ["meta-description"],
    "h1-missing": ["h1"], "h1-multiple": ["h1"],
    "canonical-missing": ["canonical"], "canonical-mismatch": ["canonical"],
    "image-alt-missing": ["alt-text"],
    "jsonld-missing-business": ["jsonld"], "jsonld-invalid": ["jsonld"],
    "robots-ai-crawlers-blocked": ["robots-ai-allow"], "viewport-missing": ["viewport"],
}


@dataclass
class Finding:
    check: str
    severity: str
    url: str
    message: str
    evidence: list = field(default_factory=list)
    fix: list = field(default_factory=list)
    term: str | None = None
    data: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


# ---------- text helpers ----------

LOCAL_TYPES = BUSINESS_TYPES - NON_LOCAL


def _tok(w: str) -> str:
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def tokens(text: str) -> list[str]:
    return [_tok(w) for w in re.findall(r"[a-z0-9]+", (text or "").lower())]


def has_phrase(text: str, term: str) -> bool:
    t, p = tokens(text), tokens(term)
    return bool(p) and any(t[i:i + len(p)] == p for i in range(len(t) - len(p) + 1))


def first_sentence(text: str | None) -> str:
    if not text:
        return ""
    m = re.match(r"(.+?[.!?])(\s|$)", text.strip())
    return m.group(1) if m else text.strip()


def title_case(s: str) -> str:
    small = {"in", "of", "and", "the", "for", "a", "an", "at", "to", "near"}
    out = []
    for i, w in enumerate(s.split()):
        out.append(w if (i and w.lower() in small) else w[:1].upper() + w[1:])
    return " ".join(out)


def phones_in(text: str) -> list[str]:
    return sorted({m.group(1) + m.group(2) + m.group(3) for m in PHONE.finditer(text or "")})


def norm_alnum(s: str) -> str:
    return "".join(re.findall(r"[a-z0-9]+", (s or "").lower()))


def banned_hits(profile: Profile, text: str) -> list[str]:
    hits = []
    for phrase in profile.banned_claims:
        if re.search(r"(?<![A-Za-z0-9])" + re.escape(phrase.strip()) + r"(?![A-Za-z0-9])", text or "", re.I):
            hits.append(phrase)
    return sorted(set(hits))


def jsonld_nodes(raw: str):
    """Yield every node in one JSON-LD block. Raises ValueError on bad JSON."""
    data = json.loads(raw)
    stack = [data]
    while stack:
        n = stack.pop()
        if isinstance(n, list):
            stack.extend(n)
        elif isinstance(n, dict):
            if "@graph" in n:
                stack.append(n["@graph"])
            yield n


def node_types(n: dict) -> list[str]:
    t = n.get("@type", [])
    return [x for x in ([t] if isinstance(t, str) else t) if isinstance(x, str)]


class Ctx:
    def __init__(self, profile: Profile, site: Site):
        self.profile = profile
        self.site = site
        self.owner = profile.owner_paths()

    def terms_for(self, path: str) -> list[str]:
        return self.owner.get(path, [])

    def is_owner(self, path: str) -> bool:
        return path in self.owner

    def core(self, text: str) -> list[str]:
        """Tokens of a title or heading with the brand segment, stop words and place names removed."""
        segs = re.split(r"\s+[|\u2013\u2014:-]\s+|\s*\|\s*", text or "")
        brand = norm_alnum(self.profile.name)
        keep = [s for s in segs if norm_alnum(s) != brand and brand not in norm_alnum(s)] or segs
        loc = set(self.profile.location_words())
        return [t for t in tokens(" ".join(keep)) if t not in STOP and t not in loc]


# ---------- page level checks: fn(ctx, path, page) -> [Finding] ----------

def chk_title(ctx, path, page):
    d, out = page.doc, []
    if not d.title:
        out.append(Finding("title-missing", "high", path, "The page has no title tag or it is empty.", fix=["title"]))
    elif len(d.title) > TITLE_MAX:
        out.append(Finding("title-too-long", "low", path, f"The title is {len(d.title)} characters; search results cut it near {TITLE_MAX}.",
                           [f"title: {d.title}"], ["title"]))
    return out


def chk_meta(ctx, path, page):
    if not page.doc.description:
        return [Finding("meta-description-missing", "medium", path, "The page has no meta description.", fix=["meta-description"])]
    return []


def chk_h1(ctx, path, page):
    h = [x for x in page.doc.h1s if x]
    if not h:
        return [Finding("h1-missing", "high", path, "The page has no H1.", fix=["h1"])]
    if len(h) > 1:
        return [Finding("h1-multiple", "medium", path, f"The page has {len(h)} H1 tags.", [f"h1: {x}" for x in h], ["h1"])]
    return []


def chk_canonical(ctx, path, page):
    d = page.doc
    if not d.canonical:
        return [Finding("canonical-missing", "medium", path, "The page has no canonical link.", fix=["canonical"])]
    u = urlparse(urljoin(ctx.profile.canonical_url(path), d.canonical))
    own = ctx.site.hosts | {ctx.profile.domain, "www." + ctx.profile.domain}
    if u.netloc.lower() not in own or u.path != path.split("?")[0]:
        return [Finding("canonical-mismatch", "high", path, "The canonical link points somewhere else.",
                        [f"canonical: {d.canonical}", f"expected path: {path}"], ["canonical"])]
    return []


def chk_snippet(ctx, path, page):
    why = page.doc.snippet_blocked
    if not why or page.noindex:
        return []
    owner = ctx.is_owner(path)
    terms = ctx.terms_for(path)
    return [Finding("snippet-blocked", "high" if owner else "medium", path,
                    "A snippet control hides this page's text, so Google cannot quote it in results, AI Overviews or AI Mode.",
                    why, term=terms[0] if terms else None)]


def chk_noindex_money(ctx, path, page):
    if ctx.is_owner(path) and page.noindex:
        terms = ", ".join(ctx.terms_for(path))
        return [Finding("noindex-money-page", "high", path, f"The owner page for {terms} is set to noindex, so it cannot rank.",
                        ["robots meta or X-Robots-Tag contains noindex"], term=ctx.terms_for(path)[0])]
    return []


def chk_money_term(ctx, path, page):
    out = []
    if not ctx.is_owner(path):
        return out
    d = page.doc
    for term in ctx.terms_for(path):
        missing = []
        if not has_phrase(d.title or "", term):
            missing.append("title")
        if not any(has_phrase(h, term) for h in d.h1s):
            missing.append("h1")
        if not has_phrase(first_sentence(d.lede), term):
            missing.append("first-sentence")
        if missing:
            fix = [k for k in ("title", "h1") if k in missing]
            out.append(Finding("money-term-missing", "high", path, f"'{term}' is missing from the {', '.join(missing)}.",
                               [f"title: {d.title or '(none)'}", f"h1: {(d.h1s or ['(none)'])[0]}", f"first sentence: {first_sentence(d.lede) or '(none)'}"],
                               fix, term, {"missing": missing}))
    return out


def chk_answer_first(ctx, path, page):
    if not ctx.is_owner(path):
        return []
    lede = page.doc.lede
    s = first_sentence(lede)
    n = len(s.split())
    why = None
    if not lede:
        why = "no body paragraph found after the H1"
    elif FLUFF.search(lede):
        why = "the first paragraph opens with filler, not an answer"
    elif s.endswith("?"):
        why = "the first sentence is a question, not an answer"
    elif n < 8:
        why = f"the first sentence is only {n} words"
    if why:
        return [Finding("answer-first-missing", "medium", path, f"Answer engines lift the first paragraph; {why}.",
                        [f"first paragraph: {(lede or '(none)')[:140]}"], term=ctx.terms_for(path)[0])]
    return []


def chk_alt(ctx, path, page):
    bad = sorted(i["src"] for i in page.doc.imgs if i["alt"] is None and not i["decorative"])
    if bad:
        return [Finding("image-alt-missing", "medium", path, f"{len(bad)} image(s) have no alt attribute.", [f"img: {s}" for s in bad], ["alt-text"])]
    return []


def chk_jsonld(ctx, path, page):
    d, out = page.doc, []
    valid_types, invalid = [], []
    for i, raw in enumerate(d.jsonld):
        try:
            for n in jsonld_nodes(raw):
                valid_types += [t.lower() for t in node_types(n)]
        except ValueError as e:
            invalid.append((i, str(e)[:80]))
    for i, err in invalid:
        out.append(Finding("jsonld-invalid", "medium", path, "A JSON-LD block does not parse.", [f"block {i + 1}: {err}"], ["jsonld"], data={"block": i}))
    for raw in d.jsonld:
        try:
            nodes = list(jsonld_nodes(raw))
        except ValueError:
            continue
        for n in nodes:
            if not any(t.lower() in LOCAL_TYPES for t in node_types(n)):  # publisher or brand Organizations are fine thin
                continue
            gone = [k for k in ("name", "address") if not n.get(k)]  # required for LocalBusiness rich results
            if gone:
                rec = [] if n.get("telephone") else ["recommended and absent: telephone"]
                out.append(Finding("jsonld-business-incomplete", "medium", path,
                                   "A local business JSON-LD block lacks " + " and ".join(gone) + ", which Google requires for "
                                   "LocalBusiness rich results. This is a validity fix; studies found no citation lift from schema alone.",
                                   [f"type: {', '.join(node_types(n))}", f"missing: {', '.join(gone)}"] + rec))
    if path == "/" and not invalid and not any(t in BUSINESS_TYPES for t in valid_types):
        out.append(Finding("jsonld-missing-business", "medium", path, "The home page has no LocalBusiness or Organization JSON-LD.",
                           [f"types found: {', '.join(sorted(set(valid_types))) or 'none'}"], ["jsonld"]))
    return out


def chk_nap(ctx, path, page):
    p = ctx.profile
    want_phones, want_streets = set(p.phones()), set(p.streets())
    d, bad = page.doc, []
    found = set(phones_in(d.full_text))
    for ln in d.links:
        if ln["href"].lower().startswith("tel:"):
            digits = re.sub(r"\D", "", ln["href"])
            if len(digits) >= 10:
                found.add(digits[-10:])
    for raw in d.jsonld:
        try:
            for n in jsonld_nodes(raw):
                tel = re.sub(r"\D", "", str(n.get("telephone", "")))
                if len(tel) >= 10:
                    found.add(tel[-10:])
                addr = n.get("address")
                if isinstance(addr, dict) and addr.get("streetAddress") and want_streets:
                    if norm_alnum(addr["streetAddress"]) not in want_streets:
                        bad.append(f"JSON-LD street: {addr['streetAddress']}")
                if any(t.lower() in BUSINESS_TYPES for t in node_types(n)) and n.get("name") \
                        and norm_alnum(n["name"]) != norm_alnum(p.name):
                    bad.append(f"JSON-LD name: {n['name']}")
        except ValueError:
            continue
    if want_phones:
        for ph in sorted(found - want_phones):
            bad.append(f"phone on page: {ph[:3]}-{ph[3:6]}-{ph[6:]}")
    if bad:
        return [Finding("nap-mismatch", "high", path, "Name, address or phone on this page does not match the site profile.",
                        sorted(set(bad)) + [f"profile phones: {', '.join(sorted(want_phones)) or 'none'}"])]
    return []


def chk_mixed(ctx, path, page):
    d = page.doc
    if not (d.canonical or "").startswith("https://"):
        return []
    bad = sorted(f"{t}: {u}" for t, u in d.subresources if u.lower().startswith("http://"))
    if bad:
        return [Finding("mixed-content", "medium", path, f"{len(bad)} resource(s) load over http on an https page.", bad)]
    return []


def chk_viewport(ctx, path, page):
    if not page.doc.viewport:
        return [Finding("viewport-missing", "medium", path, "The page has no viewport meta tag, so phones render it zoomed out.", fix=["viewport"])]
    return []


def chk_thin(ctx, path, page):
    d = page.doc
    if page.noindex or UTILITY.search(path):
        return []
    owner = ctx.is_owner(path)
    floor = OWNER_MIN_WORDS if owner else OTHER_MIN_WORDS
    if d.main_words < floor:
        return [Finding("thin-content", "medium" if owner else "low", path, f"The page has {d.main_words} words of body copy; the floor is {floor}.",
                        term=ctx.terms_for(path)[0] if owner else None)]
    return []


def chk_claims(ctx, path, page):
    d, out = page.doc, []
    text = " ".join([d.title or "", d.description or "", d.main_text])
    hits = banned_hits(ctx.profile, text)
    if hits:
        out.append(Finding("claim-banned-phrase", "high", path, "The page uses a claim the profile bans.", [f"phrase: {h}" for h in hits]))
    norm_text = norm_alnum(d.full_text)
    for rule in ctx.profile.required_disclaimers:
        scope = rule.get("applies_to") or ["money"]
        applies = any((s == "money" and ctx.is_owner(path)) or (s != "money" and path.startswith(s)) for s in scope)
        if applies and norm_alnum(rule["text"]) not in norm_text:
            out.append(Finding("disclaimer-missing", "high", path, "A required disclaimer is missing from this page.", [f"required: {rule['text']}"]))
    return out


def chk_cannibal(ctx, path, page):
    """The page's title and H1 both reduce to a money term that another page owns."""
    out = []
    if ctx.is_owner(path):
        return out
    d = page.doc
    tcore, hcore = sorted(set(ctx.core(d.title or ""))), [sorted(set(ctx.core(h))) for h in d.h1s]
    for owner, terms in sorted(ctx.owner.items()):
        for term in terms:
            tt = sorted(set(tokens(term)))
            if tcore == tt and any(h == tt for h in hcore):
                out.append(Finding("cannibalization", "high", path, f"This page competes with {owner} for '{term}'.",
                                   [f"title: {d.title}", f"h1: {d.h1s[0] if d.h1s else ''}", f"owner page: {owner}"], term=term))
    return out


PAGE_CHECKS = [chk_title, chk_meta, chk_h1, chk_canonical, chk_noindex_money, chk_snippet, chk_money_term, chk_answer_first,
               chk_alt, chk_jsonld, chk_nap, chk_mixed, chk_viewport, chk_thin, chk_claims, chk_cannibal]


# ---------- duplicate checks (need other pages) ----------

def _dups(values: dict, check: str, label: str, fix: str, indexable: set) -> list[Finding]:
    groups: dict = {}
    for p, v in values.items():
        if p in indexable and v:
            groups.setdefault(re.sub(r"\s+", " ", v.strip().lower()), []).append(p)
    out = []
    for key, paths in sorted(groups.items()):
        if len(paths) > 1:
            for p in sorted(paths):
                others = [x for x in sorted(paths) if x != p]
                out.append(Finding(check, "medium", p, f"The {label} is shared with {len(others)} other page(s).",
                                   [f"{label}: {values[p]}"] + [f"also on: {x}" for x in others], [fix]))
    return out


def chk_duplicates(ctx: Ctx, only_path: str | None = None) -> list[Finding]:
    ok = {p for p, pg in ctx.site.pages.items() if pg.ok_html}
    idx = {p for p in ok if not ctx.site.pages[p].noindex}
    titles, descs = ctx.site.titles(), ctx.site.descriptions()
    idx |= {p for p in titles if p not in ctx.site.pages}
    out = _dups(titles, "title-duplicate", "title", "title", idx) + _dups(descs, "meta-description-duplicate", "meta description", "meta-description", idx)
    return [f for f in out if only_path is None or f.url == only_path]


# ---------- robots ----------

def blocked_ai_agents(profile: Profile, robots_text: str | None, status: int) -> list[str]:
    if robots_text is None and status not in (401, 403):
        return []
    rp = RobotFileParser()
    if robots_text is None:
        rp.disallow_all = True
    else:
        rp.parse(robots_text.splitlines())
    rp.modified()
    probe = ["/"] + sorted(profile.owner_paths())
    keep = set(profile.keep_blocked)
    out = []
    for a in AI_CRAWLERS:
        if a.lower() in keep:
            continue
        if any(not rp.can_fetch(a, p) for p in probe):
            out.append(a)
    return out


def blocked_search_paths(profile: Profile, robots_text: str | None) -> list[str]:
    if not robots_text:
        return []
    rp = RobotFileParser()
    rp.parse(robots_text.splitlines())
    rp.modified()
    keep = set(profile.keep_blocked)
    return [f"{a} cannot fetch {p}" for a in SEARCH_CRAWLERS if a.lower() not in keep
            for p in ["/"] + sorted(profile.owner_paths()) if not rp.can_fetch(a, p)]


def chk_robots(ctx: Ctx) -> list[Finding]:
    s = ctx.site
    out = []
    srch = blocked_search_paths(ctx.profile, s.robots_text)
    if srch:
        out.append(Finding("robots-search-crawler-blocked", "high", "/robots.txt",
                           "robots.txt keeps a search crawler off money pages, which removes them from search and from the AI answers built on it.",
                           srch))
    bad = blocked_ai_agents(ctx.profile, s.robots_text, s.robots_status)
    if bad:
        answer = [a for a in bad if a not in TRAINING_CRAWLERS]
        if answer:  # search and answer bots: blocking them keeps the site out of AI answers
            out.append(Finding("robots-ai-crawlers-blocked", "high", "/robots.txt",
                               f"robots.txt blocks {len(answer)} AI search crawler(s), so answer engines cannot read the site.",
                               [f"blocked: {a}" for a in bad], ["robots-ai-allow"]))
        else:  # model-training bots only: a business choice, so it is reported, not ranked as a defect
            out.append(Finding("robots-ai-crawlers-blocked", "low", "/robots.txt",
                               f"robots.txt blocks {len(bad)} AI training crawler(s). That keeps your pages out of model training; "
                               "AI search answers are unaffected. Allow them only if you want that.",
                               [f"blocked: {a}" for a in bad], ["robots-ai-allow"]))
    return out


# ---------- site level checks ----------

def chk_site(ctx: Ctx) -> list[Finding]:
    s, out = ctx.site, []
    inbound: dict = {}
    for src, tgt, _t, _c in s.edges:
        if src == tgt:
            continue
        inbound.setdefault(tgt, set()).add(src)
        pg = s.pages.get(tgt)
        if pg is not None and pg.final_path and pg.final_path != tgt and pg.final_path != src:
            inbound.setdefault(pg.final_path, set()).add(src)
    for path in sorted(s.pages):
        pg = s.pages[path]
        if pg.status >= 400 or (pg.status == 0):
            out.append(Finding("http-status", "high", path, f"The URL answers {pg.status or 'with an error'}.", [pg.error] if pg.error else []))
        if len(pg.chain) >= 2:
            out.append(Finding("redirect-chain", "medium", path, f"The URL redirects {len(pg.chain)} times before it reaches a page.",
                               [f"{p} -> {st}" for p, st in pg.chain] + [f"final: {pg.final_path}"]))
    for src, tgt, text, _c in s.edges:
        pg = s.pages.get(tgt)
        if pg is not None and (pg.status >= 400 or pg.status == 0) and src in s.pages:
            out.append(Finding("broken-internal-link", "high", src, f"A link to {tgt} leads to a broken page.",
                               [f"target: {tgt}", f"status: {pg.status or 'error'}", f"anchor: {text or '(none)'}"]))
    for path in s.sitemap_paths:
        pg = s.pages.get(path)
        if pg is not None and (pg.status != 200 or pg.chain):
            out.append(Finding("sitemap-url-not-200", "medium", path, "A sitemap URL does not answer 200.",
                               [f"status: {pg.status}"] + ([f"redirects to: {pg.final_path}"] if pg.chain else [])))
    for path in s.sitemap_paths:
        pg = s.pages.get(path)
        if pg is not None and pg.ok_html and path != "/" and not inbound.get(path):
            out.append(Finding("orphan-page", "medium", path, "The page is in the sitemap but no other page links to it."))
    for owner, terms in sorted(ctx.owner.items()):
        pg = s.pages.get(owner)
        if pg is None or not (pg.ok_html or pg.chain and pg.status == 200):
            out.append(Finding("owner-page-missing", "high", owner, f"The owner page for {', '.join(terms)} does not load.",
                               [f"status: {pg.status if pg else 'not crawled'}"], term=terms[0]))
    out += chk_duplicates(ctx)
    out += chk_robots(ctx)
    return out


def run_audit(profile: Profile, site: Site) -> list[Finding]:
    ctx = Ctx(profile, site)
    out: list[Finding] = []
    for path in sorted(site.pages):
        pg = site.pages[path]
        if pg.ok_html:
            for fn in PAGE_CHECKS:
                out += fn(ctx, path, pg)
    out += chk_site(ctx)
    return sort_findings(dedupe(out))


def dedupe(fs: list[Finding]) -> list[Finding]:
    seen, out = set(), []
    for f in fs:
        k = (f.check, f.url, f.message, tuple(f.evidence))
        if k not in seen:
            seen.add(k)
            out.append(f)
    return out


def sort_findings(fs: list[Finding]) -> list[Finding]:
    return sorted(fs, key=lambda f: (SEV_RANK[f.severity], f.check, f.url, f.term or "", f.message, f.evidence))


def check_page_html(profile: Profile, path: str, html_text: str, titles: dict | None = None, descs: dict | None = None) -> list[Finding]:
    """Re-run every page level check on one page's source. Used to prove a fix worked."""
    from .htmlparse import parse_html

    pg = Page(path=path, status=200, final_path=path, html=html_text, doc=parse_html(html_text))
    site = Site(profile=profile, hosts=profile.internal_hosts(), crawled=False)
    site.pages[path] = pg
    site.known_titles = dict(titles or {})
    site.known_descriptions = dict(descs or {})
    ctx = Ctx(profile, site)
    out: list[Finding] = []
    for fn in PAGE_CHECKS:
        out += fn(ctx, path, pg)
    out += chk_duplicates(ctx, only_path=path)
    return out
