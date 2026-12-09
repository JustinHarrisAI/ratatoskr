#!/usr/bin/env python3
"""Evals for Ratatoskr. No keys, no network beyond localhost.

For each fixture site: serve it on 127.0.0.1, onboard from the matching example profile, audit, score
recall and precision against planted.json, propose fixes on a temp copy, apply them, re-audit.
Then the blog gate cases, an MCP handshake, and the no-keys paths of visibility and xray.
Writes ratatoskr-out/evals/results.json (git-ignored). Exit 1 if any case fails.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ratatoskr_seo import cli  # noqa: E402
from ratatoskr_seo.devserver import serve_in_thread  # noqa: E402

SITES = {"dental-clinic": "examples/profiles/dental-clinic.yaml", "plumbing-company": "examples/profiles/plumbing-company.yaml"}
CASES: list[dict] = []


def case(name: str, ok: bool, detail: str = "") -> bool:
    CASES.append({"name": name, "passed": bool(ok), "detail": detail})
    print(f"  {'PASS' if ok else 'FAIL'} {name}" + (f"  ({detail})" if detail and not ok else ""))
    return bool(ok)


def run_cli(args: list[str], env: dict | None = None, cwd: Path | None = None) -> subprocess.CompletedProcess:
    e = dict(os.environ if env is None else env)
    e["PYTHONPATH"] = str(ROOT) + os.pathsep + e.get("PYTHONPATH", "")
    return subprocess.run([sys.executable, "-m", "ratatoskr_seo", *args], capture_output=True, text=True, env=e, cwd=cwd)


def pairs(findings: list[dict]) -> set:
    return {(f["check"], f["url"]) for f in findings}


def audit_site(name: str, site_dir: Path, work: Path, tag: str) -> tuple[dict, str]:
    srv, base = serve_in_thread(site_dir)
    try:
        prof = work / f"{name}-{tag}.yaml"
        r = run_cli(["onboard", "--from", str(ROOT / SITES[name]), "--out", str(prof), "--base-url", base])
        if r.returncode:
            raise RuntimeError(f"onboard failed: {r.stderr}")
        out = work / f"out-{name}-{tag}"
        r = run_cli(["audit", "--profile", str(prof), "--out", str(out), "--delay", "0"])
        if r.returncode:
            raise RuntimeError(f"audit failed: {r.stderr}")
        return json.loads((out / "report.json").read_text()), str(prof)
    finally:
        srv.shutdown()


def eval_sites(work: Path, res: dict) -> None:
    tp_all = planted_all = found_all = 0
    fix_ok = fix_bad = 0
    res["audit_recall"], res["audit_precision"], res["details"] = {}, {}, {}
    for name in SITES:
        print(f"site {name}")
        fixture = ROOT / "fixtures" / "sites" / name
        planted = json.loads((fixture / "planted.json").read_text())
        want = {(p["check"], p["url"]) for p in planted}
        distinct = len({p["check"] for p in planted})
        case(f"{name}: fixture plants at least 20 issues over 12 checks", len(planted) >= 20 and distinct >= 12, f"{len(planted)} issues, {distinct} checks")
        rep, prof = audit_site(name, fixture, work, "a")
        got = pairs(rep["findings"])
        tp = len(want & got)
        rec, prec = tp / len(want), (tp / len(got) if got else 1.0)
        res["audit_recall"][name], res["audit_precision"][name] = round(rec, 4), round(prec, 4)
        res["details"][name] = {"planted": len(want), "found": len(got), "true_positive": tp,
                                "missed": sorted(want - got), "unplanted": sorted(got - want)}
        case(f"{name}: audit recall >= 0.90", rec >= 0.90, f"recall {rec:.3f}, missed {sorted(want - got)}")
        case(f"{name}: audit precision >= 0.90", prec >= 0.90, f"precision {prec:.3f}, extra {sorted(got - want)}")
        tp_all, planted_all, found_all = tp_all + tp, planted_all + len(want), found_all + len(got)
        # determinism: a second audit of the same site is byte identical
        rep2, _ = audit_site(name, fixture, work, "b")
        same = (work / f"out-{name}-a" / "report.md").read_bytes() == (work / f"out-{name}-b" / "report.md").read_bytes() \
            and (work / f"out-{name}-a" / "report.json").read_bytes() == (work / f"out-{name}-b" / "report.json").read_bytes()
        case(f"{name}: two audits give identical report.md and report.json", same)
        case(f"{name}: report leads with a 5 line summary and has finding lines",
             len((work / f"out-{name}-a" / "report.md").read_text().split("## Summary")[1].split("## Findings")[0].strip().splitlines()) == 5
             and any(ln.startswith("- [") for ln in (work / f"out-{name}-a" / "report.md").read_text().splitlines()))
        # fixes on a temp copy
        repo = work / f"repo-{name}"
        shutil.copytree(fixture, repo)
        fixdir = work / f"fixes-{name}"
        r = run_cli(["fix", "--profile", prof, "--repo", str(repo), "--report", str(work / f"out-{name}-a" / "report.json"), "--out", str(fixdir), "--apply"])
        case(f"{name}: fix runs", r.returncode == 0, r.stderr[-200:])
        fj = json.loads((fixdir / "fixes.json").read_text())
        st = fj["stats"]
        fix_ok, fix_bad = fix_ok + st["proposed"], fix_bad + st["rejected"]
        case(f"{name}: every proposed fix passes its re-check", st["rejected"] == 0 and st["proposed"] >= 5, f"{st}")
        case(f"{name}: no fix writes a banned claim", st["blocked"] == 0)
        case(f"{name}: fix diffs exist", all((fixdir / x["diff_file"]).is_file() for x in fj["fixes"] if x["status"] == "proposed"))
        # apply, re-serve, re-audit: the fixed findings must be gone and nothing new may appear
        rep3, _ = audit_site(name, repo, work, "c")
        after = pairs(rep3["findings"])
        targeted = {(x["check"], x["url"]) for x in fj["fixes"] if x["status"] == "proposed" and x["check"] != "money-term-missing"}
        still = sorted(targeted & after)
        case(f"{name}: fixed findings are gone after applying", not still, f"still present: {still}")
        new = sorted(after - got)
        case(f"{name}: applying fixes adds no new findings", not new, f"new: {new}")
        res["details"][name].update({"fixes": st, "findings_after_fix": len(after)})
    res["audit_recall"]["overall"] = round(tp_all / planted_all, 4)
    res["audit_precision"]["overall"] = round(tp_all / found_all, 4)
    res["safe_fix_pass_rate"] = round(fix_ok / (fix_ok + fix_bad), 4) if (fix_ok + fix_bad) else 0.0


def eval_gate(res: dict) -> None:
    print("gate cases")
    base = ROOT / "evals" / "gate_cases"
    cases = json.loads((base / "cases.json").read_text())
    ok = 0
    for c in cases:
        argv = ["gate", "--profile", str(ROOT / c["profile"]), "--post", str(base / c["post"]), "--json"]
        if c["existing"]:
            argv += ["--existing", str(base / c["existing"])]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli.main(argv)
        got = json.loads(buf.getvalue())
        good = (code == 0 and got["verdict"] == c["expected_verdict"] and got["code"] == c["expected_code"]
                and (c["expected_parent"] is None or got["parent"] == c["expected_parent"]) and got["review"] == c["expected_review"])
        ok += good
        case(f"gate: {c['post']}", good, f"got {got['line']}")
    res["gate_accuracy"] = round(ok / len(cases), 4)
    res["gate_cases"] = len(cases)
    case("gate: at least 6 cases", len(cases) >= 6)


def eval_mcp(res: dict) -> None:
    print("mcp")
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    p = subprocess.Popen([sys.executable, "-m", "ratatoskr_seo", "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
    gate = ROOT / "evals" / "gate_cases"
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "evals", "version": "0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "ratatoskr_gate", "arguments": {
            "profile": str(ROOT / "examples/profiles/plumbing-company.yaml"), "post": str(gate / "write-water-heater-leak.md")}}},
        {"jsonrpc": "2.0", "id": 4, "method": "nope"},
    ]
    try:
        out, _ = p.communicate("\n".join(json.dumps(m) for m in msgs) + "\n", timeout=60)
    except subprocess.TimeoutExpired:
        p.kill()
        out = ""
    replies = {}
    for ln in out.splitlines():
        with contextlib.suppress(json.JSONDecodeError):
            m = json.loads(ln)
            replies[m.get("id")] = m
    names = sorted(t["name"] for t in replies.get(2, {}).get("result", {}).get("tools", []))
    want = ["ratatoskr_audit", "ratatoskr_fix_preview", "ratatoskr_gate", "ratatoskr_visibility", "ratatoskr_xray"]
    ok = (replies.get(1, {}).get("result", {}).get("serverInfo", {}).get("name") == "ratatoskr" and names == want
          and "WRITE" in json.dumps(replies.get(3, {})) and replies.get(4, {}).get("error", {}).get("code") == -32601 and len(replies) == 4)
    res["mcp_ok"] = bool(ok)
    case("mcp: initialize, tools/list, tools/call, unknown method", ok, f"tools {names}, replies {sorted(k for k in replies if k)}")


def eval_nokeys(work: Path) -> None:
    print("no keys")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("DATAFORSEO", "GSC_", "GITHUB_TOKEN", "RATATOSKR_"))}
    site = ROOT / "fixtures" / "sites" / "dental-clinic"
    srv, base = serve_in_thread(site)
    try:
        prof = work / "nokeys.yaml"
        run_cli(["onboard", "--from", str(ROOT / SITES["dental-clinic"]), "--out", str(prof), "--base-url", base], env)
        v = run_cli(["visibility", "--profile", str(prof), "--out", str(work / "vis"), "--delay", "0"], env, cwd=work)
        case("visibility without keys exits 0 and names the key", v.returncode == 0 and "DATAFORSEO_LOGIN" in v.stdout and "Traceback" not in v.stdout + v.stderr, v.stderr[-200:])
        x = run_cli(["xray", "--profile", str(prof), "--out", str(work / "xr")], env, cwd=work)
        case("xray without keys exits 0 and names the key", x.returncode == 0 and "DATAFORSEO_LOGIN" in x.stdout and "Traceback" not in x.stdout + x.stderr, x.stderr[-200:])
    finally:
        srv.shutdown()
    from ratatoskr_seo import money
    pf = money.preflight(1.0, cap=2.0, floor=5.0, env={"DATAFORSEO_LOGIN": "x", "DATAFORSEO_PASSWORD": "y"}, balance_fn=lambda: 5.5)
    case("money guard refuses a spend that drops the balance under the floor", not pf.ok)
    pf = money.preflight(3.0, cap=2.0, floor=5.0, env={"DATAFORSEO_LOGIN": "x", "DATAFORSEO_PASSWORD": "y"}, balance_fn=lambda: 100)
    case("money guard refuses a spend over the cap", not pf.ok)
    pf = money.preflight(1.0, cap=2.0, floor=5.0, env={"DATAFORSEO_LOGIN": "x", "DATAFORSEO_PASSWORD": "y"}, balance_fn=lambda: 50)
    case("money guard allows a spend inside cap and above floor", pf.ok)


def main() -> int:
    t0 = time.time()
    res: dict = {}
    with tempfile.TemporaryDirectory() as td:
        work = Path(td)
        eval_sites(work, res)
        eval_gate(res)
        eval_mcp(res)
        eval_nokeys(work)
    passed = sum(c["passed"] for c in CASES)
    res["eval_pass_rate"] = round(passed / len(CASES), 4)
    res["cases"] = CASES
    res["seconds"] = round(time.time() - t0, 1)
    out = {k: res[k] for k in ("audit_recall", "audit_precision", "safe_fix_pass_rate", "gate_accuracy", "mcp_ok", "eval_pass_rate", "seconds")}
    out["cases_passed"], out["cases_total"] = passed, len(CASES)
    out["details"] = res["details"]
    out["cases"] = CASES
    res_file = ROOT / "ratatoskr-out" / "evals" / "results.json"
    res_file.parent.mkdir(parents=True, exist_ok=True)
    res_file.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k not in ("cases", "details")}, indent=2, sort_keys=True))
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
