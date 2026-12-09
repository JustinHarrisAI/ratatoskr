#!/usr/bin/env python3
"""Citation hunter: for each money term, the cited spot in AI answers the business is closest to winning.

Reads a rival-map.json from ai_rival_map.py (or runs the map first when --map is missing and
--keywords is given). For every term, every rival URL the engines cited is scored against the
business's owner page for that term. All inputs past the map are free: plain HTTP page fetches and
Search Console (GSC_SERVICE_ACCOUNT_JSON, query dimension, last 28 days).

Closest-slot score, 0 to 100 = weights W over five parts, each 0 to 1. cover: TF-IDF cosine of the
owner page with the answers that cite the URL (the engine's claims; cosine 0.4 or more counts 1).
fit: same cosine against the rival page. weak: 1 minus the rival's share of samples and engines
citing it, blended with depth (a thinner page is easier to beat), scaled by fit (an off-topic page
is no slot the owner page can take, however loose its grip; unreadable pages count half fit). kind: how
directly an owner page replaces that page type (KIND_EASE). rank: Google organic for the term from
Search Console (top 10 1.0, 20 0.7, 50 0.4, any impressions 0.2), since engines lean on ranked pages.
Best URL per term = the weakest cited rival to displace. Gap phrases: 2 and 3 word phrases from those
answers (rival page phrases first) the owner page lacks. No paid call here; the map's Wallet guards spend.

Usage: citation_hunter.py --map <dir>/rival-map.json --domain example.com --out <dir>
       [--keywords <brain>/work/seo/keywords.md --name "Example" --runs 2 --cap 0.50] [--gsc-property P]
Writes <out>/citation-hunt.json and <out>/citation-hunt.md. Client agnostic: the Brain supplies every fact.
"""
import argparse, collections, html, json, math, os, pathlib, re, subprocess, sys, urllib.request  # noqa: E401
import concurrent.futures as cf
import datetime as dt

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from ai_rival_map import host, now  # noqa: E402

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
STOP = set(("a an the and or of to in for on with by at from as is are be been this that these those it its your you "
            "we our us they their can will may how what which who why when where do does not no more most also "
            "into than then so if but all any each such via per about over get use using used one two new").split())
W = {"cover": 0.30, "fit": 0.20, "weak": 0.25, "kind": 0.10, "rank": 0.15}
KIND_EASE = {"vendor": 1.0, "article": 0.8, "list": 0.6, "social": 0.6, "forum": 0.4, "reference": 0.3, "video": 0.2}

def fetch(url):
    """Visible text of one page, or "" when it cannot be read (one attempt, 15 s)."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html"})
        with urllib.request.urlopen(req, timeout=15) as r:
            raw = "" if "html" not in (r.headers.get("Content-Type") or "html") else r.read(3_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace")
    except Exception:  # noqa: BLE001
        return ""
    raw = re.sub(r"(?is)<(script|style|noscript|svg|nav|footer|form)\b.*?</\1>", " ", raw)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", raw))).strip()

def toks(text):
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)|https?://\S+", r" \1 ", (text or "").lower())  # drop link and image urls
    return [w for w in re.findall(r"[a-z0-9][a-z0-9+#.-]*[a-z0-9+#]|[a-z0-9]", text) if len(w) <= 25]

def phrases(text):
    t = toks(text)
    gs = [t[i:i + n] for n in (2, 3) for i in range(len(t) - n + 1)]
    return {" ".join(g) for g in gs if g[0] not in STOP and g[-1] not in STOP
            and not all(w.isdigit() for w in g) and len(" ".join(g)) > 6}

def bag(text):
    t = [w for w in toks(text) if w not in STOP and len(w) > 2]
    return collections.Counter(t + [f"{a} {b}" for a, b in zip(t, t[1:])])

def cosine(a, b, idf):
    va, vb = ({k: v * idf.get(k, 1.0) for k, v in x.items()} for x in (a, b))
    dot = sum(v * vb.get(k, 0.0) for k, v in va.items())
    na, nb = math.sqrt(sum(v * v for v in va.values())), math.sqrt(sum(v * v for v in vb.values()))
    return dot / (na * nb) if na and nb else 0.0

def kind(url):
    h, p = host(url), url.lower()
    for k, rx in (("video", r"youtube\.|youtu\.be|vimeo\.|tiktok\."), ("forum", r"reddit\.|quora\.|stack|^community\.|^forum"),
                  ("social", r"linkedin\.|medium\.com|substack\.|facebook\.|^x\.com|twitter\."),
                  ("reference", r"wikipedia\.|\.gov$|\.edu$")):
        if re.search(rx, h):
            return k
    if re.search(r"clutch\.co|g2\.com|upwork\.|goodfirms\.|designrush\.|sortlist\.|yelp\.|expertise\.com", h) or \
            re.search(r"best-|top-\d|/top\d|alternatives|-vs-|directory|/companies|/agencies|/list", p):
        return "list"
    return "article" if re.search(r"/blog|/news|/insights|/articles?/|/resources|/guide", p) else "vendor"

def gsc_ranks(props, terms):
    """{term: {position, impressions, query}} from Search Console, best matching query per term."""
    raw = os.environ.get("GSC_SERVICE_ACCOUNT_JSON", "")
    if not raw:
        return None, "GSC_SERVICE_ACCOUNT_JSON not set"
    from google.oauth2 import service_account; from google.auth.transport.requests import AuthorizedSession  # noqa: E702
    info = json.loads(raw) if raw.strip().startswith("{") else json.loads(pathlib.Path(raw).read_text())
    s = AuthorizedSession(service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/webmasters.readonly"]))
    end = dt.date.today() - dt.timedelta(days=2)
    body = {"startDate": str(end - dt.timedelta(days=27)), "endDate": str(end), "dimensions": ["query"], "rowLimit": 25000}
    for p in props:
        r = s.post(f"https://www.googleapis.com/webmasters/v3/sites/{urllib.request.quote(p, safe='')}/searchAnalytics/query", json=body)
        if r.status_code == 200:
            rows, out = r.json().get("rows", []), {}
            for t in terms:
                m = [x for x in rows if x["keys"][0] == t] or [x for x in rows if t in x["keys"][0]]
                if m:
                    b = min(m, key=lambda x: x["position"])
                    out[t] = {"position": round(b["position"], 1), "impressions": sum(x["impressions"] for x in m), "query": b["keys"][0]}
            return out, f"{p}, {body['startDate']} to {body['endDate']}, {len(rows)} queries"
    return None, f"Search Console refused {', '.join(props)}"

def rank_part(g):
    return 0.0 if not g else next(v for lim, v in ((10, 1.0), (20, 0.7), (50, 0.4), (1e9, 0.2)) if g["position"] <= lim)

def main():
    ap = argparse.ArgumentParser()
    [ap.add_argument(f, required=True) for f in ("--map", "--domain", "--out")]
    ap.add_argument("--keywords"); ap.add_argument("--name"); ap.add_argument("--gsc-property", action="append")
    [ap.add_argument(f, type=type(v), default=v) for f, v in (("--runs", 1), ("--cap", 2.00), ("--floor", 5.00))]
    a = ap.parse_args()
    mp, out = pathlib.Path(a.map), pathlib.Path(a.out)
    if not mp.exists() and not (a.keywords and a.name):
        raise SystemExit("no map: pass --keywords and --name to run ai_rival_map.py first")
    if not mp.exists():
        subprocess.run([sys.executable, str(HERE / "ai_rival_map.py"), "--keywords", a.keywords, "--domain", a.domain,
                        "--name", a.name, "--out", str(mp.parent), "--runs", str(a.runs), "--cap", str(a.cap),
                        "--floor", str(a.floor)], check=True)
    rm, own = json.loads(mp.read_text()), host("https://" + a.domain)
    rows = [r for r in rm["rows"] if "error" not in r and r.get("answer") is not None]
    terms, owners = list(dict.fromkeys(r["term"] for r in rows)), {r["term"]: r["owner"] for r in rows}
    cites = collections.defaultdict(lambda: collections.defaultdict(list))
    for i, r in enumerate(rows):
        for u in r.get("cited_urls") or []:
            u = re.sub(r"[?&]utm_[^&]*$|utm_[^&]*&", "", u.split("#")[0])
            if host(u) and host(u) != own:
                cites[r["term"]][u].append(i)
    urls = {f"https://{own}{o}" for o in owners.values()} | {u for t in cites.values() for u in t}
    out.mkdir(parents=True, exist_ok=True)
    cache = out / "pages-cache.json"  # page text from an earlier run; delete it for fresh fetches
    got = json.loads(cache.read_text()) if cache.exists() else {}
    todo = [u for u in urls if not got.get(u)]  # pages unreadable last time get one more try
    with cf.ThreadPoolExecutor(16) as ex:
        got.update(zip(todo, ex.map(fetch, todo)))
    cache.write_text(json.dumps(got)); page = {u: got[u] for u in urls}
    docs = [bag(x) for x in list(page.values()) + [r["answer"] for r in rows] if x is not None]
    df = collections.Counter(k for d in docs for k in d)
    idf = {k: math.log((1 + len(docs)) / (1 + v)) + 1 for k, v in df.items()}
    props = a.gsc_property or [f"sc-domain:{own}", f"https://{own}/"]
    try:
        ranks, gsc_note = gsc_ranks(props, terms)
    except Exception as e:  # noqa: BLE001
        ranks, gsc_note = None, f"Search Console error: {str(e)[:100]}"
    sc = lambda c: min(1.0, c / 0.4)  # noqa: E731
    result = []
    for t in terms:
        ownurl = f"https://{own}{owners[t]}"
        otext = page.get(ownurl, ""); obag, ophr, owords, olow = bag(otext), phrases(otext), len(toks(otext)), otext.lower()
        samples = [i for i, r in enumerate(rows) if r["term"] == t]
        engines, g, cands = {rows[i]["engine"] for i in samples}, (ranks or {}).get(t), []
        for u, idx in cites[t].items():
            ptext, ans = page.get(u, ""), " ".join(rows[i]["answer"] for i in idx)
            k, rwords = kind(u), len(toks(ptext))
            grip = 0.5 * len(set(idx)) / len(samples) + 0.5 * len({rows[i]["engine"] for i in idx}) / len(engines)
            depth = min(1.0, owords / rwords) if rwords >= 150 else 0.5
            fit = sc(cosine(obag, bag(ptext), idf)) if rwords >= 150 else 0.0
            parts = {"cover": sc(cosine(obag, bag(ans), idf)), "fit": fit,
                     "weak": (0.6 * (1 - grip) + 0.4 * depth) * (0.5 + 0.5 * (fit if rwords >= 150 else 0.5)), "kind": KIND_EASE[k], "rank": rank_part(g)}
            score = round(100 * sum(W[x] * v for x, v in parts.items()))
            aphr, rphr = collections.Counter(p for i in set(idx) for p in phrases(rows[i]["answer"])), phrases(ptext)
            brand = re.sub(r"[^a-z]", "", host(u).split(".")[0])  # rival's own name is not a gap
            gaps = sorted((p for p in aphr if p not in ophr and p not in olow and not any(len(w) > 3 and w in brand for w in p.split())),
                          key=lambda p: (-(p in rphr), -aphr[p], -len(p)))[:8]
            why = (f"cited in {len(set(idx))} of {len(samples)} answers ({', '.join(sorted({rows[i]['engine'] for i in idx}))}); "
                   f"{k} page, {'unreadable' if rwords < 150 else f'{rwords} words'} vs owner {owords}; "
                   f"answer overlap {parts['cover']:.2f}, page fit {parts['fit']:.2f}")
            cands.append({"url": u, "host": host(u), "kind": k, "score": score, "parts": {x: round(v, 3) for x, v in parts.items()},
                          "cited_in": len(set(idx)), "rival_words": rwords, "why": why, "gap_phrases": gaps})
        cands.sort(key=lambda c: (-c["score"], c["cited_in"]))
        seen = {cands[0]["host"]} if cands else set()
        ups = [c for c in cands[1:] if not (c["host"] in seen or seen.add(c["host"]))][:3]
        result.append({"term": t, "owner_page": ownurl, "owner_words": owords, "samples": len(samples),
                       "own_cited_in": sum(rows[i]["cited_own"] for i in samples), "named_in": sum(rows[i]["named"] for i in samples),
                       "google": g, "target": cands[0] if cands else None, "runners_up": ups,
                       "rivals_scored": len(cands)})
    unread = sum(1 for u, x in page.items() if not x)
    rep = {"run_utc": now(), "domain": own, "map_run_utc": rm.get("run_utc"), "weights": W, "kind_ease": KIND_EASE,
           "gsc": gsc_note, "pages_fetched": len(page), "pages_unreadable": unread, "map_ledger": rm.get("ledger"), "terms": result}
    (out / "citation-hunt.json").write_text(json.dumps(rep, indent=1))
    md = [f"# Citation hunt for {own}, {rep['run_utc']}", "",
          f"Map run {rep['map_run_utc']}: {len(rows)} answers over {len(terms)} terms. Pages fetched {len(page)}, "
          f"unreadable {unread}. Search Console: {gsc_note}.", "",
          "| Term | Score | Target to displace | Kind | Own cited | Google |", "|---|---|---|---|---|---|"]
    for r in sorted(result, key=lambda r: -(r["target"] or {"score": -1})["score"]):
        tg, gg = r["target"] or {}, r["google"]
        md.append(f"| {r['term']} | {tg.get('score', '-')} | {tg.get('url', 'none cited')} | {tg.get('kind', '-')} | "
                  f"{r['own_cited_in']} of {r['samples']} | {gg['position'] if gg else 'not ranking'} |")
    for r, tg in ((r, r["target"]) for r in result):
        if tg:
            md += ["", f"## {r['term']} (owner {r['owner_page']})", "", f"- Target: {tg['url']} (score {tg['score']})",
                   f"- Why: {tg['why']}", f"- Gap phrases the owner page lacks: {'; '.join(tg['gap_phrases']) or 'none found'}",
                   f"- Runners up: {', '.join(f'{c['host']} {c['score']}' for c in r['runners_up']) or 'none'}"]
    (out / "citation-hunt.md").write_text("\n".join(md) + "\n")
    print("\n".join(md[:6 + len(result) + 2]))


if __name__ == "__main__":
    main()
