"""The `ratatoskr` command."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from . import __version__, api, onboard
from .profile import ProfileError


def load_dotenv(path: str = ".env") -> None:
    p = Path(path)
    if not p.is_file():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and v and k not in os.environ:
            os.environ[k] = v


def _profile(a):
    return api.load(a.profile, getattr(a, "base_url", None))


def cmd_onboard(a) -> int:
    return onboard.run(a.answers, a.from_, a.out, a.base_url, a.url, a.name, a.city)


def cmd_demo(a) -> int:
    """Audit a bundled sample site with planted problems: one command, no keys, no second terminal."""
    from .devserver import serve_in_thread
    demo = Path(__file__).resolve().parent / "data" / "demo"
    a.out = a.out or str(Path("ratatoskr-out") / "demo" / a.site)
    srv, base = serve_in_thread(demo / a.site)
    try:
        prof = Path(a.out) / "site-profile.yaml"
        prof.parent.mkdir(parents=True, exist_ok=True)
        rc = onboard.run(None, str(demo / f"{a.site}.yaml"), str(prof), base)
        if rc:
            return rc
        res = api.run_audit_job(api.load(str(prof), base), Path(a.out), base, 200, 0.0, 15.0)
        print(f"Ratatoskr demo audit of a sample {a.site.replace('-', ' ')} site with planted problems")
        for i, line in enumerate(res["summary"], 1):
            print(f"  {i}. {line}")
        print(f"Report: {res['md']}\nNext: ratatoskr onboard --url https://your-site.example, then ratatoskr audit --profile site-profile.yaml")
        return 0
    finally:
        srv.shutdown()


def cmd_audit(a) -> int:
    p = _profile(a)
    res = api.run_audit_job(p, a.out, a.base_url, a.max_pages, a.delay, a.timeout)
    if a.json:
        print(json.dumps(res["report"], indent=2, sort_keys=True))
        return 0
    print(f"Ratatoskr audit of {p.domain}")
    for i, line in enumerate(res["summary"], 1):
        print(f"  {i}. {line}")
    print(f"Report: {res['md']}\nData:   {res['json']}")
    sev = res["report"]["summary"]["severity"]
    return 1 if a.fail_on == "high" and sev["high"] else 0


def cmd_fix(a) -> int:
    p = _profile(a)
    res = api.run_fix_job(p, Path(a.repo), Path(a.report) if a.report else None, Path(a.out) if a.out else None,
                          a.apply, a.open_pr, a.dry_run)
    print("\n".join(res["lines"]))
    print(f"Diffs and fixes.json are in {res['out']}.")
    if res["result"]["stats"]["applied"] and not a.dry_run:
        print(f"Applied to the working tree: {', '.join(res['result']['stats']['files_changed']) or 'nothing'}.")
    else:
        print("Nothing was written to your repo. Add --apply to write the changes, or --open-pr to open a pull request.")
    if res["pr"]:
        pr = res["pr"]
        if pr["ok"] and pr.get("dry_run"):
            print(f"Pull request preview (dry run, nothing pushed): {pr['title']}")
            print(f"  repo {pr['repo']}, branch {pr['branch']}, {len(pr['files'])} file(s): {', '.join(pr['files'])}")
            print("  " + pr["body"].strip().replace("\n", "\n  "))
        elif pr["ok"]:
            print(f"Pull request: {pr.get('pr')}")
        else:
            print(f"Pull request not opened: {pr['reason']}")
    return 0


def cmd_gate(a) -> int:
    p = _profile(a)
    res = api.run_gate_job(p, a.post, query=a.query, volume=a.volume, sources=a.source, paa_serps=a.paa_serps, existing=a.existing)
    if a.json:
        print(json.dumps(res, indent=2, sort_keys=True))
    else:
        from .gate import render
        print(render(res))
    return 0


def cmd_visibility(a) -> int:
    p = _profile(a)
    res = api.run_visibility_job(p, a.out, a.base_url, a.max_pages, a.delay, a.runs, a.cap, a.floor)
    print(res["markdown"])
    print(f"Saved to {res['out'] / 'visibility.md'}")
    return 0


def cmd_xray(a) -> int:
    p = api.load(a.profile, a.base_url) if a.profile else None
    terms = [t.strip() for t in a.terms.split(",") if t.strip()] if a.terms else None
    res = api.run_xray_job(p, a.domain, a.name or "", terms, a.base_url, a.max_terms, a.cap, a.floor, a.out)
    from .xray import render
    print(render(res))
    return 0


def cmd_mcp(a) -> int:
    from .mcp_server import serve
    return serve()


def cmd_evals(a) -> int:
    script = Path(__file__).resolve().parents[1] / "evals" / "run_evals.py"
    if not script.is_file():
        print("The evals live in the repository, not in the installed package. Clone it and run `python evals/run_evals.py`.", file=sys.stderr)
        return 2
    return subprocess.call([sys.executable, str(script)])


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="ratatoskr", description="Ratatoskr: an SEO and AI-search agent. Free checks first; paid engines only with keys.")
    ap.add_argument("--version", action="version", version=f"ratatoskr {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("onboard", help="write site-profile.yaml")
    s.add_argument("--answers", help="YAML or JSON file with the profile fields (no questions asked)")
    s.add_argument("--from", dest="from_", help="validate and copy an existing profile, for example examples/profiles/dental-clinic.yaml")
    s.add_argument("--out", default="site-profile.yaml")
    s.add_argument("--base-url", help="crawl this origin instead of https://<domain>")
    s.add_argument("--url", help="draft the profile from this live home page, no questions asked")
    s.add_argument("--name", help="with --url: business name (default: from the page title)")
    s.add_argument("--city", help="with --url: city of the main location")
    s.set_defaults(fn=cmd_onboard)

    def common(sp, crawl_opts=True):
        sp.add_argument("--profile", required=True, help="path to site-profile.yaml")
        if crawl_opts:
            sp.add_argument("--base-url", help="crawl this origin instead of the profile's")
            sp.add_argument("--max-pages", type=int, default=200)
            sp.add_argument("--delay", type=float, default=0.2, help="seconds between requests (default 0.2)")

    s = sub.add_parser("demo", help="audit a bundled sample site, no keys, one command")
    s.add_argument("--site", default="plumbing-company", choices=["plumbing-company", "dental-clinic"])
    s.add_argument("--out", help="output folder (default ./ratatoskr-out/demo/<site>/, one folder per sample site)")
    s.set_defaults(fn=cmd_demo)

    s = sub.add_parser("audit", help="crawl the site and write report.md and report.json")
    common(s)
    s.add_argument("--out", help="output folder (default ./ratatoskr-out/<date>/)")
    s.add_argument("--timeout", type=float, default=15.0)
    s.add_argument("--json", action="store_true", help="print the report JSON instead of the summary")
    s.add_argument("--fail-on", choices=["none", "high"], default="none", help="exit 1 when a finding of this severity exists")
    s.set_defaults(fn=cmd_audit)

    s = sub.add_parser("fix", help="propose safe fixes as diffs; optionally open a pull request")
    s.add_argument("--profile", required=True)
    s.add_argument("--repo", required=True, help="local checkout of the site")
    s.add_argument("--report", help="report.json from `ratatoskr audit` (default: the newest in ./ratatoskr-out)")
    s.add_argument("--out", help="where to write diffs and fixes.json (default: next to the report)")
    s.add_argument("--apply", action="store_true", help="write the proposed edits into the checkout")
    s.add_argument("--open-pr", action="store_true", help="branch, commit and open a pull request with gh (needs GITHUB_TOKEN and site_repo)")
    s.add_argument("--dry-run", action="store_true", help="with --open-pr: print what would run, change nothing")
    s.set_defaults(fn=cmd_fix)

    s = sub.add_parser("gate", help="decide whether a candidate blog post should be written")
    s.add_argument("--profile", required=True)
    s.add_argument("--post", required=True, help="markdown file, html file or URL")
    s.add_argument("--query", help="the search query the post targets (default: front matter query, then the title)")
    s.add_argument("--volume", type=int, help="outside monthly search volume for the query")
    s.add_argument("--source", help="where the query came from: suggestion, related, paa, reddit or quora (comma separated)")
    s.add_argument("--paa-serps", type=int, help="how many result pages showed it as a People Also Ask item")
    s.add_argument("--existing", help="folder of existing posts (markdown) to check for overlap")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_gate)

    s = sub.add_parser("visibility", help="AI-answer visibility report (free checks, paid sections with DataForSEO keys)")
    common(s)
    s.add_argument("--out")
    s.add_argument("--runs", type=int, default=1, help="samples per term and engine for paid answers")
    s.add_argument("--cap", type=float, help="most one run may spend, USD (env RATATOSKR_CAP, default 2.00)")
    s.add_argument("--floor", type=float, help="balance never to drop under, USD (env RATATOSKR_FLOOR, default 5.00)")
    s.set_defaults(fn=cmd_visibility)

    s = sub.add_parser("xray", help="does AI name this business? (paid; free term discovery without keys)")
    s.add_argument("--profile")
    s.add_argument("--domain")
    s.add_argument("--name")
    s.add_argument("--terms", help="comma separated money terms")
    s.add_argument("--base-url")
    s.add_argument("--max-terms", type=int, default=4)
    s.add_argument("--cap", type=float)
    s.add_argument("--floor", type=float)
    s.add_argument("--out")
    s.set_defaults(fn=cmd_xray)

    s = sub.add_parser("mcp", help="run the MCP server over stdio")
    s.set_defaults(fn=cmd_mcp)

    s = sub.add_parser("evals", help="run the evals (needs a repository clone)")
    s.set_defaults(fn=cmd_evals)
    return ap


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    a = build_parser().parse_args(argv)
    try:
        return a.fn(a)
    except ProfileError as e:
        print("The profile is not valid:", file=sys.stderr)
        for err in e.errors:
            print(f"  - {err}", file=sys.stderr)
        return 2
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
