#!/usr/bin/env python3
"""AI rival map: who the answer engines cite for each money term, and what they search for behind it.

For every money term in a keywords.md file (Primary rows by default), ask three engines
the bare term: Google AI Mode (DataForSEO SERP ai_mode), Perplexity sonar with web search (DataForSEO
LLM Responses) and ChatGPT (DataForSEO LLM Scraper, web search on). --runs N samples each term and
engine N times, since AI answers vary run to run. Record every cited URL and host, the answer text,
whether the business's own domain is cited, whether its name appears in the answer text, and the
fan-out queries the engine ran. Then rank rival domains by how many terms and engines cite them.

Money guard: the balance is read first (free); a paid call is refused when the
balance minus spend would drop under --floor or the run total would pass --cap. Every call's cost
is logged. Credentials come from DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD and go to curl on stdin.

Usage: ai_rival_map.py --keywords <keywords.md> --domain example.com --name "Example"
       --out <dir> [--all] [--runs 1] [--cap 2.00] [--floor 5.00] [--dry-run]
Writes <out>/rival-map.json and <out>/rival-map.md. Client agnostic: the inputs supply every fact.
"""
import argparse, base64, collections, hashlib, json, os, pathlib, re, subprocess, tempfile, threading, urllib.parse  # noqa: E401
import concurrent.futures as cf
import datetime as dt

BASE = "https://api.dataforseo.com"
ENGINES = {
    "google-ai-mode": ("/v3/serp/google/ai_mode/live/advanced",
                       lambda q: {"keyword": q, "language_code": "en", "location_name": "United States", "device": "desktop"}),
    "perplexity-sonar": ("/v3/ai_optimization/perplexity/llm_responses/live",
                         lambda q: {"user_prompt": q, "model_name": "sonar", "web_search": True}),
    "chatgpt": ("/v3/ai_optimization/chat_gpt/llm_scraper/live/advanced",
                lambda q: {"keyword": q, "language_code": "en", "location_name": "United States", "force_web_search": True}),
}
LINK = re.compile(r"(?<!!)\[[^\]]*\]\((https?://[^)\s]+)\)")  # markdown links, not images
EST = 0.01  # reserved per call before the real cost is known; observed 2026-11-30: 0.004 to 0.006
# Per-endpoint reserves, a little above the observed price (2026-11-30 run), so a run can launch every call at
# once without the cap refusing calls it could afford. Unknown endpoints keep the safe EST.
EST_BY_PATH = {"/v3/serp/google/organic/live/advanced": 0.003, "/v3/serp/google/ai_mode/live/advanced": 0.005,
               "/v3/ai_optimization/perplexity/llm_responses/live": 0.008,
               "/v3/ai_optimization/chat_gpt/llm_scraper/live/advanced": 0.005,
               "/v3/dataforseo_labs/google/ranked_keywords/live": 0.02}


now = lambda: dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731


class Wallet:
    def __init__(self, cap, floor, cache_dir=None, cache_hours=24, timeout=150):
        lg, pw = os.environ.get("DATAFORSEO_LOGIN"), os.environ.get("DATAFORSEO_PASSWORD")
        if not (lg and pw):
            raise SystemExit("no DataForSEO credentials in env")
        self.auth = "Basic " + base64.b64encode(f"{lg}:{pw}".encode()).decode()
        self.cap, self.floor, self.total, self.calls, self.blocked = cap, floor, 0.0, [], []
        self.lock = threading.Lock()
        self.timeout = int(timeout)
        self.cache_dir, self.cache_ttl = (pathlib.Path(cache_dir) if cache_dir else None), cache_hours * 3600
        self.start = self.balance()

    def http(self, method, path, body=None):
        cfg = [f'header = "Authorization: {self.auth}"', 'header = "Content-Type: application/json"',
               f'url = "{BASE}{path}"', f'request = "{method}"']
        tmp = None
        if body is not None:
            fd, tmp = tempfile.mkstemp(suffix=".json")
            os.write(fd, json.dumps(body).encode()); os.close(fd)
            cfg.append(f'data-binary = "@{tmp}"')
        try:
            r = subprocess.run(["curl", "-sS", "-m", str(self.timeout), "-K", "-"], input="\n".join(cfg) + "\n",
                               capture_output=True, text=True)
        finally:
            if tmp:
                os.unlink(tmp)
        if r.returncode:
            raise RuntimeError(f"curl exit {r.returncode}: {r.stderr.strip()[:120]}")
        return json.loads(r.stdout)

    def balance(self):
        return self.http("GET", "/v3/appendix/user_data")["tasks"][0]["result"][0]["money"]["balance"]

    def post(self, name, path, task):
        est = EST_BY_PATH.get(path, EST)
        key = hashlib.sha256(json.dumps([path, task], sort_keys=True).encode()).hexdigest()[:24]
        hit = self.cache_dir / f"{key}.json" if self.cache_dir else None
        if hit and hit.is_file() and dt.datetime.now().timestamp() - hit.stat().st_mtime < self.cache_ttl:
            with self.lock:
                self.calls.append({"name": name, "utc": now(), "cost": 0.0, "status": "cache"})
            return json.loads(hit.read_text())
        with self.lock:
            if self.start - self.total - est < self.floor:
                self.blocked.append({"name": name, "why": f"balance would drop under floor {self.floor:.2f}"}); return None
            if self.total + est > self.cap:
                self.blocked.append({"name": name, "why": f"run cap {self.cap:.2f} reached"}); return None
            self.total += est
        try:
            d = self.http("POST", path, [task])
        except Exception as e:  # noqa: BLE001 (one attempt, no retry loop)
            d = {"status_code": None, "status_message": str(e)[:150], "cost": 0.0}
        cost = float(d.get("cost") or 0.0)
        with self.lock:
            self.total = round(self.total - est + cost, 6)
            self.calls.append({"name": name, "utc": now(), "cost": cost, "status": d.get("status_code")})
        if hit and d.get("status_code") == 20000:  # only a clean answer is reused
            hit.parent.mkdir(parents=True, exist_ok=True)
            hit.write_text(json.dumps(d))
        return d


def money_terms(path, all_rows):
    out = []
    for line in pathlib.Path(path).read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 3 and cells[0] and cells[0] not in ("Term",) and not set(cells[0]) <= set("-: "):
            if all_rows or cells[2].lower() == "primary":
                out.append({"term": cells[0], "owner": cells[1].strip("`")})
    return out


def host(u):
    h = urllib.parse.urlparse(u or "").netloc.lower()
    return h[4:] if h.startswith("www.") else h


def parse(engine, d):
    """Return (answer text, cited urls, fan-out queries) from one engine response."""
    res = ((d.get("tasks") or [{}])[0].get("result") or [{}])[0] or {}
    text, urls, fan = "", [], []
    if engine == "google-ai-mode":
        for it in res.get("items") or []:
            text += it.get("markdown") or ""
            urls += [r.get("url") for r in it.get("references") or []]
            urls += LINK.findall(it.get("markdown") or "")
    elif engine == "chatgpt":
        text = res.get("markdown") or "".join(it.get("markdown") or "" for it in res.get("items") or [])
        urls += LINK.findall(text)
        for src in [res, *(res.get("items") or [])]:
            urls += [x.get("url") for k in ("sources", "search_results", "items") for x in src.get(k) or []
                     if isinstance(x, dict) and x.get("type") != "chat_gpt_text"]
        fan = [q if isinstance(q, str) else json.dumps(q) for q in res.get("fan_out_queries") or []]
    else:
        for it in res.get("items") or []:
            for s in it.get("sections") or []:
                text += s.get("text") or ""
                urls += [a.get("url") for a in s.get("annotations") or []]
        urls += [r.get("url") for r in res.get("search_results") or [] if isinstance(r, dict)]
        fan = [q if isinstance(q, str) else json.dumps(q) for q in res.get("fan_out_queries") or []]
    return text, [u for u in dict.fromkeys(urls) if u and "images.openai.com" not in u], fan


def main():
    ap = argparse.ArgumentParser()
    for f in ("--keywords", "--domain", "--name", "--out"):
        ap.add_argument(f, required=True)
    ap.add_argument("--all", action="store_true"); ap.add_argument("--dry-run", action="store_true")
    for f, v in (("--runs", 1), ("--cap", 2.00), ("--floor", 5.00)):
        ap.add_argument(f, type=type(v), default=v)
    a = ap.parse_args()
    terms = money_terms(a.keywords, a.all)
    jobs = [(t, e, i) for t in terms for e in ENGINES for i in range(1, a.runs + 1)]
    print(f"{len(terms)} terms x {len(ENGINES)} engines x {a.runs} runs = {len(jobs)} calls, reserve {len(jobs) * EST:.2f}")
    if a.dry_run:
        print(json.dumps(terms, indent=1)); return
    w = Wallet(a.cap, a.floor)
    print(f"balance start {w.start:.4f}, cap {a.cap:.2f}, floor {a.floor:.2f}")
    own, name = host("https://" + a.domain), a.name.lower()
    out = pathlib.Path(a.out); (out / "raw").mkdir(parents=True, exist_ok=True)

    def run(job):
        t, e, i = job
        slug = re.sub(r"[^a-z0-9]+", "-", t["term"].lower()).strip("-") + f".{e}.{i}"
        path, body = ENGINES[e]
        d = w.post(slug, path, body(t["term"]))
        if d is None:
            return {"term": t["term"], "engine": e, "run": i, "error": "blocked by money guard"}
        (out / "raw" / f"{slug}.json").write_text(json.dumps(d))
        if d.get("status_code") != 20000 or (d.get("tasks") or [{}])[0].get("status_code") != 20000:
            return {"term": t["term"], "engine": e, "run": i, "error": d.get("status_message") or "task failed"}
        text, urls, fan = parse(e, d)
        hosts = list(dict.fromkeys(host(u) for u in urls))
        return {"term": t["term"], "owner": t["owner"], "engine": e, "run": i, "cited_own": own in hosts,
                "named": name in text.lower(), "cited_hosts": hosts, "cited_urls": urls, "fan_out": fan,
                "answer": text[:6000]}

    with cf.ThreadPoolExecutor(6) as ex:
        rows = list(ex.map(run, jobs))
    rivals = collections.defaultdict(set)
    for r in rows:
        for h in r.get("cited_hosts", []):
            if h != own:
                rivals[h].add((r["term"], r["engine"]))
    top = sorted(rivals.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:25]
    end = w.balance()
    led = {"balance_start": w.start, "balance_end": end, "logged_total": w.total, "calls": w.calls, "blocked": w.blocked}
    rep = {"run_utc": now(), "domain": own, "name": a.name, "rows": rows, "ledger": led,
           "rivals": [{"host": h, "hits": len(s), "terms": sorted({x[0] for x in s})} for h, s in top]}
    (out / "rival-map.json").write_text(json.dumps(rep, indent=1))
    ok = [r for r in rows if "error" not in r]
    md = [f"# AI rival map for {own}, {rep['run_utc']}", "",
          f"Answers read: {len(ok)} of {len(rows)}. Own domain cited in {sum(r['cited_own'] for r in ok)}; "
          f"name in answer text in {sum(r['named'] for r in ok)}. Spend {w.total:.4f} (balance {w.start:.4f} to {end:.4f}).", "",
          "| Term | Engine | Run | Own cited | Named | Cited hosts |", "|---|---|---|---|---|---|"]
    md += [f"| {r['term']} | {r['engine']} | {r['run']} | {r.get('cited_own', 'ERR')} | {r.get('named', 'ERR')} | "
           f"{len(r.get('cited_hosts', []))} |" for r in rows]
    md += ["", "## Rival hosts cited most (term and engine pairs)", ""]
    md += [f"- {x['host']}: {x['hits']} ({', '.join(x['terms'][:4])})" for x in rep["rivals"]]
    md += ["", "## Fan-out queries the engines ran", ""]
    fans = [f"- {r['term']}: {'; '.join(r['fan_out'][:6])}" for r in ok if r.get("fan_out")]
    md += fans or ["- none returned by these engines this run"]
    (out / "rival-map.md").write_text("\n".join(md) + "\n")
    print("\n".join(md[:4])); print(f"spend {w.total:.4f}, blocked {len(w.blocked)}")


if __name__ == "__main__":
    main()
