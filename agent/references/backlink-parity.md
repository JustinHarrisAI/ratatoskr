# Stage 01 step 2c: backlink parity check

Run from `stages/01-onsite-audit/CONTEXT.md` step 2c. Do steps 2c.1 to 2c.6 in order for each money term in `work/seo/keywords.md`. Every step records exactly one result code; a step with no code is a skipped step. This step writes no site finding. Never propose from it a title, H1, first-sentence or hero change, a new page, a page because a competitor has one, a press release, a link purchase, a guest post or a guest-post marketplace, or any outreach (R4).

The client's domain is the value of the `Website` row in `factory/facts.md`. The client's name is the value of the `Public business name` row.

## Steps

2c.1 Eligibility. A term is named only when the brief says to check that term; the daily keyword list does not name a term. (superseded by R18 once approved)
- Step 2a recorded "UNVERIFIED: no Search Console": `links:<term> UNVERIFIED: no Search Console`. Stop for this term.
- The term has no owner in `keywords.md`: `links:<term> not-applicable: no owner in keywords.md`. Stop for this term.
- Step 2a recorded `strike:<term> none` (position 1 to 3) and the brief does not name the term: `links:<term> not-applicable: position 1 to 3`. Stop for this term.
- A `links:<term>` result dated less than 28 days ago is in the Brain's findings files: `links:<term> reused <date>`, copying that result. Stop for this term.
- When the brief names every money term (the daily run under R18, and the full run), the position 1 to 3 exemption is off: every term goes on to 2c.2, as R18 requires. Prevents: a top-ranked term never checked for backlink gaps, and an undocumented difference between the full audit and the daily run. **PROPOSED (the owner, 2026-11-30, blind audit gap report)**
- Otherwise (a `strike:<term>` finding, `strike:<term> not-ranking`, or the brief names the term): go to 2c.2.

2c.2 Ranking URLs. Use the brief's page 1 results for the exact term. If the brief supplies none, make one call under R5's exception: `POST https://api.dataforseo.com/v3/serp/google/organic/live/advanced` for the exact term, depth 10, desktop, `location_name` from the brief, else the service area in `factory/client.md` written as a DataForSEO location name. Keep items of type `organic`, read each item's `url` field (never its breadcrumb label and never its `domain` field), and drop every URL on the client's domain. When `url` is a Google redirect (`google.com/goto` or `google.com/url`), request it once without following and use its `Location` header as the URL; one still unresolved after R3's retries is dropped and counted in the evidence (superseded by the PROPOSED line below once approved). Record the date, location and device.
- Google redirects: a `google.com/goto` URL answers 301 to `www.google.com/goto`, which answers 302 to the real URL. Follow `Location` headers without fetching bodies, up to 3 hops, until the host is not google.com; space retries at least 2 seconds apart, up to 3 tries per URL (Google rate-limits the second hop). A URL still on google.com after that is dropped and counted in the evidence. Prevents: every ranking URL left unresolved, so 2c.3 and 2c.4 compare no competitors. **PROPOSED (the owner, 2026-11-30, blind audit gap report)**
- Neither the brief nor `factory/client.md` gives a DataForSEO location name: `links:<term> UNVERIFIED: no SERP location`. Stop for this term.
- No results from either source: `links:<term> UNVERIFIED: no SERP data`. Stop for this term.
- Fewer than 2 URLs left: `links:<term> UNVERIFIED: fewer than 2 ranking URLs`. Stop for this term.
- Never add a URL from a saved competitor list, `factory/competitors.md` or a "sites that share backlinks" list. Search Console stays the rank for the client; these results only name who else ranks.

2c.3 Profiles. Make one call to `POST https://api.dataforseo.com/v3/backlinks/bulk_pages_summary/live` with the owner page URL and every ranking URL, each as an absolute URL. Record for each URL: referring domains, referring main domains, rank (with its scale) and backlink spam score, labeled "page".
- A URL returns no data: add its domain to one second bulk pages summary call and label that row "domain". Never compare a page row and a domain row without the label. A URL whose row is all zeros has data: record the zeros, it is not "no data".
- Both calls fail after R3's retries: `links:<term> UNVERIFIED: no backlink data (<error>)`. Stop for this term.

2c.4 Gap. Make one call to `POST https://api.dataforseo.com/v3/backlinks/domain_intersection/live` with only these fields: `targets` = the hosts of the first 3 ranking URLs from 2c.2 that have distinct hosts, in result order, each a bare host with no scheme, no path and no leading `www.` (fewer than 3 distinct hosts: all of them), `exclude_targets` = the client's domain only, `limit` 1000. Never page URLs as targets. Each returned item is one referring domain: its name is `item.domain_intersection["1"].target`, and its count is the number of target keys present in `item.domain_intersection`. Keep the domains with a count of 2 or more.
- Platform host: when choosing the 3 targets, skip any user-content platform host (facebook.com, youtube.com, linkedin.com, instagram.com, reddit.com, x.com and similar) and take the next distinct ranking host; the intersection call fails on such a host (task status 50000). Record each skipped host in the evidence. If fewer than 2 non-platform hosts remain: `links:<term> UNVERIFIED: fewer than 2 non-platform hosts`. Stop for this term. Prevents: a failed intersection call and no gap result for the term. **PROPOSED (the owner, 2026-11-30, blind audit gap report)**
- The call fails after R3's retries: `links:<term> UNVERIFIED: no backlink data (<error>)`. Stop for this term.
- The call used any target shape other than those hosts and returned 0 items: `links:<term> UNVERIFIED: intersection returned 0`, never `none`. Stop for this term.
- The call used those hosts and no domain is kept: `links:<term> none`, with the 2c.3 table and the targets. Go to the next term.

2c.5 Split. Label each kept domain once, taking the first rule that matches:
- `directory`: the domain hosts a page that lists 3 or more businesses, or business profile pages for many businesses (the same test as step 2b.8). Pass its linking page to step 2d as a candidate with "source: backlinks" (superseded by the PROPOSED line below once approved).
  - The intersection call returns domains only, never the linking page. Pass the directory domain's home page to step 2d as the candidate, marked `source: backlinks, domain only`. Step 2d.4 then looks for the listing from that home page only (its own search or category page reached by a link); a candidate with no reachable listing page records `UNVERIFIED: no linking page from the intersection call`. Prevents: step 2d getting no page to check for a backlink directory. **PROPOSED (the owner, 2026-11-30, blind audit gap report)**
- `unlinked-mention`: a page on the domain, a ranking URL from 2c.2 or a step 2b answer names the client's name and links to no URL on the client's domain. Opportunity report only.
- `other`: everything else. Opportunity report only: the 20 domains with the highest count from 2c.4, ties broken by DataForSEO rank, each with its spam score.

2c.6 Result: `links:<term> gap`, with the 2c.3 table, the SERP date, location and device, the count of kept domains, the counts of `directory`, `unlinked-mention` and `other`, and the cost of each call from the API's `cost` field.

A step that records an UNVERIFIED code makes the run report say "degraded" with the missing input (R2), never "ok". Method built for JHAI on DataForSEO Backlinks, which the owner already pays for (R5 exception).

## Audit

The stage 01 `Backlink parity` row passes only when all of these hold:
- Every money term in `work/seo/keywords.md` records exactly one of: `links:<term> gap` with the 2c.3 table (each row labeled "page" or "domain"), the SERP date, location and device, the split counts and each call's cost; `links:<term> none` with the 2c.3 table (healthy, not a miss); `links:<term> reused <date>`; `links:<term> not-applicable:` with its reason (no owner in keywords.md, or position 1 to 3); or `links:<term> UNVERIFIED:` with its reason (no Search Console, no SERP location, no SERP data, fewer than 2 ranking URLs, no backlink data, or intersection returned 0).
- `reused`, `not-applicable` and `UNVERIFIED` are never written as `none`. A `none` from an intersection call whose targets were not the 2c.4 hosts fails.
- Any `UNVERIFIED` code with a run report that says "ok" instead of "degraded" fails.
- A competitor URL that did not come from the dated page 1 results for the exact term fails.
- Any site finding, title, H1, first-sentence, hero or new-page proposal, press release, link purchase, guest post, guest-post marketplace or outreach that came from step 2c fails.
- More than 3 Backlinks calls for one term, or a paid call R5's exception does not name, fails.
- A missing code fails.
