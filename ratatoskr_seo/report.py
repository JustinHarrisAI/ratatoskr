"""Markdown and JSON rendering for audit reports. Output is sorted so equal input gives equal output."""
from __future__ import annotations

import json
from pathlib import Path

from . import __version__
from .audit import FIXABLE, SEV_RANK, Finding
from .crawl import Site
from .profile import Profile

SITEWIDE_PREFIXES = ("/robots.txt", "/sitemap", "/llms.txt")


def group_of(profile: Profile, term, url: str):
    owner = profile.owner_paths()
    if term:
        return ("term", term)
    if url in owner:
        return ("term", owner[url][0])
    if url.startswith(SITEWIDE_PREFIXES):
        return ("site", "Site-wide")
    return ("page", url)


def group_key(profile: Profile, f: Finding):
    return group_of(profile, f.term, f.url)


def page_summary(site: Site) -> list[dict]:
    out = []
    for path in sorted(site.pages):
        pg = site.pages[path]
        d = pg.doc
        out.append({
            "path": path, "status": pg.status, "redirects": len(pg.chain),
            "title": d.title if d and not pg.chain else None,
            "meta_description": d.description if d and not pg.chain else None,
            "h1_count": len([h for h in d.h1s if h]) if d and not pg.chain else 0,
            "canonical": d.canonical if d and not pg.chain else None,
            "noindex": bool(pg.noindex) if not pg.chain else False,
            "words": d.main_words if d and not pg.chain else 0,
        })
    return out


def build_report(profile: Profile, site: Site, findings: list[Finding]) -> dict:
    sev = {"high": 0, "medium": 0, "low": 0}
    for f in findings:
        sev[f.severity] += 1
    terms = []
    for t in sorted(profile.money_terms, key=lambda x: (x["term"], x["owner_page"])):
        n = [f for f in findings if group_key(profile, f) == ("term", t["term"])]
        terms.append({"term": t["term"], "owner_page": t["owner_page"], "findings": len(n)})
    fixable = [f for f in findings if f.fix]
    checks: dict = {}
    for f in findings:
        checks[f.check] = checks.get(f.check, 0) + 1
    top = sorted(checks.items(), key=lambda kv: (-kv[1], kv[0]))[:1]
    summary = {
        "domain": profile.domain, "pages_crawled": len(site.pages), "sitemap_urls": len(site.sitemap_paths),
        "findings": len(findings), "severity": sev,
        "money_terms_with_findings": sum(1 for t in terms if t["findings"]), "money_terms": len(terms),
        "fixable_findings": len(fixable),
        "fix_kinds": sorted({k for f in fixable for k in f.fix}),
        "top_check": {"check": top[0][0], "count": top[0][1]} if top else None,
        "skipped_by_robots": sorted(site.skipped_by_robots),
    }
    return {
        "tool": "ratatoskr-seo", "version": __version__, "summary": summary, "money_terms": terms,
        "findings": [f.to_dict() for f in findings], "pages": page_summary(site),
        "checks_run": sorted(set(FIXABLE) | {
            "http-status", "redirect-chain", "broken-internal-link", "sitemap-url-not-200", "orphan-page", "owner-page-missing",
            "noindex-money-page", "money-term-missing", "answer-first-missing", "jsonld-missing-business", "jsonld-invalid",
            "nap-mismatch", "mixed-content", "thin-content", "claim-banned-phrase", "disclaimer-missing", "cannibalization"}),
    }


def summary_lines(rep: dict) -> list[str]:
    s = rep["summary"]
    sv = s["severity"]
    lines = [
        f"Crawled {s['pages_crawled']} pages of {s['domain']} ({s['sitemap_urls']} URLs in the sitemap).",
        f"{s['findings']} findings: {sv['high']} high, {sv['medium']} medium, {sv['low']} low.",
        f"{s['money_terms_with_findings']} of {s['money_terms']} money terms have an issue on their owner page or a rival page.",
        (f"{s['fixable_findings']} findings have a safe fix ({', '.join(s['fix_kinds'])}); run `ratatoskr fix` to preview the diffs."
         if s["fixable_findings"] else "No finding has a safe automatic fix."),
        (f"Biggest pattern: {s['top_check']['check']} on {s['top_check']['count']} item(s)." if s["top_check"] else "Nothing to fix. Re-run after the next site change."),
    ]
    return lines


def _line(f: dict) -> list[str]:
    out = [f"- [{f['severity']}] {f['check']} {f['url']}: {f['message']}"]
    if f["evidence"]:
        out.append("  - Evidence: " + "; ".join(f["evidence"]))
    out.append("  - Fix: " + (", ".join(f["fix"]) if f["fix"] else "needs a person (editorial or structural)"))
    return out


def render_markdown(profile: Profile, rep: dict) -> str:
    L = [f"# Ratatoskr audit: {profile.name} ({profile.domain})", "", "## Summary", ""]
    L += [f"{i + 1}. {x}" for i, x in enumerate(summary_lines(rep))]
    fs = rep["findings"]

    def key(f):
        return (SEV_RANK[f["severity"]], f["check"], f["url"], f["message"])

    L += ["", "## Findings by money term", ""]
    for t in rep["money_terms"]:
        L += [f"### {t['term']} (owner page {t['owner_page']})", ""]
        mine = sorted((f for f in fs if group_of(profile, f["term"], f["url"]) == ("term", t["term"])), key=key)
        if not mine:
            L += ["No findings.", ""]
        for f in mine:
            L += _line(f)
        L.append("")
    site_f = sorted((f for f in fs if group_of(profile, f["term"], f["url"])[0] == "site"), key=key)
    if site_f:
        L += ["## Site-wide", ""]
        for f in site_f:
            L += _line(f)
        L.append("")
    others: dict = {}
    for f in fs:
        g = group_of(profile, f["term"], f["url"])
        if g[0] == "page":
            others.setdefault(g[1], []).append(f)
    if others:
        L += ["## Other pages", ""]
        for url in sorted(others):
            L += [f"### {url}", ""]
            for f in sorted(others[url], key=key):
                L += _line(f)
            L.append("")
    L += ["## How to read this", "",
          "Each finding names its check, the page, the evidence and the fix kind. Fix kinds listed above can be proposed as a pull request with `ratatoskr fix`.",
          "Findings marked 'needs a person' are editorial or structural: Ratatoskr will not rewrite body copy or move pages on its own.", ""]
    return "\n".join(L)


def write_report(profile: Profile, rep: dict, out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    md, js = out_dir / "report.md", out_dir / "report.json"
    md.write_text(render_markdown(profile, rep), encoding="utf-8")
    js.write_text(json.dumps(rep, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return md, js
