# Stage 01 step 2f: Search Console stale-page and CTR-gap refresh

Run from `stages/01-onsite-audit/CONTEXT.md` step 2f, only on the weekly full crawl (R20) or a full audit, never on the daily 2a to 2d run. Rank truth is Search Console. This step writes a refresh queue. It never changes the site and never opens a ranking PR by itself. Path B still allows at most one open ranking change per site; the orchestrator names one queue row for stage 02.

Windows: the last 28 finished Search Console days (`dataState=final`), against the 28 finished days before them. Window-end and daily row rules match `references/gsc-move.md`: the window end is the latest date in a Search Console response requested with `dataState=final`. Use query x page rows. A Brain may override any default threshold below in its `RULES.md`. The stricter rule wins.

## Expected CTR curve

Source: Advanced Web Ranking, "Google Organic CTR by Position: 2026 Study + AI Overviews", Iulia Lacriceanu, 14 September 2026, July 2026 snapshot, Google US desktop, all SERP types, all intents.

Documented official values from that study:

- Position 1: 20.02%
- Position 2: 10.36%
- Position 3: 3.89%

For a fractional average position between 1 and 3, interpolate linearly between the two surrounding whole positions. The impression-weighted average position uses the same formula as `references/gsc-move.md`.

For average position worse than 3: the official study page does not publish a complete position-by-position text table for positions 4 to 20. Do not invent those percentages. Do not flag a CTR-gap against an expected curve for those positions. Use the period-over-period click-loss check and the incidental-query harvest instead. **PROPOSED** (reason: no official text table for positions 4 to 20 in the cited study). A Brain may substitute a fresher monthly curve or a market-specific curve.

## Defaults (all PROPOSED; a Brain may override)

- Minimum impressions in the later window to judge a CTR-gap: 100. Reason: CTR at low impression counts is noisy; Google and AWR publish no official floor. **PROPOSED**
- CTR-gap ratio: later-window CTR is less than 50% of the expected CTR for that average position, and later-window impressions are not more than 5% below earlier-window impressions (impressions growing or steady). Reason: AWR and Google publish no underperforming-CTR cutoff. Treat the 50% line with care: in the same AWR July 2026 US desktop sample, an AI Overview cut position 1 CTR from 20.02% to 9.69% (about 52% lower). A gap near this line may be SERP-feature suppression, not a weak title. Record that in the evidence. Do not treat the flag alone as proof the snippet is weak. **PROPOSED**
- Click-loss: later-window clicks are 20% or more below earlier-window clicks, later-window impressions are not more than 5% below earlier-window impressions, and the earlier window has at least 30 clicks. Reason: no official click-loss cutoff; this keeps the flag on pages that lost clicks without a matching impression drop. **PROPOSED**
- Incidental-query minimum impressions in the later window: 30. Position band: 8 to 20 inclusive, after the owner-position rounding rule in `references/gsc-move.md` (x.5 rounds up). Reason: no official harvest floor; the 8 to 20 band is the incidental range (bottom of page 1 and page 2). **PROPOSED**

## Steps

2f.1 Inputs.
- Search Console did not answer, or answered with an error: `refresh: UNVERIFIED: no Search Console query x page`. Stop.
- Search Console answered but the pull covers fewer than 56 finished days: `refresh: UNVERIFIED: need 56 finished Search Console days`. Stop.

2f.2 Build page totals.
- For each page in each window, sum clicks and impressions, compute CTR as clicks divided by impressions, and compute the impression-weighted average position. A row with 0 impressions does not count.

2f.3 CTR-gap queue.
- For each page with at least the minimum later-window impressions and an average position of 1 to 3: if later CTR is less than 50% of expected CTR at that position, and impressions are growing or steady, write a queue row with code `ctr-gap:<url>`, the query on that page with the most later-window impressions, impressions, CTR, position, expected CTR, and suggested action `title/meta rewrite`. If the live page has no answer-first body block (`references/aeo-check.md` 2b.6), also list `answer-first intro` (a body paragraph below the hero, never a hero edit). If it already has that block, do not also suggest an intro.

2f.4 Click-loss queue.
- For each page that meets the click-loss default: write `click-loss:<url>` with both windows' clicks and impressions, CTR, position, and suggested action: a meaningful content update (title/meta rewrite, and/or an answer-first intro, and/or a body section that updates stale facts). Never a date bump.

2f.5 Incidental-query harvest.
- From later-window query x page rows, take each query whose rounded position is 8 to 20 and whose later-window impressions meet the incidental floor.
- Skip the row if this page is already the owner page for that exact term in `work/seo/keywords.md`. Money-term owner work stays in stage 01 step 2a.
- If another page is the owner for that exact term: do not suggest adding a section. Record `incidental:<url>:<query> cannibal: owner is <owner-url>` and, if a body link to the owner is missing, suggest a body-sentence internal link to the owner. Never a hero, header, footer, nav, layout or template link.
- Otherwise write `incidental:<url>:<query>` with impressions, CTR, position, and suggested action `add a section` that answers that query in the body below the hero.

2f.6 Refresh means a meaningful update.
- A queue row is a candidate content update: rewrite the title or meta description to match the query, add an answer-first intro below the hero, or add a body section for an incidental query. It is never a date-only change, a `dateModified` bump, or a trivial edit whose purpose is to make the page look new.
- Google Search Central, "Creating helpful, reliable, people-first content": changing the date of pages to make them seem fresh when the content has not substantially changed is a warning sign of search-engine-first content.
- Google crawling infrastructure, "Myths and facts about crawling": there is no additional value in making pages artificially appear to be fresh by making trivial changes and updating the page date.
- After a substantial update, the visible last-updated date and `dateModified` may be updated to match the real change. A date change without that update is forbidden.

2f.7 How a row may become a site change.
- This step never opens a PR. Stage 02 runs only when the brief names one queue row. Path B: at most one open ranking change per site. A hero stays headline, short subhead and buttons only. Internal links go in body sentences. One owner page per term (the cannibal check in 2f.5). Search Console remains rank truth.

## Output

A "Refresh queue" section in the findings file, with columns: page, query, impressions, CTR, position, suggested action, dedupe key. One row per code above. Do not write `refresh:<url> none` for every sitemap URL. Record `refresh: pages-checked N, queued M` as the run result.

## What this step must not say

- Do not say a low CTR is caused by a weak title unless the live search result was inspected and recorded. The flag is a candidate.
- Do not propose a header, footer, nav, layout, template or hero change.
- Do not propose a new owner page from an incidental query. Do not invent a second owner for a money term.

## Audit

- Ran only on the weekly full crawl or a full audit, never on the daily 2a to 2d run.
- Every queue row has page, query, impressions, CTR, position, suggested action, and a dedupe key.
- No site change was opened as a merge from this step.
- No date-bump action appears in the queue.
- Every incidental row that hits a money term owned by another page is coded cannibal, not add-a-section.
- CTR-gap rows exist only for average position 1 to 3, with expected CTR taken from the sourced curve.
