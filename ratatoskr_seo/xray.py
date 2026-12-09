"""AI X-ray: does AI name this business? Wraps tools/prospect_xray.py (paid). Free fallback: home page term discovery."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

from . import money
from .crawl import http_get
from .htmlparse import parse_html

TOOLS = Path(__file__).resolve().parent / "tools"
STOP = set("a an the and or of to in for on with by at from your our we us home about contact services service welcome call book now get free learn more blog menu".split())


def candidate_phrases(text: str, brand: set) -> list[str]:
    words = re.findall(r"[a-z0-9']+", text.lower())
    out = []
    for n in (3, 2):
        for i in range(len(words) - n + 1):
            ph = words[i:i + n]
            if ph[0] in STOP or ph[-1] in STOP or any(w in brand for w in ph):
                continue
            out.append(" ".join(ph))
    return out


def discover_terms(domain: str, name: str, base_url: str | None = None, max_terms: int = 4, fetch=None) -> tuple[list[str], str]:
    """Free: read the home page title, H1, H2s and nav, and keep the phrases that repeat or sit in headings."""
    url = (base_url or f"https://{domain}").rstrip("/") + "/"
    f = (fetch or http_get)(url, 15.0)
    if f.error or f.status != 200:
        return [], f"could not read the home page ({f.error or f.status})"
    d = parse_html(f.body)
    brand = set(re.findall(r"[a-z0-9]+", (name or "").lower())) | {domain.split(".")[0]}
    heads = [d.title or ""] + d.h1s + d.h2s + [ln["text"] for ln in d.links if ln["chrome"]]
    score: dict = {}
    for rank, text in enumerate(heads):
        for ph in candidate_phrases(re.sub(r"\s+[|\-:]\s+.*$", "", text), brand):
            score[ph] = score.get(ph, 0) + (3 if rank < 3 else 1)
    body = candidate_phrases(d.main_text, brand)
    for ph in body:
        if ph in score:
            score[ph] += 1
    ranked = sorted(score.items(), key=lambda kv: (-kv[1], -len(kv[0]), kv[0]))
    picked: list[str] = []
    for ph, _ in ranked:
        if not any(ph in p or p in ph for p in picked):
            picked.append(ph)
        if len(picked) >= max_terms:
            break
    return picked, "home page headings and navigation"


def run_xray(domain: str, name: str = "", terms: list[str] | None = None, max_terms: int = 4, base_url: str | None = None,
             cap=None, floor=None, out_dir: Path | None = None, env=None, run_tool=None, balance_fn=None, fetch=None,
             profile_terms: list[str] | None = None) -> dict:
    env = dict(env if env is not None else os.environ)
    source = "given"
    if not terms:
        terms, source = discover_terms(domain, name, base_url, max_terms, fetch)
        if not terms and profile_terms:
            terms, source = profile_terms[:max_terms], "profile money terms"
    terms = (terms or [])[:5]
    est = money.estimate_xray(len(terms)) if terms else money.estimate_xray(max_terms)
    res: dict = {"domain": domain, "terms": terms, "terms_source": source, "estimate": est, "paid": False, "lines": []}
    res["lines"].append(f"Terms ({source}): {', '.join(terms) or 'none found'}.")
    if not money.keys_present(env):
        res["status"] = "needs-key"
        res["lines"] += ["Section: AI answers for these terms. " + money.NEEDS_KEY_TEXT,
                         f"It would ask Google AI Mode and Perplexity about each term and read Google's top 10. Estimated cost: about ${est:.2f} for {len(terms) or max_terms} term(s)."]
        return res
    pf = money.preflight(est, cap, floor, env, balance_fn)
    res["lines"].append(pf.line())
    if not pf.ok:
        res["status"] = "refused"
        return res
    if not terms:
        res["status"] = "no-terms"
        res["lines"].append("No terms to ask about. Pass --terms.")
        return res
    out = Path(out_dir or "ratatoskr-out/xray")
    out.mkdir(parents=True, exist_ok=True)
    c, f = money.cap_floor(cap, floor, env)
    cmd = [sys.executable, str(TOOLS / "prospect_xray.py"), "--domain", domain, "--name", name, "--terms", ",".join(terms),
           "--out", str(out), "--max-terms", str(len(terms)), "--cap", f"{c:.2f}", "--floor", f"{f:.2f}", "--no-labs"]
    if run_tool:
        code, log = run_tool(cmd, env)
    else:
        r = subprocess.run(cmd, capture_output=True, text=True, env=env)
        code, log = r.returncode, r.stdout + r.stderr
    xj = out / "xray.json"
    if code != 0 or not xj.exists():
        res["status"] = "error"
        res["lines"].append(f"prospect_xray exited {code}: {log.strip()[-300:]}")
        return res
    rep = json.loads(xj.read_text())
    res.update({"status": "ok", "paid": True, "headline": rep.get("headline"), "report": str(out / "xray.html")})
    res["lines"] += [rep.get("headline", ""), f"Report: {out / 'xray.html'}"]
    return res


def render(res: dict) -> str:
    return "\n".join([f"# AI X-ray: {res['domain']}", ""] + [f"- {x}" for x in res["lines"] if x]) + "\n"
