#!/usr/bin/env python3
"""Answer engine simulator: how likely an answer engine is to cite a page for a term, against its real rivals.
Labels: answers saved by ai_rival_map.py (<raw>/<term-slug>.<engine>.json). Perplexity: retrieved search results,
cited when the answer marks [n]. Google AI Mode: cited references vs Google organic top 10 not cited (one SERP call
per term via ai_rival_map's Wallet, --serp). Pages are cut into passages and scored as a retriever would: BM25 plus
dense embeddings (BAAI/bge-small-en-v1.5, local CPU) over the term and 3 paraphrases, answer claim coverage, and
extractability (answer-first opening, headings, lists, term in title), z-scored per pool. Logistic regression is
judged leave-one-term-out (AUC, precision at k), also without claim features (they partly restate the label).
Fit:      answer_sim.py --keywords <keywords.md> --domain example.com --raw <rival-map>/raw --out <dir>
          [--serp --cap 0.25 --floor 5.00 | --refit]   (--refit reuses the last fit's pools: no spend)
Rehearse: answer_sim.py --out <dir> --term "<term>" --candidate <draft.html|.md|URL>  (score a draft before it ships)
Writes <out>/answer-sim.json, answer-sim.md and a page cache <out>/pages.json. Client agnostic.
"""
import argparse, concurrent.futures as cf, json, math, pathlib, re, sys
import numpy as np, requests
from bs4 import BeautifulSoup
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ai_rival_map import Wallet, host, money_terms, now  # noqa: E402

FEATS = ["bm25", "dense", "claim_cover", "claim_mean", "answer_first", "headings", "lists", "title_hit", "ret_rank", "host_prior"]
PAGE_FEATS = 8  # the first eight come from the page; ret_rank from the engine's retrieval order; host_prior from other terms
SERP, TOK, _EMB = "/v3/serp/google/organic/live/advanced", re.compile(r"[a-z0-9]+"), {}

def embed(texts):
    if "m" not in _EMB:
        _EMB["m"] = __import__("fastembed").TextEmbedding("BAAI/bge-small-en-v1.5", threads=2)
    new = [t for t in dict.fromkeys(texts) if t not in _EMB]
    for t, v in zip(new, _EMB["m"].embed(new, batch_size=16)):
        _EMB[t] = v / max(np.linalg.norm(v), 1e-9)
    return np.array([_EMB[t] for t in texts]) if texts else np.zeros((0, 384))
def claims(answer):
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", answer or ""))
    s, out = re.sub(r"\[\d+\]|`|\[Highlight (start|end)\]|https?://\S+|[*#>|]", " ", s), []
    for p in re.split(r"(?<=[.!?])\s+|\n+", s):
        p = re.sub(r"\s+", " ", p).strip(" -:")
        out += [p] if 6 <= len(p.split()) <= 60 and p not in out else []
    return out[:30]
def page_from_html(html, title=""):
    soup = BeautifulSoup(html, "html.parser")
    [t.decompose() for t in soup(["script", "style", "nav", "footer", "noscript", "svg", "form"])]
    blocks = [(t.name, re.sub(r"\s+", " ", t.get_text(" ")).strip()) for t in soup.find_all(["h1", "h2", "h3", "p", "li"])]
    return {"title": (soup.title.get_text().strip() if soup.title else title), "blocks": [b for b in blocks if len(b[1]) > 2]}
def fetch(url, snippet="", title=""):
    try:
        r = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0 (answer-sim research fetch)"})
        p = page_from_html(r.text, title) if r.ok and "html" in r.headers.get("content-type", "") else None
    except Exception:  # noqa: BLE001 (one attempt, then the engine's snippet stands in)
        p = None
    if not p or sum(len(b[1]) for b in p["blocks"]) < 300:
        return {"title": title, "blocks": [("p", s) for s in claims(snippet) or [snippet]], "fetched": False}
    return dict(p, fetched=True)
def load_page(c):
    """A draft to rehearse: a URL, an .html file, or a markdown file (# headings, - list items)."""
    t = "" if re.match(r"https?://", c) else pathlib.Path(c).read_text()
    if not t or c.endswith((".html", ".htm")): return fetch(c) if not t else dict(page_from_html(t), fetched=True)  # noqa: E701
    md = [re.match(r"^(#{1,3})\s+(.*)|^\s*[-*]\s+(.*)|(.*)", ln.strip()) for ln in t.splitlines() if ln.strip()]
    blocks = [(f"h{len(m[1])}", m[2]) if m[1] else ("li", m[3]) if m[3] else ("p", m[4]) for m in md]
    return {"title": next((b[1] for b in blocks if b[0] == "h1"), ""), "blocks": blocks, "fetched": True}
def passages(p, words=90):
    out, cur = [], []
    for _, t in p["blocks"]:
        cur += t.split()
        out, cur = (out + [" ".join(cur)], []) if len(cur) >= words else (out, cur)
    return (out + [" ".join(cur)] if cur else out)[:25] or [p.get("title") or "empty"]
def bm25(qs, docs, k1=1.5, b=0.75):
    toks = [TOK.findall(d.lower()) for d in docs]
    n, avg, df = len(toks), max(1.0, sum(map(len, toks)) / max(1, len(toks))), {}
    [df.__setitem__(w, df.get(w, 0) + 1) for t in toks for w in set(t)]
    s = np.zeros((len(qs), n))
    for qi, q in enumerate(qs):
        for w in set(TOK.findall(q.lower())):
            idf = math.log(1 + (n - df.get(w, 0) + 0.5) / (df.get(w, 0) + 0.5))
            for di, t in enumerate(toks):
                s[qi, di] += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * len(t) / avg)) if (f := t.count(w)) else 0
    return s

def featurize(term, answer, pages):
    qs, cl, ps = [term, f"best {term}", f"how to choose {term}", f"{term} pricing and services"], claims(answer), [passages(p) for p in pages]
    flat, own = [x for pp in ps for x in pp], np.repeat(np.arange(len(pages)), [len(pp) for pp in ps])
    B, E, Q, C = bm25(qs, flat), embed(flat), embed(qs), embed(cl)
    D, S = Q @ E.T, C @ E.T if cl else np.zeros((0, len(flat)))
    X, sup, tw = [], np.zeros((len(cl), len(pages))), set(TOK.findall(term.lower()))
    for i, p in enumerate(pages):
        m, tags = own == i, [t for t, _ in p["blocks"]]
        sup[:, i] = S[:, m].max(axis=1) if cl else 0
        X.append([B[:, m].max(), D[:, m].max(), float((sup[:, i] >= 0.78).mean()) if cl else 0, float(sup[:, i].mean()) if cl else 0,
                  float(D[0, np.where(m)[0][0]]), math.log1p(sum(t[0] == "h" for t in tags)), math.log1p(tags.count("li")),
                  len(tw & set(TOK.findall((p.get("title") or "").lower()))) / max(1, len(tw))])
    return np.array(X), sup, cl

def fit_lr(X, y, l2=1.0, steps=3000, lr=0.1):
    w, b = np.zeros(X.shape[1]), 0.0
    for _ in range(steps):
        p = 1 / (1 + np.exp(-(X @ w + b))); w, b = w - lr * (X.T @ (p - y) + l2 * w) / len(y), b - lr * (p - y).mean()
    return w, b
def auc(y, s):
    pos, neg = s[y == 1], s[y == 0]
    return float(np.mean([(p > n) + 0.5 * (p == n) for p in pos for n in neg])) if len(pos) and len(neg) else None

def pools(a, terms, cache, wallet):
    """Term and engine pools: answer text, owner URL and candidates (url, snippet, title, cited)."""
    out = json.loads((pathlib.Path(a.out) / "answer-sim.json").read_text())["pools"] if a.refit else []
    for t, eng in [] if a.refit else [(t, e) for t in terms for e in ("perplexity-sonar", "google-ai-mode")]:
        f = pathlib.Path(a.raw) / f"{re.sub(r'[^a-z0-9]+', '-', t['term'].lower()).strip('-')}.{eng}.json"
        if not f.exists(): continue  # noqa: E701
        r = ((json.loads(f.read_text()).get("tasks") or [{}])[0].get("result") or [{}])[0] or {}
        if eng == "perplexity-sonar":
            ans = "".join(s.get("text") or "" for it in r.get("items") or [] for s in it.get("sections") or [])
            hit = {int(k) for k in re.findall(r"\[(\d+)\]", ans)}
            cand = [(x["url"], x.get("snippet", ""), x.get("title", ""), int(i + 1 in hit)) for i, x in enumerate(r.get("search_results") or [])]
        else:
            ans = "".join(it.get("markdown") or "" for it in r.get("items") or [])
            refs = [(x["url"], x.get("text") or "", x.get("title") or "") for it in r.get("items") or [] for x in it.get("references") or []]
            refs += [(u, "", "") for u in re.findall(r"\]\((https?://[^)\s]+)\)", ans)]
            cand = [(u, sn, ti, 1) for u, sn, ti in refs if u and "google" not in host(u) and "gstatic" not in host(u)]
            d = wallet.post(f"serp-{f.stem}", SERP, {"keyword": t["term"], "location_name": "United States", "language_code": "en", "depth": 10}) if wallet else None
            seen = {host(u) for u, *_ in cand}
            for x in [x for x in ((((d or {}).get("tasks") or [{}])[0].get("result") or [{}])[0] or {}).get("items") or [] if x.get("type") == "organic"]:
                cand += [] if host(x.get("url")) in seen else [(x["url"], x.get("description") or "", x.get("title") or "", 0)]; seen.add(host(x["url"]))
            if not any(c[3] == 0 for c in cand): continue  # noqa: E701 (no negatives, no labels)
        out.append({"term": t["term"], "engine": eng, "answer": ans, "owner": f"https://{a.domain}{t['owner']}", "cand": list({c[0]: c for c in cand}.values())})
    todo = {c[0]: c for p in out for c in p["cand"] if c[0] not in cache}
    todo.update({p["owner"]: (p["owner"], "", "", 0) for p in out})  # owner pages always fetched fresh
    with cf.ThreadPoolExecutor(12) as ex: cache.update(zip(todo, ex.map(lambda c: fetch(c[0], c[1], c[2]), todo.values())))
    return out

def score_pool(p, cache, owner_page=None):
    """Z-scored features for the pool plus the owner page (or a candidate draft standing in for it)."""
    urls, y = [c[0] for c in p["cand"]], np.array([c[3] for c in p["cand"]], float)
    own_in = p["owner"] in urls and owner_page is None
    X, sup, cl = featurize(p["term"], p["answer"], [cache[u] for u in urls] + ([] if own_in else [owner_page or cache[p["owner"]]]))
    mu, sd = X[:len(urls)].mean(0), X[:len(urls)].std(0)
    # Retrieval order: Perplexity returns its search results in rank order before it writes the answer, so the
    # position is known up front (a page it did not retrieve sits below all of them). Google pools carry no order.
    r = np.array([1 / (1 + i) for i in range(len(urls))] + [0.0] * (len(X) - len(urls)))
    r = (r - r[:len(urls)].mean()) / (r[:len(urls)].std() or 1) if p["engine"] == "perplexity-sonar" else np.zeros(len(X))
    return np.hstack([(X - mu) / np.where(sd > 1e-9, sd, 1), r[:, None]]), y, sup, cl, (urls.index(p["owner"]) if own_in else len(urls)), urls
def gaps(sup, cl, y, oi, urls, n=3):
    """Answer claims the cited rivals support best and the owner page supports least."""
    cited = np.where(y == 1)[0]
    if not len(cl) or not len(cited): return []  # noqa: E701
    best = sup[:, cited].max(1)
    return [{"claim": cl[i], "owner_support": round(float(sup[i, oi]), 3), "best_rival_support": round(float(best[i]), 3),
             "best_rival": urls[cited[sup[i, cited].argmax()]]} for i in np.argsort(-(best - sup[:, oi]))[:n]]

def host_rates(pools):
    """Cited share per host across the given pools, smoothed toward the overall rate. Returns (rates, base)."""
    cnt, tot = {}, {}
    for s in pools:
        for h, yy in zip(s["hosts"], s["y"]):
            tot[h], cnt[h] = tot.get(h, 0) + 1, cnt.get(h, 0) + yy
    base = sum(cnt.values()) / max(1, sum(tot.values()))
    return {h: (cnt[h] + 2 * base) / (tot[h] + 2) for h in tot}, base

def prior_col(s, rates, base):
    """host_prior for a pool, z-scored over its candidates. Rates come only from OTHER terms (no label leak)."""
    v = np.array([rates.get(h, base) for h in s["hosts"]])
    n = len(s["y"])
    return ((v - v[:n].mean()) / (v[:n].std() or 1))[:, None]

def design(s, train, idx):
    """Feature matrix for pool s: page and retrieval columns idx, plus host_prior from train pools of other terms."""
    cols = [s["X"][:, [i for i in idx if i < len(FEATS) - 1]]]
    if len(FEATS) - 1 in idx:
        cols.append(prior_col(s, *host_rates([x for x in train if x["term"] != s["term"]])))
    return np.hstack(cols)

def evaluate(S, idx, key):
    """Leave-one-term-out: each term's pools (owner row included) are scored by a model fit on the other terms."""
    for t in sorted({s["term"] for s in S}):
        tr = [s for s in S if s["term"] != t]
        w, b = fit_lr(np.vstack([design(s, tr, idx)[:len(s["y"])] for s in tr]), np.concatenate([s["y"] for s in tr]))
        [s.__setitem__(key, 1 / (1 + np.exp(-(design(s, tr, idx) @ w + b)))) for s in S if s["term"] == t]
    ys, ps = np.concatenate([s["y"] for s in S]), np.concatenate([s[key][:len(s["y"])] for s in S])
    per = [a for a in (auc(s["y"], s[key][:len(s["y"])]) for s in S) if a is not None]
    pk = [float(s["y"][np.argsort(-s[key][:len(s["y"])])[:int(s["y"].sum())]].mean()) for s in S if s["y"].sum()]
    px = [s for s in S if s["engine"] == "perplexity-sonar"]
    apx = auc(np.concatenate([s["y"] for s in px]), np.concatenate([s[key][:len(s["y"])] for s in px])) if px else None
    return {"auc_pooled": round(auc(ys, ps), 3), "auc_perplexity_pools": round(apx, 3) if apx is not None else None, "auc_mean_per_pool": round(float(np.mean(per)), 3),
            "precision_at_k_mean": round(float(np.mean(pk)), 3), "base_rate": round(float(ys.mean()), 3), "n": int(len(ys))}

def main():
    ap = argparse.ArgumentParser()
    [ap.add_argument(f) for f in ("--keywords", "--domain", "--raw", "--term", "--candidate")]
    [ap.add_argument(f, action="store_true") for f in ("--all", "--serp", "--refit")]
    ap.add_argument("--out", required=True); ap.add_argument("--cap", type=float, default=0.25); ap.add_argument("--floor", type=float, default=5.00)
    a = ap.parse_args()
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    cf_, pj = out / "pages.json", out / "answer-sim.json"; cache, prev = [json.loads(f.read_text()) if f.exists() else {} for f in (cf_, pj)]
    if a.candidate:  # rehearse: score a draft in place of the owner page against the cached pools and the fitted model
        w, b, page, res = np.array(prev["model"]["w"]), prev["model"]["b"], load_page(a.candidate), []
        for p in [p for p in prev["pools"] if p["term"] == a.term]:
            X, y, sup, cl, oi, urls = score_pool(p, cache, owner_page=page)
            saved = prev["model"]["features"]  # older models used fewer features: rebuild exactly the saved columns
            if any(fe not in FEATS for fe in saved):
                sys.exit(f"saved model features {saved} are not known to this version; refit with --refit")
            X = X[:, [FEATS.index(fe) for fe in saved if fe != "host_prior"]]
            if "host_prior" in saved:
                cand_host = host(a.candidate) if re.match(r"https?://", a.candidate) else host(p["owner"])
                s = {"hosts": [host(u) for u in urls] + [cand_host], "y": y}
                X = np.hstack([X, prior_col(s, prev["model"].get("host_rates", {}), prev["model"].get("host_base", 0.5))])
            pr = 1 / (1 + np.exp(-(X @ w + b)))
            was = next((r["p_owner_fit"] for r in prev["table"] if r["term"] == a.term and r["engine"] == p["engine"]), None)
            res.append({"term": a.term, "engine": p["engine"], "candidate": a.candidate, "p_cite": round(float(pr[oi]), 3), "owner_page_now": was,
                        "rank": int((pr > pr[oi]).sum()) + 1, "of": len(pr), "gaps": gaps(sup, cl, y, oi, urls)})
        print(json.dumps(res or {"error": f"no pool for term {a.term!r} in {out}"}, indent=1)); return
    wallet = Wallet(a.cap, a.floor) if a.serp else None
    ps = pools(a, [] if a.refit else money_terms(a.keywords, a.all), cache, wallet)
    cf_.write_text(json.dumps(cache))
    S = [dict(zip(("X", "y", "sup", "cl", "oi", "urls"), score_pool(p, cache)), term=p["term"], engine=p["engine"]) for p in ps]
    for s, p in zip(S, ps):
        s["hosts"] = [host(u) for u in s["urls"]] + ([host(p["owner"])] if len(s["X"]) > len(s["urls"]) else [])
    full, ret = evaluate(S, list(range(len(FEATS))), "p"), evaluate(S, [i for i, f in enumerate(FEATS) if not f.startswith("claim")], "pr")
    page_only = evaluate(S, list(range(PAGE_FEATS)), "pp")
    px = [s for s in S if s["engine"] == "perplexity-sonar"]
    base = auc(np.concatenate([s["y"] for s in px]), np.concatenate([-np.arange(len(s["y"])) for s in px])) if px else None
    allf = list(range(len(FEATS)))
    w, b = fit_lr(np.vstack([design(s, S, allf)[:len(s["y"])] for s in S]), np.concatenate([s["y"] for s in S]))
    rates, hbase = host_rates(S)
    table = [{"term": s["term"], "engine": s["engine"], "owner": ps[i]["owner"], "owner_cited": bool(s["oi"] < len(s["y"]) and s["y"][s["oi"]]),
              "owner_fetched": cache[ps[i]["owner"]].get("fetched"), "p_owner": round(float(s["p"][s["oi"]]), 3),
              "p_owner_retrieval_only": round(float(s["pr"][s["oi"]]), 3), "p_owner_fit": round(float(1 / (1 + np.exp(-(design(s, S, allf)[s["oi"]] @ w + b)))), 3),
              "rank": int((s["p"] > s["p"][s["oi"]]).sum()) + 1, "of": len(s["p"]), "cited": int(s["y"].sum()),
              "fetched": sum(bool(cache[u].get("fetched")) for u in s["urls"]), "gaps": gaps(s["sup"], s["cl"], s["y"], s["oi"], s["urls"])} for i, s in enumerate(S)]
    cited, not_c = [r["p_owner"] for r in table if r["owner_cited"]], [r["p_owner"] for r in table if not r["owner_cited"]]
    sanity = {"owner_cited_pools": len(cited), "mean_p_cited": round(float(np.mean(cited)), 3) if cited else None, "mean_p_not_cited": round(float(np.mean(not_c)), 3) if not_c else None,
              "cited_pools_beat_every_uncited": bool(cited and not_c and min(cited) > max(not_c))}
    led = {"balance_start": wallet.start, "balance_end": wallet.balance(), "spend": wallet.total, "calls": wallet.calls,
           "blocked": wallet.blocked} if wallet else prev.get("ledger")
    rep = {"run_utc": now(), "domain": a.domain, "metrics": {"full": full, "retrieval_only": ret, "page_features_only": page_only, "perplexity_rank_baseline_auc": base},
           "model": {"features": FEATS, "w": [round(float(x), 4) for x in w], "b": float(b),
                     "host_rates": {h: round(v, 4) for h, v in rates.items()}, "host_base": round(hbase, 4)}, "sanity": sanity, "ledger": led, "table": table, "pools": ps}
    (out / "answer-sim.json").write_text(json.dumps(rep, indent=1))
    md = [f"# Answer engine simulator for {a.domain}, {rep['run_utc']}", "", f"Metrics (leave-one-term-out): {json.dumps(rep['metrics'])}", "",
          f"Weights: {dict(zip(FEATS, rep['model']['w']))}", "", f"Sanity: {json.dumps(sanity)}", "",
          "| Term | Engine | Owner cited | P cite (LOTO) | P retrieval only | Rank | Top gap claim |", "|---|---|---|---|---|---|---|"]
    md += [f"| {r['term']} | {r['engine']} | {r['owner_cited']} | {r['p_owner']} | {r['p_owner_retrieval_only']} | {r['rank']} of {r['of']} | "
           f"{(r['gaps'][0]['claim'][:90] if r['gaps'] else '')} |" for r in table]
    (out / "answer-sim.md").write_text("\n".join(md) + "\n"); print("\n".join(md))

if __name__ == "__main__":
    main()
