#!/usr/bin/env python3
"""Prospect X-ray: does AI name this business? One command, one page a salesperson can read.

Terms: --terms, or found free from the home page (title, H1, H2, meta, nav) plus one small DataForSEO
Labs ranked_keywords call (--no-labs skips). Per term: Google AI Mode and Perplexity (ai_rival_map
ENGINES) and one Google organic top 10. Money only through ai_rival_map.Wallet. Client agnostic.
Usage: prospect_xray.py --domain example.com [--name "Brand"] [--terms "t1,t2"] --out <dir>
       [--max-terms 4] [--cap 0.10] [--floor 5.00] [--location "United States"] [--no-labs]
       [--engines google-ai-mode,perplexity-sonar,chatgpt] [--cache-dir DIR] [--call-timeout 45] [--cache-hours 24]  (a repeat run inside the window reuses clean answers at $0)
One slow engine answer cannot hold the page: a call past --call-timeout seconds shows "no data" for that cell
(DataForSEO may still bill it; the ledger records the attempt). Writes <out>/xray.json and <out>/xray.html (inline CSS, no external assets)."""
import argparse, collections, concurrent.futures as cf, html, json, pathlib, re, sys, time, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ai_rival_map import ENGINES, Wallet, host, now, parse  # noqa: E402

LABS = "/v3/dataforseo_labs/google/ranked_keywords/live"
ORGANIC = "/v3/serp/google/organic/live/advanced"
NOUNS = set("consultant consultants consulting consultancy services service agency company firm experts expert "
            "specialist specialists implementation integration automation training development design repair "
            "installation contractor contractors lawyer attorney attorneys dentist clinic coach coaching "
            "management marketing seo software solutions provider studio shop store cleaning plumber roofing "
            "therapy therapist doctor salon builder builders accountant accounting audit assessment".split())
STOP = set("a an the and or with is are our your we you from of to in on at by for that this it its short "
           "home about contact blog login menu more learn get started book call now free work resources".split())
TAIL = STOP | {"nationwide", "near", "me", "today", "online"}
SPLIT = re.compile("[|:;,.!?()\\[\\]/" + chr(0x2013) + chr(0x2014) + r"]+|\s(?:is|are|an|a|with|and|the|from|by|our|your|we|that)\s")
PLATFORMS = {"youtube.com", "reddit.com", "wikipedia.org", "en.wikipedia.org", "linkedin.com", "google.com",
             "medium.com", "facebook.com", "instagram.com", "quora.com", "x.com", "twitter.com"}
DIRECTORIES = {"clutch.co", "g2.com", "upcity.com", "yelp.com", "designrush.com", "goodfirms.co",
               "sortlist.com", "bbb.org", "thumbtack.com", "angi.com", "expertise.com", "capterra.com"}

junk = lambda h: "." not in h or any(x in h for x in ("google", "gstatic", "dataforseo"))  # noqa: E731
plat = lambda h: any(h == p or h.endswith("." + p) for p in PLATFORMS)  # noqa: E731
TAGS = {k: re.compile(rf"<{k}\b[^>]*>(.*?)</{k}>", re.S | re.I) for k in ("title", "h1", "h2", "nav", "header")}
META = re.compile(r"<meta[^>]+(?:name|property)=[\"'](?:og:)?description[\"'][^>]*>", re.I)

def fetch_home(domain):
    """Title, meta description, h1, h2 and link text inside nav or header, from the live home page."""
    req = urllib.request.Request("https://" + domain, headers={"User-Agent": "Mozilla/5.0 (compatible; prospect-xray)"})
    try:
        raw = urllib.request.urlopen(req, timeout=20).read(2_000_000).decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001 (a dead home page still gets a report from labs or --terms)
        return {"error": [str(e)[:120]]}
    txt = lambda x: " ".join(html.unescape(re.sub(r"<[^>]+>", " ", x)).split())
    out = {k: [txt(m) for m in TAGS[k].findall(raw)] for k in ("title", "h1", "h2")}
    out["meta"] = [html.unescape(m.group(1)) for t in META.findall(raw) for m in [re.search(r"content=[\"']([^\"']*)", t)] if m]
    out["nav"] = [txt(x) for k in ("nav", "header") for blk in TAGS[k].findall(raw) for x in re.findall(r"<a\b[^>]*>(.*?)</a>", blk, re.S)]
    return {k: list(dict.fromkeys(x for x in v if x)) for k, v in out.items()}

def phrases(text, brand):
    """Short commercial phrases (2 to 5 words, at least one service noun) in a run of text."""
    out = []
    for chunk in SPLIT.split(" " + text.lower() + " "):
        w = [x for x in re.sub(r"[^a-z0-9& ]+", " ", chunk or "").split() if x not in brand]
        while w and w[0] in STOP:
            w.pop(0)
        idx = [i for i, x in enumerate(w) if x in NOUNS]
        if idx and len(w) > 5:
            w = w[:max(idx[-1] + 4, idx[0] + 1)]
        while w and w[-1] in TAIL:
            w.pop()
        if idx and 2 <= len(w) <= 5:
            out.append(" ".join(w))
    return out

def discover(page, labs, brand, n):
    """Score page phrases by where they sit, add non-brand ranked keywords, drop near duplicates."""
    score = collections.Counter()
    for k, wt in (("title", 3), ("h1", 3), ("meta", 2), ("nav", 1), ("h2", 1)):
        for t in page.get(k, []):
            score.update({ph: wt for ph in set(phrases(t, brand))})
    nouns = {w for ph in score for w in ph.split()} & NOUNS or NOUNS
    for kw, vol in labs:
        ws = [x for x in kw.replace("near me", "").split() if x not in TAIL or x == "for"]; kw = " ".join(ws)
        if not any(b in kw.replace(" ", "") for b in brand) and set(ws) & nouns and 2 <= len(ws) <= 6:
            score[kw] += 2 + min(vol, 5000) / 2500
    picked = []
    for ph, _ in score.most_common():
        if not any(ph in p or p in ph for p in picked):
            picked.append(ph)
    return picked[:n]

result = lambda d: ((((d or {}).get("tasks") or [{}])[0].get("result") or [{}])[0]) or {}  # noqa: E731
def organic(d, own):  # result urls can be google.com/goto links: then the breadcrumb names the host
    hs = [(int(i.get("rank_group") or 0), host(i.get("url")) if not junk(host(i.get("url"))) else
           host((i.get("breadcrumb") or "").split(" ")[0])) for i in result(d).get("items") or [] if i.get("type") == "organic"]
    return {"position": next((r for r, h in hs if h == own), None), "top": [h for _, h in hs[:10]]}

def moves(t, own_name):
    dirs = [h for h in t["all_hosts"] if h in DIRECTORIES]
    pl = [h for h in t["all_hosts"] if plat(h)]
    pos, term = t["organic"]["position"], t["term"]
    m = [(pos is None and "error" not in t["organic"], f'Get one page that owns "{term}" into the top 10: exact phrase in title, H1, first sentence.'),
         (bool(pos) and pos > 3, f'Lift the page at Google #{pos} for "{term}": answer it in the first 50 words, add an FAQ.'),
         (t["named_in"] < len(ENGINES), f'Write "{own_name} is a ..." in plain words on that page so AI can quote who you are.'),
         (bool(dirs), f'Get listed and reviewed on {", ".join(dirs[:2])}: the AI answers pull from there.'),
         (bool(pl), f'Show up where AI reads for this term: {", ".join(pl[:2])} (a post, a video, a thread answer).'),
         (bool(t["rivals"]), f'Publish a fair comparison page ("{own_name} vs {(t["rivals"] or [""])[0]}") with prices and proof.'),
         (True, "Add Organization and Service schema plus a named case study with a real number.")]
    return [x for ok, x in m if ok][:3]

def score_term(t, res, own, name):
    r, hosts = {"term": t, "engines": {}, "organic": {"position": None, "top": []}}, collections.Counter()
    for tt, e, d in res:
        ok = d and d.get("status_code") == 20000 and (d.get("tasks") or [{}])[0].get("status_code") == 20000
        if tt != t:
            continue
        if e == "google-organic":
            r["organic"] = organic(d, own) if ok else {"position": None, "top": [], "error": "no data"}
            hosts.update(h for h in r["organic"]["top"][:3] if h != own)
        elif not ok:
            r["engines"][e] = {"error": (d or {}).get("status_message") or "blocked by money guard"}
        else:
            text, urls, _ = parse(e, d)
            cited = [h for h in dict.fromkeys(host(u) for u in urls) if not junk(h)]
            r["engines"][e] = {"named": bool(name) and name.lower() in text.lower(), "cited": own in cited,
                               "cited_hosts": [h for h in cited if h != own][:12]}
            hosts.update(h for h in cited if h != own)
    r["named_in"] = sum(1 for v in r["engines"].values() if v.get("named") or v.get("cited"))
    r["all_hosts"] = [h for h, _ in hosts.most_common()]
    r["rivals"] = [h for h in r["all_hosts"] if not plat(h) and h not in DIRECTORIES][:5]
    return r

def main():
    ap = argparse.ArgumentParser()
    for f, kw in (("--domain", {"required": True}), ("--name", {"default": ""}), ("--terms", {"default": ""}),
                  ("--out", {"required": True}), ("--max-terms", {"type": int, "default": 4}),
                  ("--cap", {"type": float, "default": 0.10}), ("--floor", {"type": float, "default": 5.00}),
                  ("--location", {"default": "United States"}), ("--no-labs", {"action": "store_true"}),
                  ("--cache-dir", {"default": ""}), ("--engines", {"default": ",".join(ENGINES)}),
                  ("--call-timeout", {"type": int, "default": 45}), ("--cache-hours", {"type": float, "default": 24.0})):
        ap.add_argument(f, **kw)
    a = ap.parse_args()
    engines = [e.strip() for e in a.engines.split(",") if e.strip()]
    if not engines or any(e not in ENGINES for e in engines):  # a typo must not fall back to every paid engine
        raise SystemExit(f"--engines takes a comma list of: {', '.join(ENGINES)}")
    t0, own = time.time(), host("https://" + a.domain)
    brand = {own.split(".")[0]} | {w for w in re.findall(r"[a-z0-9]+", a.name.lower()) if w not in NOUNS | STOP | {"ai"}}
    w = Wallet(a.cap, a.floor, a.cache_dir or None, a.cache_hours, a.call_timeout); print(f"balance start {w.start:.4f}, cap {a.cap:.2f}, floor {a.floor:.2f}")
    page, labs, source = {}, [], "--terms"
    terms = [t.strip().lower() for t in a.terms.split(",") if t.strip()][:5]
    if not terms:
        with cf.ThreadPoolExecutor(2) as ex:
            fp = ex.submit(fetch_home, own)
            fl = None if a.no_labs else ex.submit(w.post, "ranked-keywords", LABS, {
                "target": own, "location_name": a.location, "language_code": "en", "limit": 30,
                "order_by": ["keyword_data.keyword_info.search_volume,desc"]})
            page, d = fp.result(), (fl.result() if fl else None)
        for it in result(d).get("items") or []:
            kd = it.get("keyword_data") or {}
            labs.append((kd.get("keyword") or "", (kd.get("keyword_info") or {}).get("search_volume") or 0))
        terms, source = discover(page, labs, brand, max(3, min(a.max_terms, 5))), "home page + ranked keywords"
    print(f"terms ({source}): {terms}")
    if not terms:
        raise SystemExit("no money terms found on the home page or in ranked keywords; pass --terms")
    jobs = [(t, e, *ENGINES[e]) for t in terms for e in engines]
    jobs += [(t, "google-organic", ORGANIC, lambda q: {"keyword": q, "language_code": "en", "depth": 10,
              "location_name": a.location, "device": "desktop"}) for t in terms]
    with cf.ThreadPoolExecutor(min(len(jobs), 20)) as ex:  # every call at once: per-endpoint reserves fit the cap together
        call = lambda j: (j[0], j[1], w.post(f"{j[0]}.{j[1]}", j[2], j[3](j[0])))  # noqa: E731
        res = list(ex.map(call, jobs))
    rows = [score_term(t, res, own, a.name) for t in terms]
    for r in rows:
        r["moves"] = moves(r, a.name or own)
    answers = sum(1 for r in rows for v in r["engines"].values() if "error" not in v)
    top = [h for h, _ in collections.Counter(h for r in rows for h in r["rivals"]).most_common(3)]
    head = (f"Named in {sum(r['named_in'] for r in rows)} of {answers} AI answers. "
            f"Rivals named instead: {', '.join(top) or 'none found'}.")
    end, wall = w.balance(), round(time.time() - t0, 1)
    rep = {"run_utc": now(), "domain": own, "name": a.name, "headline": head, "terms_source": source,
           "page_signals": {k: page.get(k, [])[:6] for k in ("title", "h1", "meta", "nav", "error")},
           "labs_keywords": labs[:30], "terms": rows, "wall_seconds": wall,
           "ledger": {"balance_start": w.start, "balance_end": end, "spend": round(w.total, 4),
                      "calls": w.calls, "blocked": w.blocked}}
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "xray.json").write_text(json.dumps(rep, indent=1))
    (out / "xray.html").write_text(render(rep))
    print(head); print(f"wall {wall}s, spend {w.total:.4f} (balance {w.start:.4f} to {end:.4f}), blocked {len(w.blocked)}")

CSS = ("body{font:15px/1.4 system-ui,sans-serif;margin:24px;color:#111;background:#fafaf7}h1{font-size:26px;margin:0 0 4px}"
       ".s{color:#555;margin:0 0 18px}.g{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}"
       ".c{background:#fff;border:1px solid #ddd;border-radius:8px;padding:12px}.c h3{margin:0 0 6px;font-size:17px}"
       ".c ul{list-style:none;padding:0;margin:0 0 6px}.y{color:#0a7a2f}.n{color:#b3261e}.r{color:#333;margin:4px 0}"
       ".c ol{padding-left:18px;margin:6px 0 0;font-size:14px}footer{margin-top:16px;color:#777;font-size:12px}")

def render(rep):
    e, cards = html.escape, []
    yes = lambda v: '<b class="y">Yes</b>' if v else '<b class="n">No</b>'
    for r in rep["terms"]:
        eng = "".join(f"<li>{e(k)}: {'no data' if 'error' in v else yes(v.get('named') or v.get('cited'))}</li>"
                      for k, v in r["engines"].items())
        pos = r["organic"].get("position")
        cards.append(f"<div class=c><h3>{e(r['term'])}</h3><ul>{eng}<li>Google top 10: "
                     f"{'#' + str(pos) if pos else 'no data' if 'error' in r['organic'] else '<b class=n>not in top 10</b>'}</li></ul>"
                     f"<p class=r>Cited instead: {e(', '.join(r['rivals'][:4]) or 'none')}</p>"
                     f"<ol>{''.join('<li>' + e(m) + '</li>' for m in r['moves'])}</ol></div>")
    return (f"<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width'>"
            f"<title>AI X-ray: {e(rep['domain'])}</title><style>{CSS}</style></head><body>"
            f"<h1>{e(rep['headline'])}</h1><p class=s>{e(rep['name'] or rep['domain'])} ({e(rep['domain'])}). "
            "Each money term asked as-is of Google AI Mode and Perplexity, plus Google's top 10. "
            f"Terms from: {e(rep['terms_source'])}.</p><div class=g>{''.join(cards)}</div>"
            f"<footer>Run {e(rep['run_utc'])}. {rep['wall_seconds']}s, data cost ${rep['ledger']['spend']:.4f}. "
            "One sample per engine; AI answers vary run to run.</footer></body></html>\n")

if __name__ == "__main__":
    main()
