#!/usr/bin/env python3
"""AI market index spike: who the answer engines recommend for a grid of service queries in one market.

Step toward the 100x dream (an always-on index of who AI recommends, per service and city).
For each query in the grid, ask every engine in ai_rival_map.ENGINES (through its money
guarded Wallet), then measure per query: cited hosts, how concentrated the citations are (share held
by the top 3 hosts), and which host types win (directory, forum, video, business site).
Market level: which hosts the engines trust across every service, and how many business sites
ever earn a citation. Output is market research for the business running it; no client data.

Usage: ai_market_index.py --services "plumber,roofer" --city "Las Vegas" --out <dir> [--cap 0.20]
"""
import argparse
import collections
import concurrent.futures as cf
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ai_rival_map import ENGINES, Wallet, host, now, parse  # noqa: E402

DIRECTORY = ("yelp.", "angi.", "homeadvisor.", "bbb.org", "thumbtack.", "yellowpages.", "nextdoor.",
             "expertise.com", "threebestrated.", "houzz.", "tripadvisor.", "google.", "mapquest.", "superpages.")
NOISE = ("googleusercontent.com", "gstatic.com", "dataforseo.com", "ggpht.com")
FORUM_VIDEO = ("reddit.", "quora.", "youtube.", "facebook.", "instagram.", "tiktok.", "linkedin.")


def kind(h):
    if h in ("google.com", "maps.google.com") or h.startswith("maps."):
        return "maps"
    if any(d in h for d in DIRECTORY):
        return "directory"
    if any(d in h for d in FORUM_VIDEO):
        return "forum-video-social"
    if h.endswith(".gov") or h.endswith(".edu") or "wikipedia." in h:
        return "reference"
    return "site"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--services", required=True); ap.add_argument("--city", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--cap", type=float, default=0.20)
    ap.add_argument("--floor", type=float, default=5.00)
    ap.add_argument("--reparse", action="store_true", help="rebuild from <out>/raw with no paid calls")
    a = ap.parse_args()
    queries = [f"best {s.strip()} in {a.city}" for s in a.services.split(",") if s.strip()]
    out = pathlib.Path(a.out)
    if a.reparse:
        class Cached:  # replays saved responses; spend 0
            start = total = 0.0; calls = []; blocked = []
            def post(self, slug, path, body):
                f = out / "raw" / f"{slug}.json"
                return json.loads(f.read_text()) if f.exists() else None
            def balance(self):
                return 0.0
        w = Cached()
        prev = out / "market-index.json"
        if prev.exists():  # keep the paid run's ledger when rebuilding
            led = json.loads(prev.read_text())["ledger"]
            w.start, w.total, w.calls = led["balance_start"], led["spend"], led["calls"]
            w.balance = lambda: led["balance_end"]
    else:
        w = Wallet(a.cap, a.floor)
    out = pathlib.Path(a.out); (out / "raw").mkdir(parents=True, exist_ok=True)
    print(f"{len(queries)} queries x {len(ENGINES)} engines, balance {w.start:.4f}, cap {a.cap:.2f}")

    def run(job):
        q, e = job
        path, body = ENGINES[e]
        slug = re.sub(r"[^a-z0-9]+", "-", q.lower()).strip("-") + "." + e
        d = w.post(slug, path, body(q))
        if not d or d.get("status_code") != 20000 or (d.get("tasks") or [{}])[0].get("status_code") != 20000:
            return {"q": q, "engine": e, "error": (d or {}).get("status_message", "blocked")}
        (out / "raw" / f"{slug}.json").write_text(json.dumps(d))
        _, urls, _ = parse(e, d)
        hosts = [h for h in (host(u) for u in urls) if h and not any(n in h for n in NOISE)]
        c = collections.Counter(hosts)
        top3 = sum(n for _, n in c.most_common(3)) / max(1, sum(c.values()))
        return {"q": q, "engine": e, "hosts": list(dict.fromkeys(hosts)), "top3_share": round(top3, 2),
                "kinds": dict(collections.Counter(kind(h) for h in dict.fromkeys(hosts)))}

    with cf.ThreadPoolExecutor(6) as ex:
        rows = list(ex.map(run, [(q, e) for q in queries for e in ENGINES]))
    ok = [r for r in rows if "error" not in r]
    trust = collections.Counter(h for r in ok for h in r["hosts"])
    kinds = collections.Counter(k for r in ok for k, n in r["kinds"].items() for _ in range(n))
    sites = {h for r in ok for h in r["hosts"] if kind(h) == "site"}
    by_q = collections.defaultdict(list)
    for r in ok:
        by_q[r["q"]].append(set(r["hosts"]))
    agree = {q: [len(set.intersection(*v)), len(set.union(*v))] for q, v in by_q.items() if len(v) > 1}
    end = w.balance()
    rep = {"run_utc": now(), "city": a.city, "queries": queries, "rows": rows,
           "market": {"answers": len(ok), "distinct_hosts": len(trust), "business_or_other_sites": len(sites),
                      "host_kinds": dict(kinds), "most_trusted": trust.most_common(15),
                      "engine_agreement": agree},
           "ledger": {"balance_start": w.start, "balance_end": end, "spend": w.total, "calls": w.calls, "blocked": w.blocked}}
    (out / "market-index.json").write_text(json.dumps(rep, indent=1))
    md = [f"# AI market index spike: {a.city}, {rep['run_utc']}", "",
          f"Answers read {len(ok)} of {len(rows)}; distinct cited hosts {len(trust)}; spend {w.total:.4f} "
          f"(balance {w.start:.4f} to {end:.4f}).", "", "Cited host kinds (distinct per answer): "
          + ", ".join(f"{k} {n}" for k, n in kinds.most_common()), "",
          "| Query | Engine | Hosts | Top 3 share | Kinds |", "|---|---|---|---|---|"]
    md += [f"| {r['q']} | {r['engine']} | {len(r.get('hosts', []))} | {r.get('top3_share', 'ERR')} | "
           f"{', '.join(f'{k} {n}' for k, n in r.get('kinds', {}).items())} |" for r in rows]
    shared = sum(v[0] for v in agree.values()); union = sum(v[1] for v in agree.values())
    md += ["", f"Engine agreement: {shared} hosts cited by every engine, out of {union} distinct hosts "
           f"across {len(agree)} queries.", ""] + [f"- {q}: {v[0]} shared of {v[1]}" for q, v in agree.items()]
    md += ["", "## Hosts the engines trust most across the market", ""]
    md += [f"- {h}: {n} answers" for h, n in trust.most_common(15)]
    (out / "market-index.md").write_text("\n".join(md) + "\n")
    print("\n".join(md[:5]))


if __name__ == "__main__":
    main()
