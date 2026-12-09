# Stage 01 step 2a: Search Console rank move

Run from `stages/01-onsite-audit/CONTEXT.md` step 2a, after cannibalization and striking distance. Rank truth is Search Console. A live Google rank is never the move. This step never proposes a site change and never changes the strike result.

Windows: the last 7 finished Search Console days (`dataState=final`), against the 7 finished days before them. Use daily query x page rows for the owner URL named in `work/seo/keywords.md`. The window average is the sum of (that day's owner impressions times that day's owner position) divided by owner impressions in the window. A day with 0 owner impressions is not a date with impressions.

Owner position (used by stage 01 and every report): the `position` of the owner page's row in the 28-day query x page data (query equals the term exactly, page equals the owner URL, `dataState=final`), rounded to the nearest whole place (x.5 rounds up) for the bands 1 to 3, 4 to 15 and worse than 15. No owner row is "no position". Never a single day, the query-only position, a site-wide average, or a row with 0 impressions.

Data rules. Every Search Console request here carries `country equals` the business's target country (R67; the runner's `common.gsc_query` adds it). The window end is the latest date in a Search Console response requested with `dataState=final`, never today minus a fixed number of days. Daily rows come only from a request with dimensions date, query and page for the exact term, and only rows whose page is the owner URL count. A query-only or date-only response is never a position: a date row with 0 impressions and position 0 is not a rank.

## Steps

2a-move.1 Inputs.
- Search Console did not answer, or answered with an error: `move:<term> UNVERIFIED: no Search Console daily`. Stop.
- Search Console answered and the owner page has 0 impressions for the term in both windows: `move:<term> not-applicable: no owner impressions`. Never `UNVERIFIED` in that case. It does not by itself make the run degraded. Stop.
- No owner in `keywords.md`: `move:<term> not-applicable: no owner in keywords.md`. Stop.

2a-move.2 Size of the windows.
- Either window has fewer than 30 owner-page impressions, or the later window has owner-page impressions on fewer than 3 dates: `move:<term> low-data`. Record both averages, both impression counts, and how many later dates had owner impressions. Stop.

2a-move.3 Size of the change.
- Let D be the later average minus the earlier average, computed from the unrounded averages, then rounded to 1 decimal. A higher number is worse.
- If the absolute value of D is under 1.0: `move:<term> none`. Stop.

2a-move.4 One bad day.
- Drop the later window's single worst date (the date with owner impressions whose position is the highest). Recompute the later average on the remaining dates. If that leaves no owner impressions, the recomputed change does not meet 1.0.
- If the absolute change after that drop is under 1.0: `move:<term> one-day`. Record that date, its owner impressions, and its average. Stop.

2a-move.5 Real move.
- D is 1.0 or more: `move:<term> down N`.
- D is -1.0 or less: `move:<term> up N`.
- N is the absolute value of D, rounded to the nearest whole place. Record both averages and both impression counts.

## What this step must not say

- Do not say the owner page is the regular Google result at the Search Console number. Search Console can count a map pack listing that links to the owner page.
- If a live Google results pull for this term is on hand, record as evidence only: the map pack place, whether the owner URL appears in the organic results, and the first page on this site that does appear in the organic results, if any. Read the result `url`, never the breadcrumb label. Map pack items are recorded by title only; their redirect `url` is not resolved. This does not change strike or move.
- Any rank printed for a money term, in a run report or an email, is the owner position above, labeled "Search Console, owner page", with its window and impressions. Never the query-only position, a site-wide average, or a page that is not the owner. UP or DOWN comes only from `move:<term> up N` or `down N`. A live Google or DataForSEO rank goes only on a separate line labeled "live check, not Search Console".
- Do not say there were no site changes unless the run listed ranking site changes merged during both windows.
- Do not say a competitor caught up, or shipped new pages, unless a saved prior results list of ranking URLs for this term exists to compare. Otherwise record `competitor:<term> UNVERIFIED`.
  - The saved prior results list is the dated Google page 1 snapshot in the Brain, `work/seo/serp-snapshots/<date>.json` (`references/competitor-watch.md`, PROPOSED R52). The rules above are unchanged.

## Audit

- Every money term has exactly one `move:<term>` code from the list above.
- `low-data`, `one-day`, `UNVERIFIED` and `not-applicable` (including `not-applicable: no owner impressions`) are never written as `none`.
- No site change was proposed from this step.
