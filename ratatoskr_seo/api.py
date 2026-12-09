"""Plain functions the CLI and the MCP server both call."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from . import fix as fixmod
from . import gate as gatemod
from . import visibility as vis
from . import xray as xraymod
from .audit import run_audit
from .crawl import crawl
from .profile import Profile, load_profile
from .report import build_report, summary_lines, write_report


def default_out() -> Path:
    return Path("ratatoskr-out") / dt.date.today().isoformat()


def run_audit_job(profile: Profile, out: Path | None = None, base_url: str | None = None, max_pages: int = 200,
                  delay: float = 0.2, timeout: float = 15.0) -> dict:
    site = crawl(profile, base_url, max_pages, delay, timeout)
    findings = run_audit(profile, site)
    rep = build_report(profile, site, findings)
    out = Path(out) if out else default_out()
    md, js = write_report(profile, rep, out)
    return {"report": rep, "md": md, "json": js, "out": out, "summary": summary_lines(rep)}


def latest_report() -> Path | None:
    found = sorted(Path("ratatoskr-out").glob("*/report.json"))
    return found[-1] if found else None


def run_fix_job(profile: Profile, repo: Path, report: Path | None = None, out: Path | None = None, apply: bool = False,
                open_pr: bool = False, dry_run: bool = False) -> dict:
    report = report or latest_report()
    if report is None or not Path(report).is_file():
        raise ValueError("no audit report found. Run `ratatoskr audit` first or pass --report path/to/report.json")
    rep = json.loads(Path(report).read_text(encoding="utf-8"))
    out = Path(out) if out else Path(report).parent
    if open_pr and not dry_run:  # check before writing; open_pr also restores the checkout if a later step fails
        import os
        missing = [n for n, ok in (("site_repo in the profile", profile.site_repo), ("GITHUB_TOKEN", os.environ.get("GITHUB_TOKEN"))) if not ok]
        if missing:
            raise ValueError(f"--open-pr needs {' and '.join(missing)}; nothing was changed. Use --open-pr --dry-run to preview.")
    result = fixmod.run_fixes(profile, rep, Path(repo), out, apply=apply or (open_pr and not dry_run))
    pr = None
    if open_pr:
        pr = fixmod.open_pr(profile, Path(repo), result, dry_run=dry_run)
    return {"result": result, "pr": pr, "out": out, "lines": fixmod.fix_summary(result)}


def run_gate_job(profile: Profile, post: str, **kw) -> dict:
    return gatemod.run_gate(profile, post, **kw)


def run_visibility_job(profile: Profile, out: Path | None = None, base_url: str | None = None, max_pages: int = 200,
                       delay: float = 0.2, runs: int = 1, cap=None, floor=None) -> dict:
    site = crawl(profile, base_url, max_pages, delay)
    out = Path(out) if out else default_out()
    res = vis.run_visibility(profile, site, out, runs, cap, floor)
    res["out"] = out
    return res


def run_xray_job(profile: Profile | None, domain: str | None = None, name: str = "", terms: list[str] | None = None,
                 base_url: str | None = None, max_terms: int = 4, cap=None, floor=None, out: Path | None = None) -> dict:
    dom = domain or (profile.domain if profile else None)
    if not dom:
        raise ValueError("pass --profile or --domain")
    nm = name or (profile.name if profile else "")
    res = xraymod.run_xray(dom, nm, terms, max_terms, base_url or (profile.base_url if profile else None), cap, floor,
                           Path(out) if out else default_out() / "xray",
                           profile_terms=[t["term"] for t in profile.money_terms] if profile else None)
    return res


def load(path: str, base_url: str | None = None) -> Profile:
    return load_profile(path, base_url)
