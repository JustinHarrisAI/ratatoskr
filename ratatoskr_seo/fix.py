"""Turn audit findings into safe fix proposals.

Rules this module keeps:
  * only mechanical, reversible edits (title, meta description, H1, alt text, canonical, JSON-LD, viewport, robots.txt AI allow lines)
  * every proposal is a unified diff against a local checkout; nothing is pushed or deployed
  * every proposal is re-checked by running the audit checks on the patched file
  * claim_rules are enforced on every piece of text written
  * `--open-pr` only ever pushes a new branch and opens a pull request
"""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from . import htmledit as he
from .audit import FIXABLE, PAGE_CHECKS, banned_hits, blocked_ai_agents, check_page_html, first_sentence, title_case, tokens
from .htmlparse import parse_html
from .profile import Profile

ASSET_DIRS = ("public", "dist", "build", "_site", "site", "docs", "static", "out", "src")
DEFAULT_BRANCHES = {"main", "master", "trunk", "develop", "production", "prod", "live", "release"}


class Skip(Exception):
    pass


@dataclass
class Fix:
    id: str
    kind: str
    check: str
    url: str
    file: str | None
    status: str  # proposed | rejected | blocked | skipped
    summary: str
    reason: str = ""
    recheck: dict | None = None
    diff_file: str | None = None
    may_merge_alone: bool = False

    def to_dict(self) -> dict:
        return dict(self.__dict__)


# ---------- locating files ----------

def locate_file(repo: Path, path: str) -> Path | None:
    rel = path.split("?")[0].lstrip("/")
    roots = [repo] + [repo / d for d in ASSET_DIRS if (repo / d).is_dir()]
    for root in roots:
        cands = []
        if rel == "" or path.endswith("/"):
            cands += [root / rel / "index.html", root / rel / "index.md", root / rel / "_index.md"]
            if rel:
                cands += [root / (rel.rstrip("/") + ".html"), root / (rel.rstrip("/") + ".md")]
        else:
            cands += [root / rel, root / (rel + ".html"), root / rel / "index.html", root / (rel + ".md")]
        for c in cands:
            if c.is_file():
                return c
    return None


# ---------- text builders ----------

def humanize(s: str) -> str:
    base = re.sub(r"\.[A-Za-z0-9]+$", "", s.rstrip("/").split("/")[-1])
    words = re.sub(r"[-_]+", " ", base).strip()
    words = re.sub(r"\b\d{3,}\b", "", words).strip()
    return words


def _trim_words(s: str, limit: int) -> str:
    if len(s) <= limit:
        return s
    cut = s[:limit].rsplit(" ", 1)[0]
    return cut.rstrip(" ,:;-|")


def build_title(profile: Profile, url: str, doc, existing: str | None = None, taken: set | None = None) -> str:
    owner = profile.owner_paths().get(url)
    loc = profile.locations[0]
    city = loc["city"]
    if existing:
        bases = [existing.split(" | ")[0].strip()]
    elif owner:
        bases = [f"{title_case(owner[0])} in {city}"]
        if loc.get("region"):
            bases.append(f"{title_case(owner[0])} in {city}, {loc['region']}")
    elif doc.h1s:
        bases = [doc.h1s[0]]
    else:
        bases = [title_case(humanize(url)) or profile.name]
    name = profile.name
    taken = taken or set()
    options = []
    for base in bases:
        for cand in (base, re.split(r":| - |, ", base)[0].strip()):
            t = f"{cand} | {name}"
            if len(t) <= 60:
                options.append(t)
    options.append(_trim_words(re.split(r":| - ", bases[0])[0].strip(), 60))
    for t in options:
        if t.lower() not in taken:
            return t
    return options[0]


def build_description(profile: Profile, url: str, doc) -> str:
    owner = profile.owner_paths().get(url)
    loc = profile.locations[0]
    where = ", ".join(x for x in (loc["city"], loc.get("region")) if x)
    phone = loc.get("phone")
    if owner:
        cta = f"Call {phone} to book." if phone else "Contact us to book."
        text = f"{profile.name} provides {owner[0]} in {where}. {cta}"
    elif doc.h1s:
        h = doc.h1s[0].rstrip(".?!")
        text = f"{h}. Located in {where}." if profile.name.lower() in h.lower() else f"{h}. {profile.name} in {where}."
    else:
        raise Skip("no owner term or H1 to describe the page")
    if len(text) > 155:
        text = _trim_words(text, 155).rstrip(".") + "."
    return text


def build_h1(profile: Profile, url: str, doc) -> str:
    owner = profile.owner_paths().get(url)
    city = profile.locations[0]["city"]
    if owner:
        t = owner[0]
        return f"{t[:1].upper()}{t[1:]} in {city}"
    if doc.title:
        return re.split(r"\s+[|:]\s+| - ", doc.title)[0].strip()
    raise Skip("no title or owner term to build an H1 from")


def build_jsonld(profile: Profile) -> dict:
    loc = profile.locations[0]
    obj: dict = {"@context": "https://schema.org", "@type": profile.schema_type, "name": profile.name, "url": f"https://{profile.domain}/"}
    if loc.get("phone"):
        obj["telephone"] = loc["phone"]
    addr = {k: loc[s] for k, s in (("streetAddress", "street"), ("addressLocality", "city"), ("addressRegion", "region"), ("postalCode", "postal_code")) if loc.get(s)}
    if addr:
        obj["address"] = {"@type": "PostalAddress", **addr}
    obj["areaServed"] = sorted({x["city"] for x in profile.locations})
    return obj


def alt_text(profile: Profile, doc, src: str) -> str:
    h = humanize(src)
    if len(h) < 3:
        h = (doc.h1s[0] if doc.h1s else profile.name) + " image"
    return h[:1].upper() + h[1:]


def robots_allow(profile: Profile, text: str, agents: list[str]) -> str:
    """Remove each blocked AI crawler from its group, then add an explicit allow group for it."""
    low = {a.lower() for a in agents}
    groups: list[dict] = []
    extras: list[str] = []
    cur = None
    for raw in text.splitlines():
        s = raw.strip()
        key = s.split(":", 1)[0].strip().lower() if ":" in s and not s.startswith("#") else ""
        if key == "user-agent":
            if cur is None or cur["rules"]:
                cur = {"agents": [], "rules": []}
                groups.append(cur)
            cur["agents"].append(s.split(":", 1)[1].strip())
        elif key in ("sitemap", "host"):
            extras.append(s)
        elif s and cur is not None:
            cur["rules"].append(s)
        elif s:
            extras.append(s)
    out: list[str] = []
    for g in groups:
        keep = [a for a in g["agents"] if a.lower() not in low]
        if keep:
            out += [f"User-agent: {a}" for a in keep] + g["rules"] + [""]
    for a in agents:
        out += [f"User-agent: {a}", "Allow: /", ""]
    out += extras
    return "\n".join(out).strip("\n") + "\n"


# ---------- front matter (markdown) ----------

FM = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)


def md_set(text: str, key: str, value: str) -> str:
    m = FM.match(text)
    line = f'{key}: "{value.replace(chr(34), chr(39))}"'
    if not m:
        return f"---\n{line}\n---\n{text}"
    body = m.group(1)
    if re.search(rf"^{key}\s*:", body, re.M):
        body = re.sub(rf"^{key}\s*:.*$", lambda _m: line, body, count=1, flags=re.M)
    else:
        body += "\n" + line
    return f"---\n{body}\n---\n" + text[m.end():]


def md_doc(text: str):
    m = FM.match(text)
    fm = m.group(1) if m else ""
    t = re.search(r"^title\s*:\s*[\"']?(.*?)[\"']?\s*$", fm, re.M)
    d = re.search(r"^description\s*:\s*[\"']?(.*?)[\"']?\s*$", fm, re.M)
    html_shim = "<html><head>"
    if t:
        html_shim += f"<title>{he.esc(t.group(1))}</title>"
    if d:
        html_shim += f'<meta name="description" content="{he.esc(d.group(1))}">'
    return html_shim + "</head><body></body></html>"


# ---------- planning one fix ----------

def plan(profile: Profile, kind: str, finding: dict, text: str, is_md: bool, titles: dict | None = None):
    """Return (new_text, summary, written_text_list). Raises Skip or he.EditError."""
    url, check = finding["url"], finding["check"]
    doc = parse_html(md_doc(text) if is_md else text)
    if is_md and kind not in ("title", "meta-description"):
        raise Skip("markdown files support title and meta-description fixes only")
    if kind == "title":
        existing = doc.title if check == "title-too-long" else None
        taken = {t.lower() for p, t in (titles or {}).items() if p != url}
        new = build_title(profile, url, doc, existing, taken)
        if doc.title and new == doc.title:
            raise Skip("no distinct title can be built from the page and profile")
        if check == "title-duplicate" and not (profile.owner_paths().get(url) or doc.h1s):
            raise Skip("no owner term or H1 to make the title distinct")
        out = md_set(text, "title", new) if is_md else he.set_title(text, new)
        return out, f"Set title to: {new}", [new]
    if kind == "meta-description":
        new = build_description(profile, url, doc)
        if doc.description and new == doc.description:
            raise Skip("no distinct description can be built")
        out = md_set(text, "description", new) if is_md else he.set_meta_description(text, new)
        return out, f"Set meta description to: {new}", [new]
    if kind == "h1":
        if check == "h1-multiple":
            return he.demote_extra_h1(text), "Demote the extra H1 tags to H2", []
        new = build_h1(profile, url, doc)
        if check == "h1-missing":
            return he.insert_h1(text, new), f"Add H1: {new}", [new]
        return he.replace_single_h1(text, new), f"Rewrite H1 to: {new}", [new]
    if kind == "alt-text":
        return he.add_alts(text, lambda s: alt_text(profile, doc, s)), "Add alt text to images that have none", [alt_text(profile, doc, i["src"]) for i in doc.imgs if i["alt"] is None]
    if kind == "canonical":
        href = profile.canonical_url(url.split("?")[0])
        return he.set_canonical(text, href), f"Set canonical to {href}", []
    if kind == "viewport":
        return he.add_viewport(text), "Add the viewport meta tag", []
    if kind == "jsonld":
        obj = build_jsonld(profile)
        if check == "jsonld-invalid":
            if url != "/":
                raise Skip("a broken JSON-LD block on this page cannot be rebuilt from the profile; fix it by hand")
            return he.replace_jsonld_block(text, finding.get("data", {}).get("block", 0), obj), f"Replace the broken JSON-LD with a {profile.schema_type} block", [obj["name"]]
        return he.insert_jsonld(text, obj), f"Add a {profile.schema_type} JSON-LD block", [obj["name"]]
    if kind == "robots-ai-allow":
        agents = [e.split(": ", 1)[1] for e in finding["evidence"] if e.startswith("blocked: ")]
        return robots_allow(profile, text, agents), f"Allow {', '.join(agents)} in robots.txt", []
    raise Skip(f"unknown fix kind {kind}")


# ---------- re-check ----------

def recheck(profile: Profile, kind: str, finding: dict, url: str, old: str, new: str, is_md: bool, titles: dict, descs: dict) -> dict:
    check = finding["check"]
    if kind == "robots-ai-allow":
        left = blocked_ai_agents(profile, new, 200)
        return {"passed": not left, "detail": "no AI crawler is blocked" if not left else f"still blocked: {', '.join(left)}"}
    o_doc = md_doc(old) if is_md else old
    n_doc = md_doc(new) if is_md else new
    before = check_page_html(profile, url, o_doc, titles, descs)
    after = check_page_html(profile, url, n_doc, titles, descs)
    if is_md:
        # a markdown file has no body to audit: compare only the head-level checks
        keep = {"title-missing", "title-too-long", "title-duplicate", "meta-description-missing", "meta-description-duplicate"}
        before = [f for f in before if f.check in keep]
        after = [f for f in after if f.check in keep]
    slot = {"title": "title", "h1": "h1"}.get(kind)
    still = []
    for f in after:
        if f.check != check:
            continue
        if check == "money-term-missing":
            if slot in f.data.get("missing", []) and f.term == finding.get("term"):
                still.append(f)
        else:
            still.append(f)
    new_problems = sorted({f.check for f in after} - {f.check for f in before})
    applies = any(f.check == check and (check != "money-term-missing" or (slot in f.data.get("missing", []) and f.term == finding.get("term"))) for f in before)
    if not applies:
        return {"passed": True, "already_resolved": True, "detail": f"{check} no longer fires on {url}"}
    ok = not still and not new_problems
    detail = f"{check} is gone from {url}" if ok else (f"{check} still fires" if still else f"the edit introduced: {', '.join(new_problems)}")
    return {"passed": ok, "detail": detail}


# ---------- run ----------

def run_fixes(profile: Profile, report: dict, repo: Path, out_dir: Path, apply: bool = False) -> dict:
    repo = repo.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "fixes").mkdir(exist_ok=True)
    titles = {p["path"]: p["title"] for p in report.get("pages", []) if p.get("title")}
    descs = {p["path"]: p["meta_description"] for p in report.get("pages", []) if p.get("meta_description")}
    state: dict[Path, str] = {}
    orig: dict[Path, str] = {}
    fixes: list[Fix] = []
    findings = sorted((f for f in report["findings"] if f.get("fix")), key=lambda f: (f["url"], f["check"], f.get("term") or "", f["message"]))
    n = 0
    for f in findings:
        for kind in f["fix"]:
            n += 1
            fid = f"{n:03d}"
            fx = Fix(fid, kind, f["check"], f["url"], None, "skipped", "", may_merge_alone=kind in profile.autofix)
            fixes.append(fx)
            target = "/robots.txt" if kind == "robots-ai-allow" else f["url"]
            fp = locate_file(repo, target)
            if fp is None:
                fx.reason = f"no source file for {target} under {repo}"
                continue
            fx.file = str(fp.relative_to(repo))
            is_md = fp.suffix.lower() in (".md", ".mdx")
            if fp not in state:
                orig[fp] = state[fp] = fp.read_text(encoding="utf-8")
            old = state[fp]
            try:
                new, summary, written = plan(profile, kind, f, old, is_md, titles)
            except Skip as e:
                fx.reason = str(e)
                continue
            except he.EditError as e:
                fx.reason = f"could not edit the file: {e}"
                continue
            fx.summary = summary
            hits = banned_hits(profile, " ".join(written))
            if hits:
                fx.status, fx.reason = "blocked", f"claim_rules ban: {', '.join(hits)}"
                continue
            rc = recheck(profile, kind, f, f["url"], old, new, is_md, titles, descs)
            fx.recheck = rc
            if rc.get("already_resolved"):
                fx.status, fx.reason = "skipped", "resolved by an earlier fix in this run"
                continue
            if not rc["passed"]:
                fx.status, fx.reason = "rejected", rc["detail"]
                continue
            diff = "".join(difflib.unified_diff(old.splitlines(keepends=True), new.splitlines(keepends=True),
                                                fromfile=f"a/{fx.file}", tofile=f"b/{fx.file}"))
            slug = re.sub(r"[^a-z0-9]+", "-", f["url"].lower()).strip("-") or "home"
            fx.diff_file = f"fixes/{fid}-{kind}-{slug}.diff"
            (out_dir / fx.diff_file).write_text(diff, encoding="utf-8")
            fx.status = "proposed"
            state[fp] = new
            if kind == "title":
                titles[f["url"]] = written[0]
            elif kind == "meta-description":
                descs[f["url"]] = written[0]
    proposed = [x for x in fixes if x.status == "proposed"]
    rejected = [x for x in fixes if x.status == "rejected"]
    changed = sorted(str(p.relative_to(repo)) for p, t in state.items() if t != orig[p])
    if apply:
        for p, t in state.items():
            if t != orig[p]:
                p.write_text(t, encoding="utf-8")
    stats = {
        "proposed": len(proposed), "rejected": len(rejected),
        "blocked": sum(1 for x in fixes if x.status == "blocked"), "skipped": sum(1 for x in fixes if x.status == "skipped"),
        "recheck_pass_rate": round(len(proposed) / (len(proposed) + len(rejected)), 4) if (proposed or rejected) else None,
        "files_changed": changed, "applied": bool(apply),
    }
    result = {"fixes": [x.to_dict() for x in fixes], "stats": stats, "order": "diffs apply in file order, 001 first"}
    (out_dir / "fixes.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def fix_summary(result: dict) -> list[str]:
    s = result["stats"]
    lines = [f"{s['proposed']} fixes proposed and re-checked, {s['rejected']} rejected by the re-check, {s['blocked']} blocked by claim_rules, {s['skipped']} skipped."]
    for x in result["fixes"]:
        tag = {"proposed": "ok", "rejected": "rejected", "blocked": "blocked", "skipped": "skipped"}[x["status"]]
        why = f" ({x['reason']})" if x["reason"] else ""
        lines.append(f"  {x['id']} [{tag}] {x['kind']} {x['url']}: {x['summary'] or x['check']}{why}")
    return lines


# ---------- pull request ----------

def default_branch(repo: Path) -> str | None:
    r = subprocess.run(["git", "-C", str(repo), "symbolic-ref", "--short", "refs/remotes/origin/HEAD"], capture_output=True, text=True)
    return r.stdout.strip().split("/", 1)[-1] if r.returncode == 0 and r.stdout.strip() else None


def pr_body(profile: Profile, result: dict) -> str:
    rows = [x for x in result["fixes"] if x["status"] == "proposed"]
    lines = ["Ratatoskr proposed these mechanical fixes. Each was re-checked by re-running the audit check on the patched file.", ""]
    for x in rows:
        flag = " (profile allows merging this kind alone)" if x["may_merge_alone"] else ""
        lines.append(f"- {x['kind']} on {x['url']}: {x['summary']}{flag}")
    lines += ["", "Nothing here is deployed. Review the diff, merge when you are happy, and your normal release process ships it."]
    return "\n".join(lines)


def open_pr(profile: Profile, repo: Path, result: dict, dry_run: bool = False, env=None) -> dict:
    env = env if env is not None else os.environ
    if not profile.site_repo and not dry_run:
        return {"ok": False, "reason": "site_repo is not set in the profile (owner/name of the site's GitHub repo)"}
    if not env.get("GITHUB_TOKEN") and not dry_run:
        return {"ok": False, "reason": "GITHUB_TOKEN is not set"}
    files = result["stats"]["files_changed"]
    if not files:
        return {"ok": False, "reason": "no changed files to commit"}
    tag = hashlib.sha1("\n".join(files).encode()).hexdigest()[:6]
    branch = f"ratatoskr/fixes-{tag}"
    dflt = default_branch(repo)
    if branch in DEFAULT_BRANCHES or branch == dflt:
        return {"ok": False, "reason": "refusing to push to a default branch"}
    cmds = [["git", "-C", str(repo), "checkout", "-b", branch],
            ["git", "-C", str(repo), "add", "--", *files],
            ["git", "-C", str(repo), "commit", "-m", "Ratatoskr: safe SEO fixes", "-m", pr_body(profile, result)],
            ["git", "-C", str(repo), "push", "-u", "origin", branch],
            ["gh", "pr", "create", "--repo", profile.site_repo or "<site_repo>", "--head", branch, "--title", "Ratatoskr: safe SEO fixes",
             "--body", pr_body(profile, result)]]
    if dry_run:
        return {"ok": True, "dry_run": True, "branch": branch,
                "repo": profile.site_repo or "(not set: add site_repo: owner/name to site-profile.yaml before a real run)", "title": "Ratatoskr: safe SEO fixes",
                "files": files, "body": pr_body(profile, result), "commands": [" ".join(c[:6]) for c in cmds]}
    run_env = dict(env)
    run_env["GH_TOKEN"] = env["GITHUB_TOKEN"]
    start = subprocess.run(["git", "-C", str(repo), "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True).stdout.strip()
    url = ""
    for i, c in enumerate(cmds):
        r = subprocess.run(c, capture_output=True, text=True, env=run_env)
        if r.returncode:
            # Leave the checkout as it was: before the commit, drop the edits; after it, they stay on the branch only.
            if i < 3:
                subprocess.run(["git", "-C", str(repo), "checkout", "--", *files], capture_output=True)
            if start and start != "HEAD":
                subprocess.run(["git", "-C", str(repo), "checkout", start], capture_output=True)
            kept = f"; the fixes are kept on local branch {branch}" if i >= 3 else "; the checkout was restored"
            return {"ok": False, "reason": f"{' '.join(c[:5])} failed: {r.stderr.strip()[:200]}{kept}", "branch": branch}
        url = r.stdout.strip() or url
    return {"ok": True, "branch": branch, "pr": url}
