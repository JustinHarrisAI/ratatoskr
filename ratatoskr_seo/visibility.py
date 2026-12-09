"""AI-answer visibility. The free tier always runs; paid sections run only when DataForSEO keys are set."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from . import money
from .audit import AI_CRAWLERS, Ctx, PAGE_CHECKS, blocked_ai_agents, chk_answer_first, jsonld_nodes, node_types, BUSINESS_TYPES, norm_alnum, has_phrase, first_sentence, OWNER_MIN_WORDS
from .crawl import Site
from .profile import Profile

TOOLS = Path(__file__).resolve().parent / "tools"


def _section(title: str, status: str, lines: list[str], data: dict | None = None) -> dict:
    return {"title": title, "status": status, "lines": lines, "data": data or {}}


def free_sections(profile: Profile, site: Site) -> tuple[list[dict], list[dict]]:
    ctx = Ctx(profile, site)
    ok_pages = {p: pg for p, pg in sorted(site.pages.items()) if pg.ok_html}
    out = []
    # 1 crawler access
    blocked = blocked_ai_agents(profile, site.robots_text, site.robots_status)
    keep = set(profile.keep_blocked)
    rows = []
    # an unreachable robots.txt proves nothing either way; never report crawlers as allowed on no evidence
    unknown = not site.robots_status or site.robots_status == 429 or site.robots_status >= 500  # status decides, not the body
    for a in AI_CRAWLERS:
        state = "blocked on purpose (profile)" if a.lower() in keep else (
            "unknown (robots.txt not reached)" if unknown else ("BLOCKED" if a in blocked else "allowed"))
        rows.append(f"{a}: {state}")
    out.append(_section("AI crawler access", "unknown" if unknown else ("ok" if not blocked else "attention"),
                        [f"robots.txt status {site.robots_status or 'unreachable'}."] + rows +
                        (["Run `ratatoskr fix` to propose the robots.txt allow lines as a pull request."] if blocked else []),
                        {"blocked": blocked}))
    # 2 llms.txt
    has = site.llms_status == 200
    out.append(_section("llms.txt", "ok" if has else "attention",
                        ["/llms.txt is present." if has else "/llms.txt is missing. It is a plain text file that lists your most useful pages for AI tools. No major engine promises to read it, so treat it as cheap insurance, not a ranking lever."]))
    # 3 schema coverage
    with_schema, business_home = 0, False
    for p, pg in ok_pages.items():
        types = []
        for raw in pg.doc.jsonld:
            try:
                for n in jsonld_nodes(raw):
                    types += [t.lower() for t in node_types(n)]
            except ValueError:
                pass
        if types:
            with_schema += 1
        if p == "/" and any(t in BUSINESS_TYPES for t in types):
            business_home = True
    n = len(ok_pages) or 1
    out.append(_section("Schema coverage", "ok" if business_home and with_schema / n >= 0.5 else "attention",
                        [f"{with_schema} of {len(ok_pages)} pages carry valid JSON-LD ({round(100 * with_schema / n)} percent).",
                         "The home page declares the business." if business_home else "The home page has no valid LocalBusiness or Organization block."],
                        {"pages_with_schema": with_schema, "pages": len(ok_pages), "business_home": business_home}))
    # 4 answer-first
    owners = [p for p in sorted(ctx.owner) if p in ok_pages]
    passing = [p for p in owners if not chk_answer_first(ctx, p, ok_pages[p])]
    out.append(_section("Answer-first coverage", "ok" if owners and len(passing) == len(owners) else "attention",
                        [f"{len(passing)} of {len(owners)} owner pages open with a direct answer.",
                         *[f"Needs a direct first paragraph: {p}" for p in owners if p not in passing]],
                        {"passing": passing, "owners": owners}))
    # 5 entity consistency
    names: dict = {}
    phones: set = set()
    from .audit import phones_in
    for p, pg in ok_pages.items():
        for raw in pg.doc.jsonld:
            try:
                for nd in jsonld_nodes(raw):
                    if any(t.lower() in BUSINESS_TYPES for t in node_types(nd)) and nd.get("name"):
                        names.setdefault(str(nd["name"]), []).append(p)
            except ValueError:
                pass
        phones.update(phones_in(pg.doc.full_text))
        if pg.doc.title and " | " in pg.doc.title:
            names.setdefault(pg.doc.title.rsplit(" | ", 1)[1].strip(), []).append(p)
    want = norm_alnum(profile.name)
    wrong = sorted(n for n in names if norm_alnum(n) != want)
    want_phones = set(profile.phones())
    odd = sorted(phones - want_phones) if want_phones else []
    out.append(_section("Entity consistency", "ok" if not wrong and not odd else "attention",
                        [f"Business name variants seen: {', '.join(sorted(names)) or 'none'}.",
                         f"Phone numbers on the site that are not in the profile: {', '.join(odd) or 'none'}.",
                         *[f"Name differs from the profile: {w}" for w in wrong]],
                        {"names": sorted(names), "unexpected_phones": odd}))
    # 6 per term readiness
    scores = []
    for t in sorted(profile.money_terms, key=lambda x: (x["term"], x["owner_page"])):
        pg = ok_pages.get(t["owner_page"])
        s, parts = 0, []
        if pg is not None and not pg.noindex:
            s += 20
            d = pg.doc
            for slot, hit in (("title", has_phrase(d.title or "", t["term"])), ("H1", any(has_phrase(h, t["term"]) for h in d.h1s)),
                              ("first sentence", has_phrase(first_sentence(d.lede), t["term"]))):
                s += 10 if hit else 0
                if not hit:
                    parts.append(f"term missing from {slot}")
            if not chk_answer_first(ctx, t["owner_page"], pg):
                s += 20
            else:
                parts.append("no direct first paragraph")
            if d.jsonld and (t["owner_page"] != "/" or business_home):
                s += 10
            else:
                parts.append("no JSON-LD")
            if d.main_words >= OWNER_MIN_WORDS:
                s += 10
            else:
                parts.append("thin body copy")
        else:
            parts.append("owner page missing or noindex")
        if not blocked:
            s += 10
        else:
            parts.append("AI crawlers blocked")
        scores.append({"term": t["term"], "owner_page": t["owner_page"], "score": s, "gaps": parts})
    out.append(_section("Answer readiness by money term (0 to 100)", "ok" if all(x["score"] >= 80 for x in scores) else "attention",
                        [f"{x['term']}: {x['score']}" + (f" ({'; '.join(x['gaps'])})" if x["gaps"] else "") for x in scores],
                        {"terms": scores}))
    return out, scores


def _run(cmd: list[str], env: dict) -> tuple[int, str]:
    r = subprocess.run(cmd, capture_output=True, text=True, env=env)
    return r.returncode, (r.stdout + r.stderr)


def keywords_table(profile: Profile) -> str:
    rows = ["| Term | Owner | Priority |", "|---|---|---|"]
    for t in sorted(profile.money_terms, key=lambda x: (x["term"], x["owner_page"])):
        rows.append(f"| {t['term']} | `{t['owner_page']}` | Primary |")
    return "\n".join(rows) + "\n"


def paid_sections(profile: Profile, out_dir: Path, runs: int = 1, cap=None, floor=None, env=None, run_tool=None, balance_fn=None) -> list[dict]:
    env = dict(env if env is not None else os.environ)
    title = "AI answer citations (paid: needs DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD)"
    est = money.estimate_rival_map(len(profile.money_terms), runs)
    pf = money.preflight(est, cap, floor, env, balance_fn)
    if not money.keys_present(env):
        return [_section(title, "needs-key", [money.NEEDS_KEY_TEXT, f"Estimated cost with keys: about ${est:.2f} for {len(profile.money_terms)} terms x {money.ENGINES} engines x {runs} run(s)."]),
                _section("Citation hunt (paid: same keys)", "needs-key", ["Runs after the AI answer citations section. " + money.NEEDS_KEY_TEXT])]
    if not pf.ok:
        return [_section(title, "refused", [pf.line()]), _section("Citation hunt (paid: same keys)", "refused", ["Skipped because the citation pull was refused."])]
    ai = out_dir / "ai"
    ai.mkdir(parents=True, exist_ok=True)
    kw = ai / "keywords.md"
    kw.write_text(keywords_table(profile), encoding="utf-8")
    c, f = money.cap_floor(cap, floor, env)
    runner = run_tool or _run
    base = [sys.executable, str(TOOLS / "ai_rival_map.py"), "--keywords", str(kw), "--domain", profile.domain, "--name", profile.name,
            "--out", str(ai), "--all", "--runs", str(runs), "--cap", f"{c:.2f}", "--floor", f"{f:.2f}"]
    code, log = runner(base, env)
    rm = ai / "rival-map.json"
    if code != 0 or not rm.exists():
        return [_section(title, "error", [pf.line(), f"ai_rival_map exited {code}: {log.strip()[-300:]}"]), _section("Citation hunt (paid: same keys)", "skipped", ["No rival map to read."])]
    rep = json.loads(rm.read_text())
    ok = [r for r in rep["rows"] if "error" not in r]
    lines = [pf.line(), f"{len(ok)} of {len(rep['rows'])} answers read; your domain is cited in {sum(1 for r in ok if r['cited_own'])} and your name appears in {sum(1 for r in ok if r['named'])}.",
             "Rivals cited most: " + (", ".join(f"{x['host']} ({x['hits']})" for x in rep["rivals"][:8]) or "none found")]
    sections = [_section(title, "ok", lines, {"ledger": rep.get("ledger")})]
    hunt = [sys.executable, str(TOOLS / "citation_hunter.py"), "--map", str(rm), "--domain", profile.domain, "--name", profile.name,
            "--out", str(ai), "--cap", f"{c:.2f}", "--floor", f"{f:.2f}"]
    if profile.gsc_property and env.get("GSC_SERVICE_ACCOUNT_JSON"):
        hunt += ["--gsc-property", profile.gsc_property]
    code, log = runner(hunt, env)
    ch = ai / "citation-hunt.json"
    if code != 0 or not ch.exists():
        sections.append(_section("Citation hunt (paid: same keys)", "error", [f"citation_hunter exited {code}: {log.strip()[-300:]}"]))
    else:
        d = json.loads(ch.read_text())
        ls = []
        for t in sorted(d["terms"], key=lambda x: x["term"]):
            tg = t.get("target")
            ls.append(f"{t['term']}: " + (f"displace {tg['url']} (score {tg['score']})" if tg else "no rival cited"))
        sections.append(_section("Citation hunt (paid: same keys)", "ok", ls))
    return sections


def render_markdown(profile: Profile, sections: list[dict]) -> str:
    L = [f"# AI visibility: {profile.name} ({profile.domain})", ""]
    free = [s for s in sections if "paid" not in s["title"]]
    paid = [s for s in sections if "paid" in s["title"]]
    L += ["## Free checks (always run)", ""]
    for s in free:
        L += [f"### {s['title']}", ""] + [f"- {x}" for x in s["lines"]] + [""]
    L += ["## Paid checks (run only when DataForSEO keys are set)", ""]
    for s in paid:
        L += [f"### {s['title']}", "", f"Status: {s['status']}", ""] + [f"- {x}" for x in s["lines"]] + [""]
    return "\n".join(L)


def run_visibility(profile: Profile, site: Site, out_dir: Path, runs: int = 1, cap=None, floor=None, env=None,
                   run_tool=None, balance_fn=None) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    sections, scores = free_sections(profile, site)
    sections += paid_sections(profile, out_dir, runs, cap, floor, env, run_tool, balance_fn)
    md = render_markdown(profile, sections)
    (out_dir / "visibility.md").write_text(md, encoding="utf-8")
    (out_dir / "visibility.json").write_text(json.dumps({"domain": profile.domain, "sections": sections}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return {"sections": sections, "markdown": md, "scores": scores}
