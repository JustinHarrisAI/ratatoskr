# Daily email

The rules are R45 (Done and Queued), R46 (the top section), R47 to R49 (trend, craft cap, wording), R50 (the digest) and R72 (the improving block) in `../RULES.md`. It applies to every business Ratatoskr emails; no client fact belongs in this file. The template and the subject count stay under R24 (as amended by R31). The renderer is `apps/ratatoskr-runner/ratatoskr/render_email.py` in the Brain's runner repo; it fails the tests, not the send, when this file and the code disagree.

## The client email (R50): a 30 second digest

R50 is PROPOSED, and R51 and R55 (PROPOSED) amend it (R55: with no live counts the headline is counted from the latest SERP snapshot, else `not measured`; the Search Console average is Details only): the headline is the live organic top 10 count, the map pack is a separate line, the trend states its found cause, and the cause fix is queued (rows 1, 3, 3b and 4 below follow R51). R72 (PROPOSED) adds the improving block as row 1b, before What changed, and does not reorder or rewrite the other rows. Where R50 and R51 differ from the R45 to R49 layout described further down, they win once approved. The client copy is built in the JHAI email kit (template marker, kit header and footer, kit lint), has no tables, and is the same every day. Nothing in the code, tests or rules depends on the weekday. The comprehensive weekly email goes out on Sundays; its layout is pending and is not described here.

| # | Part | Rule |
|---|---|---|
| 1 | Subject, repeated as the on-page title | One plain sentence from data (R55): what changed today, the organic count, and one tail by the priority (trend rule fired, then money-term impressions down more than 20% in 28 days with no holiday, then money clicks). `<site>: nothing changed today, Google top 10 today is Y of N key searches, and impressions on them have slid for 3 weeks, mostly from 4 retired blog posts now redirected`. With no live count and no snapshot the count slot is exactly `Google top 10 not measured today`. The tail names the found cause from trend.py, or says `cause not found yet`. Never the map pack count, never the Search Console average. |
| 1b | `Are we improving:` | R72, before What changed and every later body part, in every daily email. Three answers, no tables. (1) `Are we improving: Yes.` or `Are we improving: No.` then the number: money-term impressions, last 28 final days against the 28 before, the two counts, the percent change, the two windows, the source and the pull date (`Are we improving: No. Money-term impressions 9,800 vs 12,400 (-21%) in 3 Nov to 30 Nov against 6 Oct to 2 Nov (Google Search Console, final, pulled 4 Dec).`). Yes only when that number is up more than 5%; otherwise No (flat or down). With no Search Console pull, exactly `Are we improving: not measured, no Search Console <file or export> on file.` Never a guessed Yes or No, never an invented number. (2) If No, the next line is Why in plain words from the trend check (`Why: 4 retired blog posts that held 82% of the lost impressions were folded into other pages on 15 Oct.`), or exactly `Why: cause not found yet, checking.` Omit Why when the answer is Yes or not measured. (3) `What we're trying:` in every email, each on-site fix as one line: the change, the search it targets, who ships it (the web development owner for site edits), the date it goes live, and how we will know it worked (the metric and the 7-day or 14-day check date). With no on-site fix queued: `What we're trying: no on-site fix is queued. Reason: <why>. Next ship date: <date>.` Every finding maps to a fix in this block or to a Needs you line here; a finding never sits only in Full details. A bare `No changes shipped today.` or a bare `Nothing changed today.` is banned; those lines must add the reason and the next ship date (see Nothing shipped below). The Dec 2 layout and the other R50 rows stay in their current order after this block. |
| 2 | `What changed:` | Shipped work (the Done types and proof in the table below); otherwise `Nothing changed today. Reason: <why>. Next ship date: <date>.` (R72; a bare `Nothing changed today.` is banned). R55: a page-one crossing computed from the Search Console 28-day average includes the map pack, so it is not a ranking move and goes to the findings Details only, labeled as that average. A window under 50 impressions is not called. At most 3 items, then `And N more in Full details.` |
| 2b | `COMPETITORS` | Right after What changed, in every daily email. See Competitors below. |
| 3 | `Where you stand:` | R62, AEO first: three lines. Line 1 is `Where you stand: Google AI answers: 5 clicks, 705 impressions (Nov 3 to 30, Google Search Console, exported Dec 2).` (Search Console export, plain counts, 28 day window, source, export date; a stale export says `exported Nov 20, 12 days old`; none says `not measured, no Search Console export on file`; no ratios or delta words), optionally followed on the same line by the ChatGPT check (`ChatGPT cited example.com for 4 of 21 money searches (ChatGPT sample, 2 Dec).`, verified terms only, omitted when none; Perplexity not measured). Line 2 is the organic line and leads with `Google top 10 today: Y of N key searches.` Y is the organic top 10 count (R55 lookup: `organic_page1_count` and `terms` from rivals.json or competitor-watch.json, top level or `our_visibility` or `visibility`; else counted from the latest SERP snapshot on or before the run date, labeled `, from the 2 Dec snapshot`; else exactly `Google top 10: not measured today.`). Then the trend: while the R47 rule fires, `Their impressions are down.` and the found cause in plain words from trend.py (`Down since 31 Oct, mostly from 4 retired blog posts now redirected.`), or `Their impressions are down, sliding each week since <peak date>. Cause not found yet, checking.`; otherwise `Their impressions are up|flat|down.` (28 days against the prior 28: up above +5%, down below -5%, flat between). A count of 0 is stated as `0 of N`, never softened (no normal, typical, expected, in line with). Never an average position; never week over week; never the Search Console average. |
| 3b | `Map pack: X of N.` | A separate, smaller line right under Where you stand. X is `map_pack_count`, or from a snapshot the terms whose local pack titles hold the client's Public business name from `factory/facts.md` (`Map pack: X of N, from the 2 Dec snapshot.`). Omitted when the count is missing; never shown with `not measured`. Map pack placements never count as ranking: never added to Y, never combined with it, never in the subject. |
| 4 | `Next:` | The one `[NEXT]` change in plain words (verb, page, what changes). Queue order (R51, R55): when the organic count is 0 of N, the organic-gap item (`Get your N money searches into the regular Google results`) first; then the cause restore (`Restore, consolidate or retarget the N retired <pages> now <redirected or removed>`, owned by the per-client site session) first, then flagged organic-gap items (`Get <term> into the regular Google results`, from a queue entry flagged `organic_gap`), then every other row. The ownership line (`Queued for <session name>.`) follows only when it is 60 characters or fewer. The full queue stays in the findings Details. |
| 5 | `Leads from search:` | Half line: `X vs Y` when counts are available, else exactly `Leads from search: not tracked yet.` Windows and source go to the Details. |
| 6 | `Needs you:` | One line, only when a priced recommended decision exists (R49 item 7). Price, why, place and date in the line. Omitted otherwise. Options never appear in the client email. |
| 7 | `Full details` | One link to the findings file. |

### Moved to the findings file Details section and the internal copy

The daily run adds a `Details` section to the findings file (`render_email.py` `details_md`, called by `daily.py`). It holds the queued rows with their counts, the shipped list, the 28-day rankings table, the 12-week table, clicks and impressions with their windows, the trend line and cause detail, the leads source and windows, the competitors detail (watch line, every test, every move with its status, the notable list, saved page-one snapshot dates), the Needs you recommended item and options, and the run row, status, paid cap, sources, the R24 code count and PR links. `<out-name>-internal.txt` beside the client copy holds the previous full body plus the internal lines. The sender sends the client copy only and still refuses a render without the template marker.

### Competitors

Input: `<run-dir>/rivals.json` (or `render_email.py --rivals <json>`), written by the competitor watch job.

```
{"watched_rivals": int, "terms": int,
 "moves":   [{"rival": host, "term": money term, "kind": "passed_us"|"we_passed"|"new_page"|"new_rival_on_page_one",
              "from": place|null, "to": place|null, "dates": ["YYYY-MM-DD"], "our_move": plain words, "status": "held"|"watching"}],
 "notable": [{"rival": host, "term": money term, "what": plain words, "date": "YYYY-MM-DD", "ranking_change": bool}],
 "tests":   [{"rival": host, "term": money term, "change": plain words, "started": "YYYY-MM-DD", "check_7": null|object,
              "check_14": null|object, "verdict": "watching"|"working"|"not_working"|"unclear", "our_move": plain words,
              "verdict_date": optional date, "rank_from": optional int, "rank_to": optional int, "new_verdict": optional bool}],
 "set_changes": [{"event": "add"|"drop", "host": host, "descriptor": plain words, "why": plain words, "date": "YYYY-MM-DD", "score": number}]}
```

`set_changes` is PROPOSED (competitor-watch reference section 9): today's adds and drops of the watched set. A missing key reads as none.

| Case | Output |
|---|---|
| Watch line | `Watched N competitors across T searches this morning.` N and T must be integers. With no valid counts the whole section is omitted. A valid file with nothing readable under it shows the watch line and `No competitor changes today.` |
| Test, started on the run date, watching | `competitor.example changed its title for <term> on 2 Dec. Watching, verdict 9 Dec.` Verdict date is `verdict_date`, else the start plus 7 days. |
| Test, new verdict (`new_verdict` true) | working: `competitor.example's title change for <term>: their rank moved with it (5 to 2). Our move: <our_move>, queued.` not_working or unclear: the same shape with `not working` or `unclear` and `(their rank: 5 to 7)` when ranks are given. A test with no new verdict is not shown. |
| Held move | One line: competitor, search, from and to places, the date or dates, `Our move: <our_move>.` |
| Set change, on the day it happens | Add: `New competitor: <name>.` Drop: `No longer a competitor: <name>.` `<name>` is the host when `name_rivals_in_email` is true, else the descriptor (`a competitor that sells <service_descriptor>`), never the host. No why and no score in the client copy; both stay in the Details. |
| Cap | At most 3 lines in all, set changes first, then tests, then held moves; then `and N more in Full details.` (N counts all three). |
| No test line and no held move | The single most notable watch-only change (a ranking change first): `competitor.example updated its title for <term>. No ranking change yet.` when `ranking_change` is false, otherwise `... Its ranking for this search changed.` Else `No competitor changes today.` |

Held means the worker marked the move `held`; a `watching` move stays in the Details. The email says what changed and what we are doing, never why: no `caused`, `proven` or `because`. A malformed entry is skipped, never a crash.

### Leads counts input

`<run-dir>/lead-counts.json` (or `render_email.py --counts <json>`), read by the orchestrator from the CRM: `{"leads": {"status": "ok", "current": int, "prior": int, "source": "...", "window": ["YYYY-MM-DD", "YYYY-MM-DD"], "prior_window": optional}}`. Order of use: (a) status ok with integer current and prior (0 counts; a bool or string does not) gives `Leads from search: X vs Y`, and a missing prior_window is the 28 days before the window; (b) the lead reader; (c) `Leads from search: not tracked yet.` Never estimated. Unreadable or malformed JSON falls through.

## The R45 to R49 layout (now the Details and the internal copy)

The sections below describe the long layout. The client no longer reads it; the same facts are in the findings Details and the internal copy.

## What Done may hold

A Done item needs one of four types and a proof link.

| Type | Means | Proof link |
|---|---|---|
| `site-live` | A change is live on the site | The live page, or the PR that shipped it |
| `listing` | A listing was claimed or signed up | The listing URL |
| `published` | A post or page went live | The live post or page URL |
| `created` | An asset was made and delivered | The delivery link, or the PR |

An item with another type, or no `http` proof link, is dropped from Done. The renderer reads shipped items from the `shipped` list in `codes.json` or `prework.json`: `{"type", "title", "detail", "proof"}`.

## What never counts as done

Research and checks: exact phrase placement, URL Inspection, outbound links, PageSpeed, SERP reads, backlink reads, and "saved the findings to the Brain". They are results. They feed the Queued list and the findings file, and the findings file link stays in the email.

## Nothing shipped

A bare `No changes shipped today.` is banned (R72). Done says `No changes shipped today. Reason: <why>. Next ship date: <date>.`, then `Next change in progress:` and the first queued change. The reason is why nothing went live (for example the fix is with the web development owner and not yet merged). The next ship date is the due date of that first queued change. If nothing is queued either, the same first line still gives the reason and the next ship date; do not drop those two facts.

## Queued wording

Each row is a verb, the page and what changes. Examples of shape:

- `Add 5 money phrases to the first sentence on /`
- `Claim the free listing on <site>`

Never "check" or "verify" as the work being queued. The detail line may carry the source and date (R21).

## Title line and subject

The title line reads `<n or No> changes shipped, <n> changes queued, <n> need your call.` The need-your-call number and the Needs you count both equal the number of priced recommended options shown (at most 3), never the count of all paid options. The subject count is R24 and R31 unchanged: action codes are changes to make, so a code that is only a check is not counted.

## Top section (R46)

The email opens with the outcome, in this order, each line with exact dates. Windows: the last 28 final days against the 28 before.

| # | Line | Rule |
|---|---|---|
| 1 | `Leads from search: ...` | From site tracking (HighLevel or PostHog) with source and dates. With no tracked count: `Leads from search: not tracked yet`. Never estimated. |
| 2 | `Clicks from money searches: X vs Y` | Sum of Search Console clicks on the exact money terms. Under 20 clicks, counts only, no percentage. `Whole site clicks` is a smaller line under it. |
| 3 | `Money searches on page one: X of N (Y in the top 3). Z not showing in Google yet.` | N is every money term. Page one means the term's 28-day average position on its own page is 10 or better; Z is terms with no query row. One definition line with the window, then the same count for the prior 28. |
| 4 | `Money-term impressions: X vs Y (+n%)` | Then 12 weekly rows (Monday to Sunday). Holiday weeks are marked: Thanksgiving week, and any week touching 22 Dec to 3 Jan. A week with fewer than 7 final days says `N days, partial week`. Year over year only once Search Console has 13 months; otherwise it is omitted. |
| 5 | `All searches, including ones we don't target: X vs Y` | Secondary, small. |

Never in the top: a 7-day or week-over-week comparison, or average position (site-wide or money-term). Site-wide average position lives in the findings file.

Calling it: money-term impressions down more than 20% with no holiday week in the window is a drop, and the next line names a checked cause or says `cause not yet found, checking`. A fall of more than 20% inside a holiday window is reported as down, not a drop. The sentence `Fewer impressions on searches we don't target. The searches that bring clients held steady.` prints only when untargeted impressions fell 10% or more and money terms moved within 10%.

Subject: `<site> search: <n> clicks from money searches, <x> of <N> searches on page one`. The counts are the section's counts.

Plain words, throughout: `the opening line` (not first sentence), `the main heading` (not H1), `the page for this search` (not owner page). Run row, status, paid cap, PR links, tool names and codes sit in the last paragraph, which starts `Internal:`, and in the findings file.

Needs you shows at most 3 recommended options, each with a verified price, why and what it should do. Options without a verified price are counted and left in the findings file. `low data` is used only under 50 impressions in a window and is explained when shown. The rankings table says `28-day average`; its move is against the prior 28 days.

Data: `raw-gsc/top28.json` in the run folder, read free from Search Console (final data) when absent.

## Amendments (R47 to R49)

R47, R48 and R49 are PROPOSED amendments to R45 and R46 (R50 then amends the client layout, above). Where they differ from the text above, they win once approved: the Nothing shipped paragraph (the next-change block is gone), the Title line and subject paragraph and the subject line in the Top section, the `Internal:` paragraph, the partial-week row in line 4, and the leads line in line 1.

### Trend rule and cause check (R47)

| Step | Rule |
|---|---|
| Weekly series | Exact money terms per full Monday to Sunday week, last 12 full weeks ending on or before the Search Console window end. Read once as date and query rows, and once as date, query and page rows, free and final. A partial week is not in the table or the rule. |
| Holiday labels | `Thanksgiving week` (the week holding US Thanksgiving, any year) and `Holiday week` (any week touching 22 Dec to 3 Jan). They stay in the table. |
| Fires when | Impressions fell in each of 3 or more full non-holiday weeks in a row. Holiday weeks are skipped. N is the count of falling weeks. |
| Line | Under the money-term impressions number: `Down each week since the <date> peak (<peak> to <latest>[ before <holiday>]). <cause sentence>`. `before <holiday>` only when the next full week is a holiday week. |
| Cause check (free data only) | Per-term and per-page split by week with each one's share of the gross fall; live status and redirect chain now for the pages that lost the most; merged site PRs from the last 60 days that name the page or its redirect target, by Pacific merge date; page-one hosts new since the earliest saved SERP snapshot. |
| Naming a cause | Only when the pages that lost hold at least 80% of the gross fall, each of them now redirects or is retired, and a dated merged change that retired or redirected it predates the first low week. The sentence is plain words with no PR numbers: `Cause: <n> pages that held <x>% of the lost impressions were folded into other pages on <date>.` Anything weaker, or any read that failed, is exactly `Cause not found yet, checking.` |
| Findings file | The daily run adds a `Money-term impressions trend` section (weekly series, per-term and per-page tables, redirect chains, PR numbers and dates, competitor hosts, verdict, what was and was not checked, and a secondary observation for a holiday week) and a `Craft cap` section. The email never carries them. |

Page-level rows count an impression once per page shown, so page totals can sit a little above the term totals; each table's shares are within that table.

### Craft cap (R48)

An element (title, main heading, opening line) holds the page's Primary term plus at most one variant. The row builder reads what the element holds now from the live page text saved with the run, then: adds the main term when it is missing; adds the one variant (the page's other term with the most 28-day impressions that the element does not hold) when it holds none; makes no row when it already holds the main term plus a variant; lists it in the findings file as over cap when it holds more. Phrases that fit nowhere become one body-copy row for the page: `Work these N phrases into the body copy of the <page>`, covers N fixes.

### Row and panel wording (R49)

- Counts equal rows. A row that covers several fixes says `Covers N fixes.` The listing row says `Covers the search <term>.`
- The first Queued row is marked `[NEXT]`. Done with nothing shipped names the reason and the next ship date (R72). A bare `No changes shipped today.` is banned.
- Rows that change the client's site end `Queued for <session name>.` The session name is per-client runner config; when unset it is `the site builder`. This file names no client.
- Pages: `home page`, or a plain name from the slug (`AI automation page`). Exact paths live in the findings file.
- Needs you: `Recommended: <site> at <price>. Its page is at place <n> on Google page one for '<term>', <date>.` only for a listing whose page is organic rank 10 or better in the run's saved SERP data with a price read. Everything else is `Option, not recommended: <site> for '<term>'. <reason>.` With none recommended the panel says `Nothing needs you today.` and the options stay listed.
- Footer: no `Internal:` line. The internal copy is written beside the client copy as `<out-name>-internal.txt` (run row, status, paid cap, source lines, action-code count, PR links). The sender sends the client copy only and still refuses a render without the template marker.
