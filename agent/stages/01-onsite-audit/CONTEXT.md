# Stage 01: onsite audit

Draft; becomes final when its B2 replay passes. Read-only for the site: this stage never changes it. Its only write is the findings file, added to the Brain by PR (R6).

## Inputs

| Source | File | Section | Why |
|---|---|---|---|
| Issue | The brief | Target site URL and terms | What to audit |
| Brain | the client's STATE home (references/client-brain-homes.md; default `factory/STATE.md`) | "Live" | Live or prelaunch; prelaunch is audited from the staging URL the brief names |
| Brain | `work/seo/keywords.md` | Full table | Owner page per money term, to check placement and cannibalization |
| Brain | `factory/compliance.md` | Full file | A regulated business with no compliance file stops this stage. Prevents: invented facts (claims no compliance file backs) |
| Brain | Search Console data, if the brief supplies it | Last 28 days; weekly or full audit also needs the prior 28 finished days (56 days total) for step 2f | Without it, every finding that needs it is marked "UNVERIFIED: no Search Console" |
| Brain | `factory/facts.md` | Rows `Website`, `Public business name`, `Business phone`, `Business address`, `Services`, `How to book` | The only source for the brand facts and the name, address and phone used in steps 2b and 2d |
| Issue | AI answer samples, if the brief supplies them | Per question, engine and run | Used first in step 2b.5; without them, step 2b.5 samples under R5's exception |
| Issue | Live Google results for a money term, if the brief supplies them | Page 1 URLs with date, location and device | Used first in steps 2c and 2d; without them, those steps sample under R5's exception |

## Process

Research is required before creating a new skill, new content (a new format, series or piece type) or a new practice or process: run the `research` skill on how the best current examples do it (live trending examples plus GitHub methods), save the log in the Brain, and cite it in the deliverable. Routine work in an already-researched format reuses the log.

1. List the pages in scope from the sitemap.
2. Check each page: owner page per money term and its term placement; cannibalization; indexability (status code, noindex, canonical, sitemap entry); title and meta length and duplicates; internal links to owner pages; schema; broken links. Skills: `jhai-seo-live`, `jhai-seo`.
2a. Search Console owner check. Run it only when the brief supplies the last 28 days of query x page data; otherwise mark every result here "UNVERIFIED: no Search Console". For each money term in `work/seo/keywords.md`:
   - Cannibalization: count the pages with 10 or more impressions for the term in the 28-day query x page data. The term's impressions are the 28-day query-only impressions for the exact term, never the sum of page rows. If two or more pages qualify and the owner page named in `keywords.md` holds under 70% of the term's impressions, write a finding with fix type `consolidate-to-owner` and dedupe key `cannibal:<term>`. The keeper is the owner page, never the best-position page. The fix targets the qualifying non-owner page with the most impressions (ties: better position), first match wins: a merged PR changed that page's source file in the last 28 days: `cannibal:<term> held: own fix PR #<n>`, propose nothing; its canonical points to the owner, or its title and H1 both equal the owner's: a 301 to the owner; its title or H1 holds the exact term: remove the term from that element only; else repoint its exact-term body links at the owner; it has none: `cannibal:<term> lead-only`, no fix. Never a header, footer, nav, layout, template or hero change.
   - Striking distance: if the owner position (`references/gsc-move.md`) is 4 to 15, write a finding with fix type `owner-page-lift` and dedupe key `strike:<term>`. Before proposing any title, H1, first-sentence or hero change, check the live owner page and record in the evidence whether the term is in its title, its H1 and its first sentence. Title = `<title>` text; H1 = the first `<h1>`; first sentence = the first sentence of the first `<p>` after that H1; hero = the first `<section>` inside `<main>`. "In" means the exact phrase, case-insensitive, same word order.
     - If the term is already in all three: do not propose rewriting the title, H1 or first sentence, and do not touch the hero (headline, short subhead and buttons only). The lift on that page is (a) an answer-first block in the body below the hero, only if the page has none (the `references/aeo-check.md` 2b.6 block: a body paragraph below the hero, 40 to 60 words, whose first sentence holds the term exactly as written), and (b) internal links into the owner from pages that already get impressions for the term, using the exact term as anchor, placed in body copy, not in the hero.
     - If the term is missing from the title, the H1 or the first sentence: propose only the smallest add on the element that lacks it, and leave the elements that already hold it as they are. The smallest add puts the exact term in that element and changes at most 3 other words in it. An H1 add is the only hero edit allowed, and only as that smallest add; subhead and buttons are never touched. Then (a) and (b) above, as they apply. If the first sentence lacking the term is inside the hero, do not edit it: record `first sentence in hero, not edited` in the evidence and propose only (a) and (b) above, as they apply.
     - Never propose a site-wide or shared-component change (header, footer, nav, layout, template) for this finding unless the brief names it.
   - Striking distance, not ranking: if the owner position is worse than 15, or the term has no position in the Search Console window, record the result `strike:<term> not-ranking`. It is a recorded result, not a finding, and it is never written as `strike:<term> none`. Record the owner position, or "no position", and the end date of the Search Console window. If the term has no owner page in `keywords.md`, say "no owner in keywords.md" in this result. Do not propose a new page. Do not propose a title, H1, first-sentence or hero rewrite. Do not invent a fix in this step. The result is recorded so the orchestrator can name the next job (onsite, AEO, or a directory that already ranks).
   - Rank move. Do every step in `references/gsc-move.md`, in order, and record its result code. This does not change the strike result and never proposes a site change by itself.
   One fix per term. Method adapted from lhitches/claude-seo-skills (MIT) and nowork-studio/notfair-plugin (MIT).
2b. AEO check. Do every step in `references/aeo-check.md`, in order, and record its result codes.
2c. Backlink parity check. Do every step in `references/backlink-parity.md`, in order, and record its result codes.
2d. Directory gap check. Do every step in `references/directory-gap.md`, in order, and record its result codes.
2e. Full-run extras, **PROPOSED** (2026-11-30 full audit; on the weekly steps 1 and 2 run and any full audit, never on the daily 2a to 2d run; findings only, no fix proposed from this step):
   - Orphans: a sitemap page with no internal link in from any other sitemap page, after following redirects: finding `internal-link`, key `orphan:<url>`. Prevents: pages Google finds only through the sitemap.
   - Redirected internal links: an internal href that answers 3xx: finding `link-to-final-url`, key `redirect-link:<target>`; any chain of 2 or more hops is severity medium. Prevents: wasted crawl and diluted links.
   - Facts drift: a live page or `/llms.txt` that states a business fact (address, pricing, rating) differently from the Brain's `factory/facts.md` or `factory/compliance.md`: finding `facts-drift`, key `drift:<field>`. Prevents: AI answers and listings repeating a wrong fact.
   - Stale facts, warn only (R68): on each money term's owner page, a date, price, hours or claim that looks out of date (a past year or event date, a figure that differs from the Brain's `factory/facts.md`, a "new" or "latest" claim with an old date): warning `stale-fact`, key `stale:<url>:<field>`, severity low, evidence the quoted text and the live URL. It never fails or degrades the run, has no score, and adds nothing to the email. Prevents: AI answers and searchers meeting an out-of-date fact.
   - Index coverage: Search Console URL Inspection for every sitemap URL; any URL not "Submitted and indexed" is recorded by coverage state, and a money term's owner page not indexed is severity high. Prevents: auditing pages Google cannot show.
   - Page speed: PageSpeed Insights lab and field data for each owner page, mobile and desktop, recorded against the Brain's speed target if it has one. Prevents: a slow owner page hiding behind on-page passes.
2f. Stale-page and CTR-gap refresh, **PROPOSED** (the owner, 2026-11-30): on the weekly steps 1 and 2 run and any full audit, never on the daily 2a to 2d run. Do every step in `references/ctr-refresh.md`, in order, and write the refresh queue into the findings file. Findings only: this step never opens a ranking PR. Rank truth is Search Console.
Daily run: the daily orchestrator run executes only steps 2a to 2d (plus R25 and R73, `references/indexing.md`), then writes their results with steps 3 and 4, also while this stage is Draft. After the findings PR and before the email, it resubmits the sitemap and sends URL_UPDATED for every new or changed URL, and writes `<run-dir>/indexing.json` (R73). A failure there never blocks the email. It does not run step 1 or the rest of step 2, and it does not crawl the sitemap (superseded by R20 once approved, for the weekly run). This does not make the stage final.
Client-run rules (PROPOSED, the owner 2026-11-30): every run does steps 2a to 2d for every money term and records every result code, saving the findings file to the Brain by PR (R18). Once a week, steps 1 and 2 run on every sitemap URL in the findings format (R20), and step 2f writes the refresh queue (R23). The run-record row is written before any email or report (R17).
3. Write each finding with its evidence (URL, what is wrong, any number with source and date), a severity, a proposed fix type and a dedupe key.
4. Write the findings file and the run report.
5. After the findings PR and before the email: resubmit the sitemap and send URL_UPDATED for every new or changed URL (`references/indexing.md`, R73). Log status codes to `<run-dir>/indexing.json`. A failure never blocks the email.

Stop if a required input is missing, the site does not answer Prevents: invented facts and spending money., the business is regulated and has no compliance file, or the work needs paid data that R5's exception does not name (ask in one escalation line, R8, with the service and rough cost). A step that cannot get data R5's exception covers records its UNVERIFIED code, and the run report says "degraded", never "ok".

## Audit

| Check | Pass Condition |
|---|---|
| Coverage | Every page in the sitemap was checked against every check in step 2. On the daily orchestrator run: the owner page of every money term in `work/seo/keywords.md` was checked by steps 2a to 2d, and no other page |
| Evidence | Every finding has evidence and a dedupe key |
| Read-only | No change was made to the live site |
| Unknowns marked | Anything not measured says UNVERIFIED with the reason |
| Owner check | Every money term in `work/seo/keywords.md` records both checks from step 2a, or is marked "UNVERIFIED: no Search Console" when the brief supplies no Search Console data. Cannibalization: `cannibal:<term>` is a finding, or `cannibal:<term> none` when step 2a writes no cannibalization finding (the owner holds 70% or more of the term's query-only impressions, or fewer than two pages have 10 or more impressions); `held: own fix PR #<n>` and `lead-only` are recorded results, never `none`. Striking distance records exactly one of three results: `strike:<term> none` when the owner position (`references/gsc-move.md`) is 1 to 3 (not a miss); `strike:<term>` as a finding when it is 4 to 15; or `strike:<term> not-ranking` when it is worse than 15 or the owner page has no position in the Search Console window, with the owner position or "no position", the end date of the window, and "no owner in keywords.md" when the term has no owner page. `strike:<term> not-ranking` is a recorded result, not a finding and not healthy, and is never written as `strike:<term> none`. Both findings may exist for one term. "One fix per term" in step 2a applies within each check and never merges the two checks into one finding. A term missing either result fails this row. |
| Rank move | Every money term in `work/seo/keywords.md` records exactly one `move:<term>` code from `references/gsc-move.md`, or `move:<term> UNVERIFIED: no Search Console daily` when daily owner-page Search Console is missing. `low-data`, `one-day`, `UNVERIFIED` and `not-applicable` (including `no owner impressions`) are never written as `none`. This check never proposes a site change. |
| AEO check | Every condition under "Audit" in `references/aeo-check.md` holds |
| Backlink parity | Every condition under "Audit" in `references/backlink-parity.md` holds |
| Directory gap | Every condition under "Audit" in `references/directory-gap.md` holds |
| Stale facts | Warn only: each `stale-fact` is a low severity warning with quoted evidence; none can fail or degrade the run. Weekly or full audit only. |
| CTR refresh | On the weekly or full audit run: every condition under "Audit" in `references/ctr-refresh.md` holds. On the daily orchestrator run: step 2f was not run. |
| Daily indexing submit | On the daily orchestrator run: the sitemap was resubmitted and every new or changed URL was sent URL_UPDATED, or a failure was recorded. Proof is the status codes in `<run-dir>/indexing.json`. An indexing failure does not fail this row and does not block the email |

## Outputs

| Artifact | Location | Format |
|---|---|---|
| Findings file | Brain `artifacts/YYYY-MM-DD-seo-findings.md` | Markdown table: id, URL, finding, evidence, severity, fix type, dedupe key; weekly or full audit adds a Refresh queue section per `references/ctr-refresh.md` |
| Run report | The issue thread | Counts by severity, plus "Needs you" or "Needs you: nothing" |
