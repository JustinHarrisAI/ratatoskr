# Stage 03: blog gate

Draft; becomes final when its B2 replay passes. The gate decides whether a post is written, folded, promoted, pruned or refreshed. Ratatoskr briefs and judges; it builds nothing (R29, R38). Skill: `blog-gate` (rules R30 to R41).

## Inputs

| Source | File | Section | Why |
|---|---|---|---|
| Outside | DataForSEO Labs keyword suggestions and related keywords for each money term's topic | Volumes come with them | Candidate source for check 1. The paid pull follows R5 (balance first, $2.00 run cap, $5.00 floor) |
| Outside | DataForSEO SERP live advanced People Also Ask items on each money term, volumes from Labs keyword_overview | Items of type people_also_ask_element, field title | Candidate source for check 1 (R5 as above) |
| Outside | Optional Reddit and Quora questions as JSON, gathered with Apify | Question strings | Candidate source; needs a volume lookup like People Also Ask |
| Brain | Search Console pulls: query and query x page for 28 finished days, date x query x page, and the 180 day and 13 month per-post pulls via the runner | Rows whose stem set equals the candidate's; post URLs | Checks only (checks 2 to 5, page and `is_owner` rows), fold, promote, refresh, demand-fall, prune. Never a candidate source (R41). Free pulls only (R5) |
| Brain | `work/seo/keywords.md` | Full table | Money terms (check 2), owner pages (check 3 owner-serves, check 4) |
| Brain | `work/seo/blog-posts.csv` | Full file | The post register: publish dates, queries, parents, recheck dates, reviewer fields |
| Brain | `work/seo/core-updates.md` | Full file | Core update windows; no prune batch starts inside one |
| Brain | `work/seo/post-history.json` | Full file | Stored weekly per-post history, past the Search Console retention limit |
| Brain | `work/seo/blog-decisions.jsonl` | Full file | The decision log: read for the 14 and 90 day keep-or-kill outcome reads and the counterfactual reads of skipped queries (R39, R40) |
| Brain | `factory/facts.md` | Location rows | Location tokens for check 5 and the draft intent check |
| Brain | `factory/services.md` | "What the client sells" | A promote only for a listed service; its URLs are owner pages for check 3 |
| Brain | `factory/competitors.md` | Table, first column | Brand names for check 6: skip rows whose Site starts with `n/a`; a parenthesised alias is a second name. Absent file gives `brand_names` null; present with no named rows gives `[]`. `own_names` come from the client's own name and own brand terms. The owner adds other third party brand or partner product names to this file; no new file format |
| Brain | `factory/compliance.md` | Full file | Regulated flag and the compliance skill (R10, R37) |
| Agent | `references/skills.md` | The `blog-gate` row | Which skill to load |

Every Brain file is the business's own Brain, never a shared runner folder (R14). A missing file or field is a Brain data gap (R27): `UNVERIFIED: <reason>`, never `none` (R2).

## Process

1. Load skill `blog-gate`. Run it only in the weekly R20 slot or from a Path A brief that names a post, never in the daily run (R30).
2. Part A, the gate: gather candidates from outside evidence only (R41), merge records with the same stem set, then run checks 0 to 8 in order on each candidate (evidence, money term, serving, parent, intent, brand and person, page exists, ceiling and write), then rank and cluster (R32); the ceiling applies only if the owner sets one (R33). Write one decision line per candidate in the findings file.
   Call order: `decide_candidate` per candidate with the ceiling off; then `run_notes` over the run's candidate records, writing its note lines to the findings file header (one note when any record has `brand_names` null: brand list missing, writes carry `review=brand-unchecked`); then `group_overlap` over the (line, record) pairs, which applies the ceiling to winners only. A `defer-overlap group=<id>` line is not a skip: nothing is written and the candidate is re-checked next run against the register.
   Check 6 (brand and person, T8e): `skip-6 reason=brand` or `skip-6 reason=person`, after the check 5 sub checks and before page exists (check 7, `skip-3 reason=page-exists`); check 8 is the ceiling and write. With `brand_names` null the check does not block and a would be write carries `review=brand-unchecked`.
   Check 3 runs in this order: owner serves, page serves, register collision, single stem (the owner listed owner-serves, page-serves, single-stem; the order above is what is implemented), then checks 4 and 5. An owner-serves skip (`gate:<q> skip-3 reason=owner-serves`) routes to the existing on-page fold or ctr path (stage 01 and the existing POST nodes); it is never a post candidate. A single stem query is `gate:<q> skip-1 reason=single-stem`: nothing is written, re-evaluate next week. Gate input per page carries `is_owner` and an optional `synonyms` list; the candidate carries `regulated` (true, false or null, from the Brain compliance file) and each money term may carry `primary` and `gsc_impr`. Search Console only checks a candidate in checks 2 to 5. Four additions are not in the owner's ruling and the owner may switch each off with a cfg boolean (default true): T4e `parent_share`, T8c `research_intent`, T8d `job_seeker`, T4f `page_exists`. T4e drops the stems of Brain location tokens and of near me from each term's stem set before counting the 50 percent share (an all-location term keeps its full set). T8d covers job seeker and income seeker audiences: the job words, earn earning earnings income rich, the phrases get paid and make money, and the character $.
3. Part B, weekly: SHIP checks on each draft PR, fold and promote (R34, from 14 days of age, before the 56 day wait), prune (R35), refresh and demand-fall (R36; `post:<url> fold-review target=<term>` or `post:<url> refresh reason=demand-fall`), and for a regulated business the reviewer gate (R37). One result line per post.
4. Hand off by role (R38): Ratatoskr briefs and judges the result. Site PRs for posts, folds and prunes go to the web development owner's worker, which builds them (R29); one ranking change per site at a time (R19). A per-client the client keeper owner routes the question to Ratatoskr and gives the verdict on the draft. the social media owner does not use the gate.
5. Once a change is live, queue its URLs and request indexing (R25).

The gate decides, no filler. A client demand for a posting cadence is a business decision for the owner under R8; the gate does not bend to it.

## Audit

| Check | Pass Condition |
|---|---|
| One decision per candidate | Every candidate has exactly one `gate:` line, and no `write` follows a recorded skip for the same query |
| Ceiling | No ceiling applies unless the owner sets one; with one set, `post-ceiling:<site> <used> of N` is recorded and no month passes N (R33) |
| One result per post | Every post has one `post:` or `prune:` line, plus an UNVERIFIED line for each check that could not run |
| Slot | The run was the weekly R20 slot or a Path A brief naming a post (R30) |
| Regulated | No post of a regulated business left draft without reviewer fields and a passed compliance check (R37) |
| Outside source | Every candidate has an outside source and a volume; none came from Search Console (R41) |
| Paid pull | The DataForSEO pull checked balance first and stayed within the $2.00 run cap and the $5.00 floor (R5) |
| Proof | Every number carries its source (DataForSEO or Search Console) and date (R1, R21) |

## Outputs

| Artifact | Location | Format |
|---|---|---|
| Decision lines | Brain `artifacts/YYYY-MM-DD-seo-findings.md` | `gate:` (a write carries review flags: `review=R10` on a regulated client, `review=brand-unchecked` when no brand list, both as `review=R10,brand-unchecked`; a regulated write goes to the reviewer step: drafts only until the named reviewer and the Brain's compliance check pass, R10; with reason where one applies, for example `skip-5 reason=no-research-intent`), `ship:`, `post:`, `prune:`, `strip-term:`, `batch`, and (only with an owner set ceiling) `post-ceiling:` lines, each carrying the threshold IDs it used |
| Post register rows | Brain `work/seo/blog-posts.csv`, by PR | One row per briefed post |
| Candidate record | Findings file | Per candidate: query, sources, volume, paa_serps, topics, merged by stem set |
| Decision log | Brain `work/seo/blog-decisions.jsonl` | One line appended per gate decision: date, code, url or query, threshold IDs, metric values (R39) |
| Brief for the build | The issue thread | Brief per `references/handoff.md`; one named post or change |
| Run report | The issue thread | Outcome first, then "Needs you" or "Needs you: nothing" |
