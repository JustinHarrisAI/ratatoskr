"""A stdlib-only MCP server over stdio (newline delimited JSON-RPC 2.0).

Methods: initialize, ping, tools/list, tools/call. Tools: ratatoskr_audit, ratatoskr_visibility,
ratatoskr_gate, ratatoskr_fix_preview, ratatoskr_xray. Logs go to stderr only.
"""
from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path

from . import __version__, api

PROTOCOL = "2025-06-18"

PROFILE = {"type": "string", "description": "Path to site-profile.yaml"}
TOOLS = [
    {"name": "ratatoskr_audit", "description": "Crawl the site in the profile and run the deterministic SEO checks. Returns the 5 line summary and the top findings; the full report is written to disk.",
     "inputSchema": {"type": "object", "required": ["profile"], "properties": {"profile": PROFILE, "base_url": {"type": "string"}, "max_pages": {"type": "integer"}, "out": {"type": "string"}}}},
    {"name": "ratatoskr_visibility", "description": "AI-answer visibility report. Free checks always; paid sections only when DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD are set, with cap and floor enforced.",
     "inputSchema": {"type": "object", "required": ["profile"], "properties": {"profile": PROFILE, "base_url": {"type": "string"}, "runs": {"type": "integer"}, "out": {"type": "string"}}}},
    {"name": "ratatoskr_gate", "description": "Blog gate: decide whether a candidate post should be written. Returns write, skip or unverified with the reason.",
     "inputSchema": {"type": "object", "required": ["profile", "post"], "properties": {"profile": PROFILE, "post": {"type": "string", "description": "markdown file, html file or URL"}, "query": {"type": "string"}, "volume": {"type": "integer"}, "sources": {"type": "string"}, "paa_serps": {"type": "integer"}, "existing": {"type": "string"}}}},
    {"name": "ratatoskr_fix_preview", "description": "Preview safe fixes as diffs against a local checkout. Writes nothing to the checkout.",
     "inputSchema": {"type": "object", "required": ["profile", "repo"], "properties": {"profile": PROFILE, "repo": {"type": "string"}, "report": {"type": "string", "description": "report.json from ratatoskr_audit"}}}},
    {"name": "ratatoskr_xray", "description": "Does AI name this business? Paid when keys are set; without keys it lists the terms it found and what the run would cost.",
     "inputSchema": {"type": "object", "properties": {"profile": PROFILE, "domain": {"type": "string"}, "name": {"type": "string"}, "terms": {"type": "string"}}}},
]


def _text(s: str, error: bool = False) -> dict:
    return {"content": [{"type": "text", "text": s}], "isError": error}


def call_tool(name: str, args: dict) -> dict:
    try:
        if name == "ratatoskr_audit":
            p = api.load(args["profile"], args.get("base_url"))
            r = api.run_audit_job(p, Path(args["out"]) if args.get("out") else None, args.get("base_url"), int(args.get("max_pages", 200)))
            top = [f"[{f['severity']}] {f['check']} {f['url']}: {f['message']}" for f in r["report"]["findings"][:15]]
            return _text("\n".join(r["summary"] + ["", "Top findings:"] + top + ["", f"Full report: {r['md']}", f"Data: {r['json']}"]))
        if name == "ratatoskr_visibility":
            p = api.load(args["profile"], args.get("base_url"))
            r = api.run_visibility_job(p, Path(args["out"]) if args.get("out") else None, args.get("base_url"), runs=int(args.get("runs", 1)))
            return _text(r["markdown"])
        if name == "ratatoskr_gate":
            p = api.load(args["profile"])
            from .gate import render
            r = api.run_gate_job(p, args["post"], query=args.get("query"), volume=args.get("volume"), sources=args.get("sources"),
                                 paa_serps=args.get("paa_serps"), existing=args.get("existing"))
            return _text(render(r))
        if name == "ratatoskr_fix_preview":
            p = api.load(args["profile"])
            r = api.run_fix_job(p, Path(args["repo"]), Path(args["report"]) if args.get("report") else None)
            return _text("\n".join(r["lines"] + [f"Diffs: {r['out']}"]))
        if name == "ratatoskr_xray":
            p = api.load(args["profile"]) if args.get("profile") else None
            terms = [t.strip() for t in args["terms"].split(",") if t.strip()] if args.get("terms") else None
            r = api.run_xray_job(p, args.get("domain"), args.get("name", ""), terms)
            from .xray import render
            return _text(render(r))
        return _text(f"unknown tool: {name}", True)
    except Exception as e:  # noqa: BLE001 - report to the client, never crash the loop
        print(traceback.format_exc(), file=sys.stderr)
        msg = getattr(e, "errors", None)
        return _text(f"{type(e).__name__}: {'; '.join(msg) if msg else e}", True)


def handle(msg: dict) -> dict | None:
    method, mid = msg.get("method"), msg.get("id")
    if mid is None:  # notification
        return None
    if method == "initialize":
        ver = (msg.get("params") or {}).get("protocolVersion") or PROTOCOL
        return {"jsonrpc": "2.0", "id": mid, "result": {"protocolVersion": ver, "capabilities": {"tools": {"listChanged": False}},
                                                       "serverInfo": {"name": "ratatoskr", "version": __version__}}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        p = msg.get("params") or {}
        return {"jsonrpc": "2.0", "id": mid, "result": call_tool(p.get("name", ""), p.get("arguments") or {})}
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}}


def serve(stdin=None, stdout=None) -> int:
    stdin, stdout = stdin or sys.stdin, stdout or sys.stdout
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            out = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        else:
            if not isinstance(msg, dict):
                out = {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "invalid request"}}
            else:
                out = handle(msg)
        if out is not None:
            stdout.write(json.dumps(out) + "\n")
            stdout.flush()
    return 0
