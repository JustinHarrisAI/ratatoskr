#!/usr/bin/env python3
"""Reference decision functions for the blog gate.

Copied from the JHAI blog-gate skill (skills/blog-gate/tests/blog_gate_reference.py), MIT-compatible
pure python. Trimmed at publish time: the test runner and the NODES table are left out; every
decision function is unchanged. Thresholds are the CALIBRATED set from the skill.

Every branch is a number comparison, a set membership test or a file lookup,
and every function ends with an else branch. No network, no model, no judgment.
Used through ratatoskr_seo.gate (the `ratatoskr gate` command).
"""
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Thresholds. RUNBOOK = the round 3 values (ceiling 4, no core update hold).
# CALIBRATED = the values in references/threshold-confidence.md: no ceiling, a 7 day
# core update hold. The test cases use CALIBRATED unless a case sets "cfg".
RUNBOOK = {
    "gate_impr": 30, "gate_dates": 3, "ceiling": 4,
    "serve_impr": 10, "owner_serve_impr": 10, "page_share_pct": 50, "stem_share_pct": 50,
    "owner_share_pct": 70, "stem_min": 2,
    "shingle_pct": 50,
    "p1_impr": 30, "p1_dates": 3, "p2_impr": 100, "p3_pos": 15,
    "other_life_impr": 30, "promote_other_page_impr": 10,
    "refresh_min_clicks": 30, "refresh_drop_pct": 20, "refresh_impr_floor_pct": 95,
    "noise_sigmas": 2, "seasonal_points": 5, "min_data_days": 56, "no_change_days": 84,
    "months_for_seasonal": 13,
    "promote_min_age": 14, "demand_floor": 30, "demand_drop_pct": 20,
    "merge_shared_stems": 2, "merge_min_impr": 10, "ctr_gap_impr": 100, "ctr_gap_pct": 50,
    "maturity_days": 180, "prune_impr": 10, "improve_other_impr": 30,
    "protect_impr": 30, "protect_months": 13,
    "batch_urls": 20, "batch_days": 14,
    "core_update_hold_days": 0, "index_wait_1": 28, "index_wait_2": 56, "improve_wait": 84,
}
# Outside candidate gate (check 1 for a new post candidate). The four flags are NOT in the owner ruling:
# the owner may switch each off (parent_share T4e, research_intent T8c, job_seeker T8d, page_exists T4f).
RUNBOOK.update({
    "vol_floor": 30, "paa_zero_serps": 2, "parent_share_pct": 50, "page_exists_pct": 50,
    "parent_share": True, "research_intent": True, "job_seeker": True, "page_exists": True,
    "overlap_pct": 50,
})
CALIBRATED = dict(RUNBOOK)  # overwritten by CALIBRATED_OVERRIDES below
CALIBRATED_OVERRIDES = {"ceiling": None, "core_update_hold_days": 7}
CALIBRATED.update(CALIBRATED_OVERRIDES)


def collide(a, b, stem_min):
    """Stem sets a and b collide when equal, or when min size >= stem_min and one contains the other."""
    sa, sb = set(a), set(b)
    if sa == sb and len(sa) > 0:
        return True
    if min(len(sa), len(sb)) >= stem_min and (sa <= sb or sb <= sa):
        return True
    return False


def shared_stems(a, b):
    """Number of stems the two stem sets have in common."""
    return len(set(a) & set(b))


def page_serves(p, query_stems, impressions_28d, cfg):
    """A page serves a query when it has serve_impr or more impressions for the query AND either
    (a) it holds page_share_pct percent or more of the query's impressions in the 28 days
        (page_impr * 100 >= page_share_pct * impressions_28d), or
    (b) the larger of |query stems in slug stems| and |query stems in H1 stems| is stem_share_pct
        percent or more of the query's stems (max_overlap * 100 >= stem_share_pct * |query stems|).
    Integer arithmetic only. T4 containment (collide) is no longer used for pages."""
    if p["impressions"] < cfg["serve_impr"]:
        return False
    if p["impressions"] * 100 >= cfg["page_share_pct"] * impressions_28d:
        return True
    qs = set(query_stems)
    overlap = max(len(qs & set(p["slug_stems"])), len(qs & set(p["h1_stems"])))
    return overlap * 100 >= cfg["stem_share_pct"] * len(qs)


def owner_serves(p, cfg):
    """An owner page (home page, service page or keywords.md owner page; input flag is_owner) with
    owner_serve_impr or more impressions for the exact query in 28 days."""
    return bool(p.get("is_owner", False)) and p["impressions"] >= cfg["owner_serve_impr"]


def decide_gate(d, cfg):
    """Input keys: query, query_stems, impressions_28d, dates_with_impr,
    money_terms [{term, stems, owner}],
    pages [{url, slug_stems, h1_stems, impressions, is_owner (bool, default false)}] (every sitemap page: slug and
    H1 stems, its impressions for the exact query q, and is_owner true for the home page `/`, any URL in
    services.md and any URL that is an owner in keywords.md), register_stems [[..]], location_tokens [],
    query_tokens [], near_me (bool), used_this_month, accepted_before, unverified (str or null),
    synonyms (optional, groups of words merged into one stem; only used when stems are computed, see snowball_en).
    Order after check 1 and check 2: (1) owner-serves, (2) page-serves, register collision, (3) single stem,
    then parent (skip-4) and intent (skip-5)."""
    q = d["query"]
    if d.get("unverified"):
        return f"gate:{q} UNVERIFIED: {d['unverified']}"
    if not (d["impressions_28d"] >= cfg["gate_impr"] and d["dates_with_impr"] >= cfg["gate_dates"]):
        return f"gate:{q} skip-1"
    for t in d["money_terms"]:
        if collide(d["query_stems"], t["stems"], cfg["stem_min"]):
            return f"gate:{q} skip-2"
    for p in d["pages"]:
        if owner_serves(p, cfg):
            return f"gate:{q} skip-3 reason=owner-serves"
    for p in d["pages"]:
        if page_serves(p, d["query_stems"], d["impressions_28d"], cfg):
            return f"gate:{q} skip-3"
    for s in d["register_stems"]:
        if collide(d["query_stems"], s, cfg["stem_min"]):
            return f"gate:{q} skip-3"
    qs = set(d["query_stems"])
    if len(qs) == 1:
        return f"gate:{q} skip-1 reason=single-stem"
    best, best_key = None, None
    for t in d["money_terms"]:
        n = len(qs & set(t["stems"]))
        if n > 0 and (best_key is None or parent_sort_key(t, n) < best_key):
            best, best_key = t, parent_sort_key(t, n)
    if best is None:
        return f"gate:{q} skip-4"
    if d["near_me"] or any(tok in set(d["location_tokens"]) for tok in d["query_tokens"]):
        return f"gate:{q} skip-5"
    ceiling = cfg.get("ceiling")
    if ceiling is not None and d["used_this_month"] + d["accepted_before"] >= ceiling:
        return f"gate:{q} defer-ceiling"
    return f"gate:{q} write parent={best['owner']}"

OUTSIDE_SOURCES = {"suggestion", "related", "paa", "reddit", "quora"}
QUESTION_WORDS = frozenset("what why how when which who whom whose can could does do did is are was were should will would".split())
# T8c research intent (CONVENTION, low confidence, no published measure). A candidate passes when its FIRST token is
# an interrogative word (QUESTION_WORDS, raw lowercase token) OR it contains a marker. Markers are a fixed list; each is
# matched on Snowball stems of the query tokens in order, stop words NOT dropped. A one word marker matches any token with
# that stem; a multi word marker needs its stems as a consecutive run in the token stem sequence. `vs` and `versus` are
# plain tokens (the stemmer leaves them unchanged).
INTENT_MARKERS = ("vs", "versus", "side effects", "risks", "benefits", "cost", "price", "how long", "recovery",
                  "results", "safe", "safety", "before and after", "compare", "alternative", "difference")


def _marker_stems():
    import snowball_en
    return [tuple(snowball_en.stem(w) for w in m.split()) for m in INTENT_MARKERS]


def has_research_intent(tokens):
    """T8c. tokens = the query tokens in order. True when the first token is an interrogative word or a marker's
    stems appear as a consecutive run in the stemmed token sequence (no stop word removal)."""
    import snowball_en
    toks = re.findall(r"[a-z0-9]+", " ".join(tokens).lower())  # punctuation splits a token
    if toks and toks[0] in QUESTION_WORDS:
        return True
    st = [snowball_en.stem(t) for t in toks]
    for m in _marker_stems():
        n = len(m)
        if any(tuple(st[i:i + n]) == m for i in range(len(st) - n + 1)):
            return True
    return False


def is_home_owner(owner):
    """True when the owner URL is the home page: `/`, empty, or a full URL whose path is `/`."""
    o = owner.strip().split("#")[0].split("?")[0]
    o = re.sub(r"^[a-z][a-z0-9+.-]*://[^/]*", "", o, flags=re.I)
    return o in ("", "/")


def parent_sort_key(t, n):
    """R4 parent order among qualifying terms (smallest key wins): most shared stems; owner not the home page;
    primary (bool, default false); highest gsc_impr (int, default 0); owner URL a to z; term text a to z."""
    return (-n, is_home_owner(t["owner"]), not t.get("primary"), -(t.get("gsc_impr") or 0), t["owner"], t.get("term") or "")


# T8d covers job seeker and income seeker audiences (reason string stays job-seeker).
JOB_TOKENS = frozenset("job jobs salary salaries career careers certification certified resume internship become earn earning earnings income rich".split())
NEAR_ME_WORDS = ("near", "me")


def location_stem_set(d):
    """Stems of the site's location words, used by T4e. Input: `location_stems` (precomputed list) when present,
    else every word of each `location_tokens` entry stemmed with the Snowball stemmer (stop words are NOT dropped),
    plus the stems of the phrase `near me` (near, me)."""
    if d.get("location_stems") is not None:
        out = set(d["location_stems"])
    else:
        import snowball_en
        out = set()
        for tok in d.get("location_tokens") or []:
            out |= {snowball_en.stem(w) for w in re.findall(r"[a-z0-9]+", tok.lower())}
    import snowball_en
    out |= {snowball_en.stem(w) for w in NEAR_ME_WORDS}
    return out


def parent_term_stems(term_stems, loc_stems):
    """T4e denominator set: the term's stems minus location stems; all-location terms keep the full set."""
    kept = set(term_stems) - loc_stems
    return kept if kept else set(term_stems)


def merge_candidates(records, stem_fn=None):
    """Merge candidate records {query, sources, volume (int or null), paa_serps, topics} that share a stem set.
    Keeps the first record's query text, the max volume (null only when every volume is null), the union of
    sources and topics (sorted), and the max paa_serps. Order of first appearance. A query with no stems
    (all stop words) merges only with the same lowercase text."""
    if stem_fn is None:
        import snowball_en
        stem_fn = snowball_en.stems
    out, index = [], {}
    for r in records:
        st = tuple(sorted(set(stem_fn(r["query"]))))
        key = st if st else ("", r["query"].lower())
        vol = r.get("volume")
        if key not in index:
            index[key] = len(out)
            out.append({"query": r["query"], "sources": sorted(set(r.get("sources", []))), "volume": vol,
                        "paa_serps": r.get("paa_serps", 0), "topics": sorted(set(r.get("topics", [])))})
            continue
        m = out[index[key]]
        if vol is not None:
            m["volume"] = vol if m["volume"] is None else max(m["volume"], vol)
        m["sources"] = sorted(set(m["sources"]) | set(r.get("sources", [])))
        m["topics"] = sorted(set(m["topics"]) | set(r.get("topics", [])))
        m["paa_serps"] = max(m["paa_serps"], r.get("paa_serps", 0))
    return out


def pick_parent(d, cfg, loc_stems):
    """Check 4 parent: the qualifying money term with the smallest parent_sort_key, or None."""
    qs = set(d["query_stems"])
    parent, best_key = None, None
    for t in d["money_terms"]:
        eff = parent_term_stems(t["stems"], loc_stems)
        n = len(qs & eff)
        if n == 0 or (cfg["parent_share"] and n * 100 < cfg["parent_share_pct"] * len(eff)):
            continue
        k = parent_sort_key(t, n)
        if best_key is None or k < best_key:
            parent, best_key = t, k
    return parent


def _words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def _name_runs(names):
    """Stem runs (tuples) of a list of names; a name with no word characters is ignored."""
    import snowball_en
    return {tuple(snowball_en.stem(w) for w in _words(n)) for n in names or [] if _words(n)}


def brand_or_person(d, loc_stems):
    """Check 6 (T8e). Returns "brand", "person" or None. Brand first, then person.
    Brand: a name in brand_names whose lowercase Snowball stem run appears as a consecutive run in the query's stem
    sequence (stop words kept). A name whose stem run equals an own_names stem run is exempt. brand_names null or
    missing: no brand check (the write is flagged review=brand-unchecked by the caller).
    Person (needs no list): (a) the token dr (dr. too) followed by any token; (b) two or more consecutive title case
    tokens (^[A-Z][a-z]+$ in the original query text), none the first token of the query, none a location token, none
    a stem of any money term, none a word of an own name. An own name word after dr exempts (a) too."""
    import snowball_en
    st = [snowball_en.stem(w) for w in _words(d["query"])]
    own_runs = _name_runs(d.get("own_names"))
    own_words = {w for n in d.get("own_names") or [] for w in _words(n)}
    for run in sorted(_name_runs(d.get("brand_names")) - own_runs):
        n = len(run)
        if any(tuple(st[i:i + n]) == run for i in range(len(st) - n + 1)):
            return "brand"
    toks = _words(d["query"])
    for i in range(len(toks) - 1):
        if toks[i] == "dr" and toks[i + 1] not in own_words:
            return "person"
    money = set()
    for t in d["money_terms"]:
        money |= set(t["stems"])
    orig = re.findall(r"[A-Za-z0-9]+", d["query"])
    run = 0
    for i, tok in enumerate(orig):
        low = tok.lower()
        ok = (i > 0 and re.match(r"^[A-Z][a-z]+$", tok) and snowball_en.stem(low) not in loc_stems
              and low not in {x.lower() for x in d.get("location_tokens") or []}
              and snowball_en.stem(low) not in money and low not in own_words)
        run = run + 1 if ok else 0
        if run >= 2:
            return "person"
    return None


NOTE_BRAND_MISSING = "note: brand list missing (factory/competitors.md not found), writes carry review=brand-unchecked"


def run_notes(d_list):
    """Note lines for one run (the stage writes them to the findings file header). d_list = the run's candidate
    records. One line, once, when any record has brand_names null or missing; an empty list otherwise."""
    if any(d.get("brand_names") is None for d in d_list):
        return [NOTE_BRAND_MISSING]
    return []


def decide_candidate(d, cfg):
    """The outside candidate gate. A candidate is a record from outside evidence (see merge_candidates), never a
    Search Console query: Search Console only CHECKS it (checks 2 to 5). Input = the decide_gate keys (query, query_stems,
    money_terms, pages, register_stems, location_tokens, query_tokens, near_me, used_this_month, accepted_before,
    unverified, impressions_28d = impressions of the rows whose stem set equals the candidate's, 0 when none) plus
    sources [..], volume (int or null; null is UNVERIFIED, never 0), paa_serps (int), regulated (true, false or null; a write on
    a regulated site carries review=R10, null on a would-be write is UNVERIFIED). Money terms may carry primary (bool) and gsc_impr (int).
    dates_with_impr is not used.
    Order, first failing check stops: 0 unreadable or volume missing; 1 evidence (volume floor, or paa with zero volume
    on paa_zero_serps SERPs); 2 money term collision; 3 owner-serves, page-serves, register collision, single stem;
    4 parent (parent_share: 50 percent of the term's stems, location stems dropped from the term first, see
    location_stem_set; optional input location_stems = precomputed stems, else location_tokens are stemmed here); 5 intent (location, research intent T8c, job seeker T8d);
    6 brand and person filter (T8e: brand_names, own_names, see brand_or_person; brand before person);
    7 page exists (T4f: residual = candidate stems minus the parent term stems, non empty; a page covers the candidate only when
    max(|residual & slug stems|, |residual & H1 stems|) * 100 >= 50 * |residual| AND it also holds at least one stem the
    candidate shares with the parent term (location stems dropped from the term as in check 4) in its slug or H1 stems;
    a page on another topic that only repeats the residual does not count); 8 ceiling, then regulated flag, then write.
    The write line is `write parent=<owner>` plus ` review=` and the comma joined flags: R10 (regulated true), then
    brand-unchecked (brand_names null or missing). Batch overlap is group_overlap, run after this over the whole run."""
    q = d["query"]
    sources = set(d.get("sources") or [])
    if d.get("unverified"):
        return f"gate:{q} UNVERIFIED: {d['unverified']}"
    if not (sources & OUTSIDE_SOURCES):
        return f"gate:{q} skip-1 reason=gsc-not-a-source"
    vol = d.get("volume")
    if vol is None:
        return f"gate:{q} UNVERIFIED: volume missing"
    if not (vol >= cfg["vol_floor"]
            or ("paa" in sources and vol == 0 and d.get("paa_serps", 0) >= cfg["paa_zero_serps"])):
        return f"gate:{q} skip-1 reason=volume"
    for t in d["money_terms"]:
        if collide(d["query_stems"], t["stems"], cfg["stem_min"]):
            return f"gate:{q} skip-2"
    for p in d["pages"]:
        if owner_serves(p, cfg):
            return f"gate:{q} skip-3 reason=owner-serves"
    for p in d["pages"]:
        if page_serves(p, d["query_stems"], d["impressions_28d"], cfg):
            return f"gate:{q} skip-3"
    for s in d["register_stems"]:
        if collide(d["query_stems"], s, cfg["stem_min"]):
            return f"gate:{q} skip-3"
    qs = set(d["query_stems"])
    if len(qs) == 1:
        return f"gate:{q} skip-1 reason=single-stem"
    loc_stems = location_stem_set(d)
    parent = pick_parent(d, cfg, loc_stems)
    if parent is None:
        return f"gate:{q} skip-4"
    toks = [x.lower() for x in d["query_tokens"]]
    if d["near_me"] or any(tok in set(d["location_tokens"]) for tok in d["query_tokens"]):
        return f"gate:{q} skip-5"
    if cfg["research_intent"] and not has_research_intent(toks):
        return f"gate:{q} skip-5 reason=no-research-intent"
    if cfg["job_seeker"] and (any(x in JOB_TOKENS for x in toks) or "$" in q
                              or any((a, b) in (("get", "paid"), ("make", "money")) for a, b in zip(toks, toks[1:]))):
        return f"gate:{q} skip-5 reason=job-seeker"
    hit = brand_or_person(d, loc_stems)
    if hit:
        return f"gate:{q} skip-6 reason={hit}"
    if cfg["page_exists"]:
        resid = qs - set(parent["stems"])
        shared = qs & parent_term_stems(parent["stems"], loc_stems)
        if resid:
            for p in d["pages"]:
                slug, h1 = set(p["slug_stems"]), set(p["h1_stems"])
                if (max(len(resid & slug), len(resid & h1)) * 100 >= cfg["page_exists_pct"] * len(resid)
                        and shared & (slug | h1)):
                    return f"gate:{q} skip-3 reason=page-exists"
    ceiling = cfg.get("ceiling")
    if ceiling is not None and d["used_this_month"] + d["accepted_before"] >= ceiling:
        return f"gate:{q} defer-ceiling"
    reg = d.get("regulated")
    if reg is None:
        return f"gate:{q} UNVERIFIED: regulated flag unreadable"
    flags = (["R10"] if reg is True else []) + (["brand-unchecked"] if d.get("brand_names") is None else [])
    return f"gate:{q} write parent={parent['owner']}" + (" review=" + ",".join(flags) if flags else "")


_WRITE_LINE = re.compile(r"^gate:.* write parent=(\S+)(?: review=\S+)?$")


def _rank_key(d):
    return (-d["volume"], d["query"])


def group_overlap(lines_and_inputs, cfg):
    """Batch overlap (R2, T8f), run once per run AFTER decide_candidate over the whole run.
    Input: list of (line, d) pairs, one per candidate, in run order: line = decide_candidate's line, d = its input
    record. Run decide_candidate with the ceiling off (cfg with ceiling None) so that group_overlap applies the
    ceiling to winners only. Only pairs whose line is a write are grouped; every other line passes through.
    Two writes with the same parent owner link when their residuals (candidate stems minus the parent term stems,
    location stems dropped from the term as in check 4) are both non empty and |A & B| * 100 >= overlap_pct *
    min(|A|, |B|). Groups are the connected components. The winner of a group is the highest volume, then higher
    paa_serps, then query a to z; it keeps its line. Other members become `gate:<q> defer-overlap group=<id>`,
    id = g plus the 1 based index of the multi member groups ordered by the winner's query a to z. Then the ceiling
    (cfg ceiling, default None) counts winners only: winners in rank order (volume descending, query a to z) after
    used_this_month, the rest become `gate:<q> defer-ceiling`. Returns the final lines in input order."""
    out = [line for line, _ in lines_and_inputs]
    w = [i for i, (line, _) in enumerate(lines_and_inputs) if _WRITE_LINE.match(line)]
    par, resid = {}, {}
    for i in w:
        line, d = lines_and_inputs[i]
        par[i] = _WRITE_LINE.match(line).group(1)
        loc = location_stem_set(d)
        term = pick_parent(d, cfg, loc)
        resid[i] = set(d["query_stems"]) - parent_term_stems(term["stems"], loc)
    root = {i: i for i in w}

    def find(x):
        while root[x] != x:
            root[x] = root[root[x]]
            x = root[x]
        return x
    for a in w:
        for b in w:
            if a < b and par[a] == par[b] and resid[a] and resid[b] \
                    and len(resid[a] & resid[b]) * 100 >= cfg["overlap_pct"] * min(len(resid[a]), len(resid[b])):
                root[find(a)] = find(b)
    comps = {}
    for i in w:
        comps.setdefault(find(i), []).append(i)

    def win_key(i):
        d = lines_and_inputs[i][1]
        return (-d["volume"], -d.get("paa_serps", 0), d["query"])
    groups = [(min(m, key=win_key), m) for m in comps.values() if len(m) > 1]
    groups.sort(key=lambda g: lines_and_inputs[g[0]][1]["query"])
    winners = {i for i in w if len(comps[find(i)]) == 1}
    for n, (win, members) in enumerate(groups, 1):
        winners.add(win)
        for i in members:
            if i != win:
                out[i] = f"gate:{lines_and_inputs[i][1]['query']} defer-overlap group=g{n}"
    ceiling = cfg.get("ceiling")
    if ceiling is not None:
        kept = 0
        for i in sorted(winners, key=lambda i: _rank_key(lines_and_inputs[i][1])):
            d = lines_and_inputs[i][1]
            if d["used_this_month"] + kept >= ceiling:
                out[i] = f"gate:{d['query']} defer-ceiling"
            else:
                kept += 1
    return out


def decide_ship(d, cfg):
    """Input: slug, body_links_to_parent_exact_anchor (int, outside hero/nav/footer),
    draft_tokens, location_tokens, near_me, money_collision (bool), regulated (true/false/null),
    reviewer_fields_present (bool), compliance_passed (bool)."""
    s = d["slug"]
    if d["body_links_to_parent_exact_anchor"] < 1:
        return f"ship:{s} hold-link"
    if d["near_me"] or d["money_collision"] or any(t in set(d["location_tokens"]) for t in d["draft_tokens"]):
        return f"ship:{s} hold-intent"
    if d["regulated"] is None:
        return f"ship:{s} UNVERIFIED: regulated flag unreadable"
    if d["regulated"] is True:
        if d["reviewer_fields_present"] and d["compliance_passed"]:
            return f"ship:{s} ok"
        return f"ship:{s} hold-review"
    return f"ship:{s} ok"


def noise_guard(earlier, later, sigmas):
    return (earlier - later) > sigmas * math.sqrt(earlier + later)


def decide_post(d, cfg):
    """One result line per post. Input keys (all numbers are counts over finished days):
    url, age_days, finished_days_of_data, booking: {later7, prior7, later7_dates, d28, pos28},
    other_life_max_impr_28, collides_mapped_term (term or null), other_page_booking_impr_max,
    service_listed (bool), earlier_clicks, later_clicks, earlier_impr, later_impr,
    days_since_content_change (int or null), history_months, year_ago_drop_pct (number or null),
    avg_pos_28, ctr_pct, expected_ctr_pct, impr_180, max_impr_28_in_13_months or null,
    protections_pulled (bool), referring_domains (int or null), ai_cited (bool or null),
    index_state ('indexed'|'not_indexed'), days_since_index_request (int or null),
    improve_days_ago (int or null), query_impr_elsewhere_28, keyword_term_collides (bool),
    booking_28, booking_prior28, booking_mapped_terms, booking_year_ago_fall_pct (demand-fall node, see
    decide_demand_fall), and register_query_stems, merge_candidates, owner_candidate (merge target, see
    decide_merge_target)."""
    u = d["url"]
    if d["age_days"] < cfg["promote_min_age"]:
        return f"post:{u} young"
    b = d["booking"]
    p_ok = (b["later7"] >= cfg["p1_impr"] and b["prior7"] >= cfg["p1_impr"]
            and b["later7_dates"] >= cfg["p1_dates"] and b["d28"] >= cfg["p2_impr"]
            and b["pos28"] <= cfg["p3_pos"])
    if p_ok:
        if d["other_life_max_impr_28"] >= cfg["other_life_impr"]:
            return f"post:{u} stay strip-term:{u}"
        if d["collides_mapped_term"] is not None:
            return f"post:{u} fold target={d['collides_mapped_term']}"
        if d["other_page_booking_impr_max"] < cfg["promote_other_page_impr"] and d["service_listed"]:
            return f"post:{u} promote"
        if d["other_page_booking_impr_max"] < cfg["promote_other_page_impr"]:
            return f"post:{u} needs-owner"
        return f"post:{u} stay"
    if d["age_days"] < cfg["min_data_days"]:
        return f"post:{u} young"
    # refresh branch
    if d["finished_days_of_data"] < cfg["min_data_days"]:
        return f"post:{u} UNVERIFIED: need {cfg['min_data_days']} finished Search Console days"
    if d["days_since_content_change"] is not None and d["days_since_content_change"] < cfg["no_change_days"]:
        return f"post:{u} UNVERIFIED: content changed in last {cfg['no_change_days']} days"
    ec, lc = d["earlier_clicks"], d["later_clicks"]
    rule = (ec >= cfg["refresh_min_clicks"]
            and lc * 100 <= ec * (100 - cfg["refresh_drop_pct"])
            and d["later_impr"] * 100 >= d["earlier_impr"] * cfg["refresh_impr_floor_pct"])
    if rule:
        cur_drop = (ec - lc) * 100.0 / ec
        seasonal = (d["history_months"] >= cfg["months_for_seasonal"]
                    and d["year_ago_drop_pct"] is not None
                    and abs(cur_drop - d["year_ago_drop_pct"]) <= cfg["seasonal_points"])
        if seasonal:
            return f"post:{u} watch"
        if noise_guard(ec, lc, cfg["noise_sigmas"]):
            return f"post:{u} decay"
        return f"post:{u} watch"
    out = decide_demand_fall(d, cfg)
    if out is not None:
        return out
    if (d["avg_pos_28"] <= 3 and d["later_impr"] >= cfg["ctr_gap_impr"]
            and d["ctr_pct"] * 100 < d["expected_ctr_pct"] * cfg["ctr_gap_pct"]):
        return f"ctr-gap:{u}"
    # prune branch
    if d["age_days"] >= cfg["maturity_days"] and d["impr_180"] < cfg["prune_impr"]:
        return decide_prune(d, cfg)
    return f"post:{u} stay"


def decide_demand_fall(d, cfg):
    """DEMAND-FALL node, after REFRESH falls through and before ctr-gap. Returns a result line, or None to continue.
    Input keys (all optional, default 0 or empty): booking_28, booking_prior28 (booking-intent impressions on the post,
    later 28 days and the 28 days before), booking_mapped_terms [{term, impr}] (booking queries that collide with a
    mapped keywords.md term, summed per term), booking_year_ago_fall_pct (number or null)."""
    u = d["url"]
    cur, prior = d.get("booking_28", 0), d.get("booking_prior28", 0)
    if not (prior >= cfg["demand_floor"] and cur * 100 <= prior * (100 - cfg["demand_drop_pct"])):
        return None
    if not noise_guard(prior, cur, cfg["noise_sigmas"]):
        return None
    cur_fall = (prior - cur) * 100.0 / prior
    ya = d.get("booking_year_ago_fall_pct")
    if (d["history_months"] >= cfg["months_for_seasonal"] and ya is not None
            and abs(cur_fall - ya) <= cfg["seasonal_points"]):
        return f"post:{u} watch"
    terms = d.get("booking_mapped_terms") or []
    if terms:
        top = sorted(terms, key=lambda t: (-t["impr"], t["term"]))[0]
        return f"post:{u} fold-review target={top['term']}"
    return f"post:{u} refresh reason=demand-fall"


def decide_merge_target(d, cfg):
    """PRUNE ladder step 4. Input keys: register_query_stems, merge_candidates [{url, impressions, slug_stems, h1_stems}]
    (other URLs with their impressions for the register query in 28 days), owner_candidate {url, slug_stems, h1_stems}
    or null (owner of the keywords.md term that collides with the register query).
    A candidate is used only if its slug or H1 shares merge_shared_stems or more stems with the register query
    (the larger of the two counts). Of the candidates that pass and have merge_min_impr or more impressions:
    most impressions, tie alphabetical URL; else the owner if it passes. Returns (url or None, had_candidates)."""
    qs = d.get("register_query_stems", [])

    def ok(p):
        return max(shared_stems(qs, p["slug_stems"]), shared_stems(qs, p["h1_stems"])) >= cfg["merge_shared_stems"]
    cands = [c for c in d.get("merge_candidates", []) if c["impressions"] >= cfg["merge_min_impr"]]
    passing = sorted([c for c in cands if ok(c)], key=lambda c: (-c["impressions"], c["url"]))
    if passing:
        return passing[0]["url"], True
    o = d.get("owner_candidate")
    if o is not None and ok(o):
        return o["url"], True
    return None, bool(cands) or o is not None


def decide_prune(d, cfg):
    u = d["url"]
    if d["max_impr_28_in_13_months"] is not None and d["max_impr_28_in_13_months"] >= cfg["protect_impr"]:
        return f"prune:{u} protected: seasonal-or-lapsed-demand"
    if d["referring_domains"] is not None and d["referring_domains"] >= 1:
        return f"prune:{u} protected: referring-domain"
    if d["ai_cited"] is True:
        return f"prune:{u} protected: ai-citation"
    pulled = d["protections_pulled"]
    if d["index_state"] != "indexed":
        r = d["days_since_index_request"]
        if r is None:
            return f"prune:{u} index-request"
        if r < cfg["index_wait_1"]:
            return f"prune:{u} wait-index"
        if r < cfg["index_wait_2"]:
            return f"prune:{u} wait-index"
    if d["improve_days_ago"] is None:
        if d["query_impr_elsewhere_28"] >= cfg["improve_other_impr"] or not d["keyword_term_collides"]:
            return f"prune:{u} improve"
    elif d["improve_days_ago"] < cfg["improve_wait"]:
        return f"prune:{u} wait-improve"
    if not pulled:
        return f"prune:{u} UNVERIFIED: protections not pulled"
    target, had = decide_merge_target(d, cfg)
    if target is not None:
        return f"prune:{u} merge target={target}"
    if had:
        return f"post:{u} UNVERIFIED: no target with 2 shared stems"
    return f"prune:{u} remove"


def decide_batch(d, cfg):
    """Input: queued_urls, days_since_last_batch (int or null), in_core_update_window (bool or null),
    days_since_core_update_end (int or null), baseline_stored (bool). Returns the number of URLs allowed now, as a line."""
    if d["in_core_update_window"] is None:
        return "batch UNVERIFIED: core-updates.md missing"
    if d["in_core_update_window"]:
        return "batch hold-core-update"
    if d["days_since_core_update_end"] is not None and d["days_since_core_update_end"] < cfg["core_update_hold_days"]:
        return "batch hold-core-update"
    if not d["baseline_stored"]:
        return "batch hold-baseline"
    if d["days_since_last_batch"] is not None and d["days_since_last_batch"] < cfg["batch_days"]:
        return "batch hold-interval"
    n = min(d["queued_urls"], cfg["batch_urls"])
    return f"batch go {n}"


# Decision log: each decision code and the threshold IDs it used. Derived from the SKILL.md decision tree
# and runbook sections 2.3 to 2.7: a code lists the thresholds its own check tests; a terminal pass code
# (gate write, ship ok, post stay, prune merge or remove) lists every check it passed. A code whose text
# names no threshold maps to an empty list. IDs are the rows of references/threshold-confidence.md.
THRESHOLD_ORDER = [
    "T1", "T1b", "T1c", "T1d", "T2", "T3", "T3b", "T3c", "T3d", "T4", "T4c", "T4d", "T4e", "T4f", "T5", "T6", "T7", "T8", "T8c", "T8d", "T8e", "T8f", "T9", "T10", "T11", "T12", "T13",
    "T13b", "T14", "T15", "T16", "T17", "T17b", "T18", "T19", "T20", "T21", "T22", "T23", "T24",
    "T25", "T26", "T27", "T28",
]
_PRUNE_PATH = ["T18", "T19", "T20", "T21", "T22", "T23", "T26"]
DECISION_THRESHOLDS = {
    "gate:skip-1": ["T1", "T1b"],  # legacy decide_gate (Search Console floor, RETIRED as a candidate gate)
    "gate:skip-1-gsc-not-a-source": [],
    "gate:skip-1-volume": ["T1c", "T1d"],
    "gate:skip-1-single-stem": ["T4d"],
    "gate:skip-2": ["T4"],
    "gate:skip-3": ["T3", "T3c", "T4", "T4c"],
    "gate:skip-3-owner-serves": ["T3d"],
    "gate:skip-3-page-exists": ["T4f"],
    "gate:skip-4": ["T4e"],
    "gate:skip-5": ["T8"],
    "gate:skip-5-no-research-intent": ["T8c"],
    "gate:skip-5-job-seeker": ["T8d"],
    "gate:skip-6-brand": ["T8e"],
    "gate:skip-6-person": ["T8e"],
    "gate:write": ["T1c", "T1d", "T3", "T3c", "T3d", "T4", "T4c", "T4d", "T4e", "T4f", "T8", "T8c", "T8d", "T8e", "T8f"],
    "gate:defer-overlap": ["T8f"],
    "gate:defer-ceiling": ["T2"],
    "gate:UNVERIFIED": [],
    "ship:hold-link": [],
    "ship:hold-intent": ["T4", "T8"],
    "ship:hold-review": [],
    "ship:ok": ["T4", "T8"],
    "ship:UNVERIFIED": [],
    "post:young": ["T17", "T17b"],
    "post:fold": ["T4", "T9", "T10", "T11", "T12", "T17b"],
    "post:promote": ["T9", "T10", "T11", "T12", "T17b"],
    "post:needs-owner": ["T9", "T10", "T11", "T12", "T17b"],
    "post:stay-strip-term": ["T9", "T10", "T11", "T12", "T17b"],
    "post:decay": ["T13", "T14", "T15", "T17", "T18"],
    "post:watch": ["T13", "T13b", "T14", "T15", "T17", "T18"],
    "post:fold-review": ["T4", "T13b", "T14", "T15", "T17", "T18"],
    "post:refresh-demand-fall": ["T13b", "T14", "T15", "T17", "T18"],
    "ctr-gap": ["T17", "T27"],
    "post:stay": ["T9", "T10", "T11", "T12", "T13", "T13b", "T14", "T15", "T17", "T17b", "T18",
                  "T19", "T20", "T27"],
    "post:UNVERIFIED-56-days": ["T17"],
    "post:UNVERIFIED-content-change": ["T18"],
    "post:UNVERIFIED-no-target": _PRUNE_PATH,
    "prune:protected-demand": ["T19", "T20", "T21"],
    "prune:protected-referring-domain": ["T19", "T20", "T22"],
    "prune:protected-ai-citation": ["T19", "T20", "T23"],
    "prune:UNVERIFIED-protections": ["T19", "T20", "T21", "T22", "T23"],
    "prune:index-request": ["T19", "T20", "T26", "T28"],
    "prune:wait-index": ["T19", "T20", "T26"],
    "prune:improve": ["T19", "T20"],
    "prune:wait-improve": ["T18", "T19", "T20"],
    "prune:merge": _PRUNE_PATH,
    "prune:remove": _PRUNE_PATH,
    "batch:go": ["T24", "T25"],
    "batch:hold-core-update": ["T25"],
    "batch:hold-baseline": [],
    "batch:hold-interval": ["T24"],
    "batch:UNVERIFIED": ["T25"],
}

# (family, regex on the text after the target, code). First match wins.
_DECISION_PATTERNS = [
    ("post", r"UNVERIFIED: need \d+ finished", "post:UNVERIFIED-56-days"),
    ("post", r"UNVERIFIED: content changed", "post:UNVERIFIED-content-change"),
    ("post", r"UNVERIFIED: no target", "post:UNVERIFIED-no-target"),
    ("post", r"stay strip-term:", "post:stay-strip-term"),
    ("post", r"fold-review target=", "post:fold-review"),
    ("post", r"fold target=", "post:fold"),
    ("post", r"refresh reason=demand-fall$", "post:refresh-demand-fall"),
    ("post", r"(young|promote|needs-owner|decay|watch|stay)$", None),
    ("prune", r"protected: seasonal-or-lapsed-demand$", "prune:protected-demand"),
    ("prune", r"protected: referring-domain$", "prune:protected-referring-domain"),
    ("prune", r"protected: ai-citation$", "prune:protected-ai-citation"),
    ("prune", r"UNVERIFIED: protections not pulled$", "prune:UNVERIFIED-protections"),
    ("prune", r"merge target=", "prune:merge"),
    ("prune", r"(index-request|wait-index|improve|wait-improve|remove)$", None),
]


def decision_log_entry(code_line):
    """Parse one decision line and return {"code": code, "thr": [threshold IDs in table order]}.
    Raises ValueError for a line that is not a known decision code (no silent empty result)."""
    line = code_line.strip()
    code = None
    m = re.match(r"^gate:(.*) (skip-[1-6]( reason=(owner-serves|single-stem|gsc-not-a-source|volume|no-research-intent|job-seeker|page-exists|brand|person))?|write parent=\S.*|defer-ceiling|defer-overlap group=g\d+|UNVERIFIED: .*)$", line)
    if m:
        code = "gate:" + m.group(2).split(" ")[0].rstrip(":")
        if m.group(4):
            code += "-" + m.group(4)
    m = re.match(r"^ship:(\S+) (ok|hold-link|hold-intent|hold-review|UNVERIFIED: .*)$", line)
    if code is None and m:
        code = "ship:" + m.group(2).split(" ")[0].rstrip(":")
    if code is None and re.match(r"^ctr-gap:\S+$", line):
        code = "ctr-gap"
    if code is None:
        m = re.match(r"^batch (go \d+|hold-core-update|hold-baseline|hold-interval|UNVERIFIED: .*)$", line)
        if m:
            code = "batch:" + m.group(1).split(" ")[0].rstrip(":")
    if code is None:
        m = re.match(r"^(post|prune):(\S+) (.*)$", line)
        if m:
            for fam, pat, name in _DECISION_PATTERNS:
                if fam == m.group(1) and re.match(pat, m.group(3)):
                    code = name or f"{fam}:{m.group(3)}"
                    break
    if code is None or code not in DECISION_THRESHOLDS:
        raise ValueError(f"unknown decision code: {code_line!r}")
    out = {"code": code, "thr": sorted(DECISION_THRESHOLDS[code], key=THRESHOLD_ORDER.index)}
    if code == "gate:write" and " review=" in line:
        # The runner log schema (date, code, url_or_query, thr, metrics, reason) has no review field: the review flags go in reason.
        out["reason"] = "review=" + line.split(" review=")[1]
    return out


def decide_stems(d, cfg):
    """Normalisation check. Input {text, synonyms (optional)} returns "stems:a,b,c"; input {a, b, synonyms
    (optional)} returns "collide:true" or "collide:false" (T4 containment on the two stem lists)."""
    import snowball_en
    syn = d.get("synonyms")
    if "text" in d:
        return "stems:" + ",".join(snowball_en.stems(d["text"], syn))
    sa, sb = snowball_en.stems(d["a"], syn), snowball_en.stems(d["b"], syn)
    return "collide:" + ("true" if collide(sa, sb, cfg["stem_min"]) else "false")
