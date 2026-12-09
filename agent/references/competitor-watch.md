# Competitor watch (daily run)

**PROPOSED (the owner, 2026-12-02, "competitor watching ... to know why and to already be doing the change on what we can do onsite"; format and competitor rules directed by Brynhild | JHAI keeper).** The rules are R52 to R54 in `../RULES.md`; this file is the detail. It applies to every business Ratatoskr runs for. No client fact belongs here: each client's competitors, directory hosts, city, pinned competitors and location come from that client's own Brain.

## Built in code, and what is not

Built: `apps/ratatoskr-runner/ratatoskr/competitor_watch.py` in the Brain's runner repo (snapshot, competitor selection, held-move test, page facts, diff, link classes, triggers, queue entries, Competitors section, cost model), wired into `daily.py` (after prework, beside the judgment sessions, joined before the codes are merged) and `render_email.py` (the Competitors section and its Queued rows). `competitor_watch.py seed --from-run <dir>` builds the first snapshot from a saved run.

Not built, and not accepted: the stage folder. `competitor-watch` stays in the "Not built yet" row of `../CONTEXT.md` as PROPOSED until the fleet and ai systems owner and the owner accept R52 to R54. The old weekly Monday 7 AM head-to-head job (1.x archive, `jhai-competitor-watch`) is superseded for the money terms: its scope (our rank against a named competitor, competitors above us) is covered daily here, and the Sunday table keeps the weekly view. The archive is read-only and untouched.

## 1. The saved list

Every daily run saves, per money term, the whole Google page 1 list it pulled (`prework.json` key `serp`): UTC time, location, device, depth 10, organic rows (rank, URL, host), our rank, local pack titles as text.

- File: the client's Brain, `work/seo/serp-snapshots/<YYYY-MM-DD>.json`, written in the same Brain PR as the findings file (`run_record.py findings-pr --add-file`). The run also keeps `<run>/competitor-snapshot.json`. The next run reads earlier lists from the Brain and falls back to earlier run folders under `--root`.
- This is the "saved prior results list of ranking URLs" `gsc-move.md` requires before any competitor claim.
- A dry run (`--dry-run`, run folder `<date>-dryrun-HHMM`) never writes to the Brain, opens no PR and is never read as a list. Dry-run, test-fixture and imported lists are skipped by the loader.
- Ranks are labeled `Google page 1, checked from <location>, <date>` and never mixed with Search Console averages or the rankings table. Our rank on a list is our host in the organic rows, else "not on page 1".
- Old lists: a list from the 1.x archive is history only. The 2.x loader reads only `work/seo/serp-snapshots/`. A depth 100 list is trimmed to the top 10 to compare, only for the same term, location, device and depth rule. Held moves need consecutive daily lists (gap of 4 days at most), so a list more than 14 days old is never used for them or for the 7-day Sunday baseline.

Snapshot (`schema` 1): `date`, `site`, `terms` {term: utc, location, device, depth, organic, our_rank, local_pack, or `error`}, `pages` {url: facts or `{"status", "readable": false}`}, `watched`, `scores` (top 40), `streaks`, `watch_log` (adds and drops with date, score, reason), `notes` (for example `referring domains UNVERIFIED: paid floor`), `dry_run`. No raw HTML; heading text is kept as 8 character ids (the diff needs only added or removed).

## 2. Who is a competitor (picking and caps) , PROPOSED (default, Brynhild setting the rest)

- Score every non-directory domain on page 1 across the money terms: score = sum over terms of term weight x position weight. Term weight = monthly search volume x 1.5 when the term has the client's city (city from the Brain's `factory/client.md` or the config). Position weight = (11 minus place) / 10. A domain qualifies on 2 or more money terms, or top 3 on any one; a host the Brain names in `factory/competitors.md` (named rows) qualifies on any appearance. The client's own host is never a rival.
- Watched set = top 8 by score + pinned (up to 2; a 3rd pin is refused and says so in the findings file, it needs the owner's yes) = at most 10. Re-scored every Sunday; each add and drop is logged with date and score in the snapshot's `watch_log`. Other days the watched set is the saved set; a host newly on page 1 is still snapshotted and can fire trigger (b).
- Drops: a scored competitor drops after 14 straight days off page 1 for all money terms, or when it is out of the top 8 at 2 Sunday re-scores in a row (a first miss keeps it one more Sunday while the cap allows). Pinned competitors stay until the owner unpins them (a Brain edit with his yes). History stays; snapshots are never edited.
- Whole page 1 is snapshotted every day. The email and the Sunday table show at most 3 competitors per term: the ones just above us plus anyone who passed us. The pinned competitor is the first row of the Sunday table.
- Search volumes are cached in the Brain (`work/seo/competitor-watch-volumes.json`, with the fetched date) and refreshed only when older than 30 days, in one batched keywords call.
- Directories and listing sites are never competitors; they stay in the listings step (`directory-gap.md`). The per-client list is `directories` in the config, each host with a dated source; the code carries one small generic default (job boards, social, search aggregators, cross-industry directories).

### Per-client config: `work/seo/competitor-watch.md`

One fenced `json` block (a plain `yaml` block also parses); plain notes around it. A missing key uses the default; unknown keys are kept and reported; a bad file falls back to the defaults and says so in the findings file.

| Key | Default | Meaning |
|---|---|---|
| `pinned` | `[]` | Hosts always watched, at most `max_pinned` |
| `directories` | `[]` | Per-client directory hosts |
| `known_rivals` | `[]` | Extra named competitor hosts beyond `factory/competitors.md` |
| `hold_lists` | 2 | Confirming lists for a held move (`CONFIRMING_LISTS`) |
| `max_scored`, `max_pinned` | 8, 2 | Watched cap |
| `max_email_lines`, `max_shown_per_term` | 3, 3 | Email caps |
| `max_rivals_per_term` | null | Cap on competitors per term |
| `max_page_fetches_per_run` | 200 | Safety bound on page GETs |
| `drop_days_off_page_1`, `drop_sunday_rescores` | 14, 2 | Drop rules (the second counts Sunday re-scores in a row) |
| `weekly_day` | `sunday` | The weekly pass: competitor re-score, "two re-scores" drop counting, weekly referring-domain pass, the full Sunday table |
| `must_react` | `["a","b","c","d"]` | Triggers that are ON (section 5) |
| `paid_calls_cadence` | `weekly:sunday` | `daily` or `weekly:<weekday>` |
| `name_rivals_in_email` | false | Whether the client's private email names competitor hosts (section 4). Set per client in that client's Brain; unset or unclear means false, and the findings file says `name_rivals_in_email unset: ask this client's keeper` |
| `service_descriptor` | `the same service` | Fills "a competitor that sells <descriptor>"; never a host, never a competitor's words |
| `city` | from `factory/client.md` | Local term weight |
| `observed_text_only` | false, or true when the Brain's `factory/compliance.md` has health or medical content | Page text is compared but never rendered in an email or a queue brief |
| `paid_hosts` | `[]` | Guest post and paid link hosts (record only) |

## 3. Held move

`CONFIRMING_LISTS = 2` is a named constant in the code, read from `hold_lists`. For a term and a competitor host, the relation on one list is `competitor ahead` (the competitor's place is lower than ours; us not on page 1 counts as behind everything) or `we ahead`. A move is **held** when the baseline list shows the old relation and the next 2 consecutive daily lists both show the new one (Brynhild's ruling, 2026-12-02: the first list showing the new place plus the next consecutive day's list; a gap day breaks it; `hold_lists` stays config). Example: baseline 2 Dec, first seen 3 Dec, confirmed and shown 4 Dec. So the first held move can be reported on the third list. With 2 lists or fewer no move is claimed (an internal `first sighting` line may sit in the findings file only). A one-day blip (ahead, behind, ahead) is not held. The two dates in the line are the two lists that agree. If Brynhild's reading was "two lists in total is enough", set `hold_lists` to 1; nothing else changes.

## 4. Competitors section of the daily email

Placed after Done and Queued, before the rankings table. At most 3 lines, biggest money term first (28-day Search Console impressions when the run has them, else the order in `work/seo/keywords.md`); on one term the largest swing in places first; beyond the cap the rest go to the findings file as `also moved: ...`. Must-react lines (section 5) are never capped out.

```
<competitor> passed us on "<term>": now #3, we're #6 (page 1 on <d1> and <d2>). What changed on their page: <diff> Our move: <action>, <status>.
We passed <competitor> on "<term>": now #2, they're #4 (page 1 on <d1> and <d2>). What changed on their page: <diff> Our move: <action>, <status>.
```

**R50 and the Sunday table.** R50 makes the daily client email a short digest with no tables, the same every day, with the Competitors section right after What changed; it does not edit this file. Where the two meet, R50 wins for the daily email: the Competitors lines follow the formats above, and the Sunday table (this file's weekly view) is built into `rivals.json` and the findings file and shown only in an email whose layout allows a table (the weekly comprehensive email, layout pending). Which email carries it is the renderer owner's call; the code here does not decide it.

**Naming competitors (Brynhild's ruling, 2026-12-02).** `name_rivals_in_email` is set per client in that client's own Brain config. A client's private report may name competitors (public copy never does); for the JHAI Brain it is `true`. The code default, for a client with no explicit value or an unclear rule, is `false`, and the findings file then says `name_rivals_in_email unset: ask this client's keeper`. While false, the client email names no competitor host: the lines say "a competitor that sells <service_descriptor>" and the Sunday table says "a competitor (1)", "(2)" per search. The descriptor is plain words about what the competitor sells, never the host and never their words. Host names stay in the findings details file, the queue briefs and `rivals.json`; the renderer prints the host only when the flag is true. For other clients read only their own Brain's notes through the flag; no client's facts go in this file.

A line may carry `New link: <host>, our move: <route>.` (section 6). A label line follows: `Google page 1, checked from <location>, <date>.` With no held move: exactly one line, `Watching N searches and M competitors on Google page 1. No changes held today.` (N = terms with a usable list, M = distinct competitor hosts on those lists). Never an empty section, never next to a competitor line. Sundays only (`weekly_day`; "Sunday table"): a short table, per money term up to 3 competitors, their place and 7-day change against the list 7 days earlier, or `no list 7 days ago yet`. Plain words only; no PR numbers, tool names or result codes.

## 5. Our move, triggers and the queue

Every competitor line ends `Our move: <action>, <status>`, linked to a queue entry the run creates before the email is rendered. Status: `Queued (<date>)`, `Shipped (<date>)` (needs a shipped type and a proof link, the R45 rule; a merge alone never writes it) or `Not an onsite fix` (links or listings; Needs you only when it costs money). The entry has a dedupe key (`competitor:<term>:<host>`), sits in the findings file and in Queued, and is the brief for the site's rebuild owner (for the JHAI site, the web development owner | Web dev, R29). Ratatoskr never edits the site and never starts a builder. A brief states the gap in our words; competitor text never enters a brief or any file we publish.

Triggers (config `must_react`, on by default), each queues an action in the same run and renders first:

- (a) a competitor passes us on a money term and holds: queue a gap check of our page against theirs (`Gap we can close:`);
- (b) a new competitor URL reaches page 1 for a money term, or a competitor page gets the exact term in its title: queue "confirm one dedicated page for the term and close the gap";
- (c) a competitor enters the top 3 where we are on page 1: queue a gap check;
- (d) a watched competitor gains 5 or more referring domains in a week: list the linking sites (section 6); free listings and sources go to the listings queue, paid ones to Needs you only.

Watch only (findings file and Sunday view, no queue item): title, main heading or schema changes and content updates on pages that did not move.

## 6. Page facts, diff and new links

Each snapshot saves for every non-directory page 1 page that is not ours: URL, final URL, status, title, main heading, visible word count, heading ids, JSON-LD `@type` values, visible updated date (or `dateModified`), and referring domains with the date they were counted. Plain GET, polite User-Agent, 10 s timeout, at most 8 at once, 120 s in total, one GET per page per day, no logins, no CAPTCHA solving. A page that cannot be read (403, 406, timeout, no text without JavaScript) is saved as `{"status", "readable": false}`.

The diff compares two saved snapshots of the same URL: a changed title or main heading; a word count change of 10 percent and 100 words or more; headings added or removed; schema types added or removed; a changed updated date; referring domains up or down by 3 or more, compared on paid days only (a non-paid day records `referring domains: carried from <date>`). It never quotes their text. Empty: `No change on their page we can see.` Unreadable: `their page could not be read`. The wording is "what changed on their page", never "why they passed us".

New links (a watched competitor whose referring domains rose, or that moved; at most 3 competitor pages per run): linking pages first seen in the last 7 days, with URL, host, first seen, anchor, DataForSEO rank and spam score, saved as `new_links`. Each new linking host gets exactly one route, first match wins: (1) `listing`, a free listing or directory (Brain directory list, or a business profile page): the listings queue (the existing `dir:` path), no spend, `Not an onsite fix`; (2) `added-to-list`, a page that links 3 or more of the page 1 competitor hosts, or a best-of roundup: `Not an onsite fix`, the sales and proposals owner or the owner decides; (3) `paid-or-guest`, sponsored, guest post, write for us, advertise, marketplace, press release, rel sponsored or ugc, or a Brain paid-list host: recorded only, shown as `New link: <host>, not pursued`, never a move; (4) `other`: findings file only. This run sends no outreach, drafts none and signs up for nothing (R4, `backlink-parity.md`).

## 7. Money, cadence and failure

- DataForSEO guard unchanged (R5): balance read first through the run's `DFS` helper, $2.00 run cap (the watch gets what the earlier steps left), $5.00 floor. Floor: `referring domains UNVERIFIED: paid floor` or `new links UNVERIFIED: paid floor`; the snapshot and the rest still save. Over the cap: `waits for the owner: over cap`.
- Free every run: the page 1 snapshot (already paid by the SERP pull), the page fetches, the diff and the held-move test. Paid: referring domains (one batched `backlinks/bulk_pages_summary/live`, about $0.024 plus $0.000036 a page), new links (`backlinks/backlinks/live`, about $0.02 a competitor page, at most 3), search volumes (one `keywords_data` call, about $0.09, every 30 days). Page-fact diffs and held moves never depend on a paid call.
- Cadence: `weekly:monday` ships by default (every watched competitor on Sunday; other days only a competitor that moved that day, which is the "daily mode switches on for it" rule). `daily` runs the referring-domain call every day. Per-run cost for a client with T terms and R watched competitor pages: SERP about $0.002 x T (free to the watch, paid by prework); referring domains about $0.024 + $0.000036 x R per paid run; new links about $0.02 per competitor page that gained domains (cap 3); volumes about $0.09 / 30 per day. the fleet and ai systems owner reads these from `competitor-watch.json` (`cost`, `paid_mode`).
- The watch never fails the run: any exception is caught, logged, recorded as `competitor-watch UNVERIFIED: <why>`, and the run, findings, row and email still go. Added time is bounded (120 s of fetches, 120 s for the backlinks call); it runs beside the judgment sessions. No email is sent by this step (R4).

## 8. Ported from the 1.x watch

Ported: the rank guard idea (a rank that disagrees with Search Console is held for a check, never printed), masked-result handling (a result with no resolvable host is dropped, never read as a rank), competitor detection and directory classes, backlink new-or-lost parsing and linking page classes, cost accounting. Dropped: the old Neon tables and `sites/<site>.json` config, the weekly email, `seo_agent` imports, depth 100 pulls, and everything that drafts or sends outreach or offers (R4).

## 9. `<run-dir>/rivals.json` (for the renderer)

Written every run, in the run folder only (dry runs too), also on a no-move day (empty lists, counts filled) and when the watch is UNVERIFIED (then a top-level `"unverified": "<reason>"` is added, and only then). Shape:

```
{"watched_rivals": int, "terms": int, "name_rivals_in_email": bool,
 "our_visibility": {"terms": int, "organic_page1_count": int, "map_pack_count": int,
                    "per_term": [{"term": str, "location": str, "map_pack_position": int|null, "organic_position": int|null}]},
 "moves":   [{"rival": host, "term": str, "kind": "passed_us|we_passed|new_page|new_rival|entered_top3|links_gain",
              "from": place|null, "to": place|null, "first_seen": "YYYY-MM-DD", "held_since": "YYYY-MM-DD",
              "our_move": str, "status": "Queued (<date>)|Shipped (live-checked)|Not an onsite fix", "descriptor": str}],
 "notable": [{"rival": host, "term": str, "change": "title|h1|schema|content", "observed_text_short": str, "descriptor": str}],
 "tests":   [{"rival": host, "term": str, "change": str, "started": "YYYY-MM-DD", "check_7": null|{date, place, others_shifted},
              "check_14": null|{date, place, others_shifted}, "verdict": "watching|working|not_working|unclear",
              "our_move": str|null, "descriptor": str}],
 "set_changes": [{"event": "add|drop", "host": str, "descriptor": str, "why": str, "date": "YYYY-MM-DD", "score": number}]}
```

**PROPOSED, `set_changes` (the owner, 2026-12-02: "make sure we're doing something about new competitor watches or are no longer competitors").** One entry per add or drop in today's watch log only (`select_rivals` log, the same entries saved in the snapshot's `watch_log`); an empty list on a quiet day; an older file without the key reads as empty. The email prints them first, before tests and moves, inside the same 3-line cap: `New competitor: <name>.` for an add and `No longer a competitor: <name>.` for a drop, then `and N more in Full details.` `<name>` is the host when `name_rivals_in_email` is true, else the `descriptor` (`a competitor that sells <service_descriptor>`), never the host. `why` and `score` stay in the findings Details (the client email carries neither). A pinned host never produces a drop entry. The drop rules, both applied on every day including the weekly day: out of the top 8 at 2 Sunday re-scores in a row, or 14 straight days off page 1 for all money terms (`drop_days_off_page_1`).

`moves` appear only after the two-list hold (section 3); `first_seen` is the first list that showed the new relation and `held_since` the list on which it became held; `from` and `to` are the competitor's places. `notable` comes only from snapshot diffs of pages that did not move (title, main heading, schema, content). Both lists are sorted by importance = term weight x position weight, largest first. `observed_text_short` is the observed text capped at 120 characters and is empty for `observed_text_only` clients. `descriptor` is the plain phrase for the email while hosts are unnamed. No `why` field and no causal wording anywhere. The renderer must not print `competitor` while `name_rivals_in_email` is false.

## 10. Competitor tests (PROPOSED, the owner via Brynhild)

When a watched competitor changes a page for a money term (title, main heading, schema type, or content, from snapshot diffs), the run logs a test in the client's own Brain, `work/seo/rival-tests.json` (same Brain PR as the snapshot; a dry run writes nothing): competitor, URL, term, change, start date, baseline place (their place for that term in the latest saved list before the change; null with a note when not on page 1) and the other page-1 places at that time. A test already open for the same competitor, term and change is not started twice.

Readings are taken from the saved lists at 7 and 14 days (`check_7`, `check_14`: date, place, `others_shifted`). A missing list at a reading date uses the nearest earlier saved list within 2 days, else the reading is `{"note": "no list"}` and the verdict stays `watching`. Verdicts, set from the 14-day reading, which is final: `unclear` when the term moved for everyone (more than half, `OTHERS_SHIFT_SHARE` 0.5, of the other page-1 domains moved 2 or more places, `OTHERS_SHIFT_PLACES`, the same direction between baseline and reading); `working` when they gained 2 or more places (`TEST_GAIN_PLACES`) by the reading and the next saved list still shows the gain (held); `not_working` when flat or down, or when the gain did not hold on the next saved list; `watching` until the 14-day reading, and until a list after it exists. A `working` test becomes one queued change for our own page that adopts the pattern (structure, phrase placement, section type), in our own words, never theirs, inside the craft cap and R29 (for the JHAI site, queued for the rebuild owner). If a ranking change is already open on the site the item waits and says so. It is queued once (dedupe key `rival-test:<term>:<host>:<change>`). Wording is always "their change and their rank moved together", never "proven cause" and never "why". Constants live in the code.

## 11. Our visibility, the map pack and the organic gap (Brynhild's rulings, 2026-12-02)

**Map pack placements never count as ranking.** `rivals.json` carries `our_visibility`, computed from the saved snapshot and never assumed: `organic_page1_count` (our host in the regular Google top 10) is the headline and comes first; `map_pack_count` is secondary and is never added to it; both are out of `terms`. Map pack position comes from the pack items saved with the list (`local_pack_items`: title, domain, rank), where ours is the item whose normalized title equals the client's `Public business name` in its Brain `factory/facts.md`; null when absent, and UNVERIFIED when the Brain has no such row. The email prints the regular top 10 first and labels the map pack "map pack, not a ranking". Map pack presence is never given as a reason for not ranking organically. The split by where each search was checked from (the saved location) is kept with the counts, and a dated fact goes in the client's Brain config under `Facts`.

**`in_both`.** Per term the snapshot lists businesses in the map pack AND the organic top 10, matched by domain. DataForSEO often gives a pack item an empty domain or `google.com`; such an item is matched only by its title when that title is a business name in the Brain's `factory/competitors.md`, otherwise it is recorded unmatched (`pack_unmatched`), never guessed. Our own business is not listed. Each such business becomes the first competitor test (change `in_both baseline`, baseline place = its organic place), read at 7 and 14 days like any other.

**Standing organic gap.** Every run writes the findings section "Organic gap, top 5 terms" and ONE standing queue item (dedupe key `organic-gap:standing`, updated daily, never a new item each day) for the site's rebuild owner (for the JHAI site, the web development owner | Web dev). For the 5 terms with the largest term weight (the weight that scores competitors) it lists the regular top 10 pages (hosts also in the map pack flagged "not a ranking"), and what our page lacks, as observed facts: whether a dedicated page for the term exists on our site; exact phrase placement in title, main heading and opening line, theirs against ours; word count; links into our page from the run's anchors data (theirs are not knowable, and the section says so); referring domains from the weekly batch, labeled with the date they were counted and "carried" when not today's. It never copies competitor text and describes the gap in our words. The item respects the craft cap and the one-open-ranking-change rule (it says it waits when one is open). The Queued list in the email gets one plain line, with no host names unless `name_rivals_in_email` is true. This job edits no site.
