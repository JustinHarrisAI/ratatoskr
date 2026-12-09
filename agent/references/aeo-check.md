# Stage 01 step 2b: AEO check (AI answers)


Google AI answers (AI Overviews and AI Mode) are measured in Search Console first: the Generative AI performance report gives clicks, impressions and CTR (`gsc-ai-overview.md`, R57 to R61). This audit comes second: it measures ChatGPT, Perplexity and the other tools Google cannot see, and is never the Google AI Overviews number and never a click count.
Run from `stages/01-onsite-audit/CONTEXT.md` step 2b. AEO counts the same as classic SEO. Do steps 2b.1 to 2b.8 in order. Every step records exactly one result code from its list; a step with no code is a skipped step. Check only the owner pages named in `work/seo/keywords.md`, the pages named in 2b.3, `/robots.txt` and `/llms.txt`; never crawl the site for more. Never propose a separate AEO page, a new owner page, a title, H1 or first-sentence change, a hero change, a nav, header, footer or layout change, schema as a citation lever, or a paid AI-visibility tool from this step.

The client's domain is the value of the `Website` row in `factory/facts.md`. The client's name is the value of the `Public business name` row.

## Steps

2b.1 Robots, once per site. Fetch `/robots.txt`.
- It does not answer: `aeo-robots:<site> UNVERIFIED: robots.txt not fetched`.
- Any of OAI-SearchBot, ChatGPT-User, PerplexityBot, Claude-SearchBot, Bingbot or Googlebot is disallowed from the path of any owner page: a finding with fix type `allow-answer-bots` and dedupe key `aeo-robots:<site>`, naming each blocked bot and path. The fix edits `/robots.txt` only and removes only those disallow lines.
- Otherwise: `aeo-robots:<site> none`.
- In every case, copy the lines for GPTBot, ClaudeBot, Google-Extended and Applebot-Extended into the evidence unchanged. Blocking training bots is the owner's business decision; this step never proposes a change to them.

2b.2 Raw HTML, for each money term's owner page. Fetch the owner page without running JavaScript.
- The term has no owner in `keywords.md`: `aeo-html:<term> not-applicable: no owner in keywords.md`.
- The page does not answer with status 200: `aeo-html:<term> UNVERIFIED: owner page returned <status>`.
- The first sentence of the page's first paragraph below the H1, as read from the rendered page, is in the raw HTML: `aeo-html:<term> none`. With no JavaScript render on hand, read the first sentence from the raw HTML and record `render: raw-only`.
- It is not: a finding with fix type `server-render-owner-copy` and dedupe key `aeo-html:<term>`.

2b.3 Brand facts, once per site. Check only these pages: the page in a `Facts page` row of `factory/facts.md`; if there is no such row, the site's `/about/` and `/contact/`. Check five fields, each against one exact row of `factory/facts.md`: business name (`Public business name`), phone (`Business phone`), address (`Business address`), services (`Services`), how to book (`How to book`). Never map a field onto any other row. Check Organization or LocalBusiness schema in the rendered page; schema found in the raw HTML also counts as present, and only a render can show schema is absent. Write nothing that is not in `factory/facts.md`. A field appears when it is in the visible text, not only in JSON-LD. Phone matches on digits only. Address is read with the `references/directory-gap.md` 2d.1 address rule: city in the visible text, state as its abbreviation or its full US state name; this step never proposes adding the street.
- None of the checked pages exists: `aeo-facts:<site> no-facts-page`. A recorded result, not a finding; this step never proposes a new page.
- A field whose row exists is missing from the checked pages or differs from its row, or the schema is absent: a finding with fix type `brand-facts` and dedupe key `aeo-facts:<site>`, naming each such field and the schema if absent. The fix edits the existing page that was checked first in the order above. The finding also lists each missing row from the next rule.
- Otherwise, a row is missing from `factory/facts.md`: `aeo-facts:<site> UNVERIFIED: facts.md lacks <field>`, one `<field>` per missing row (for example `UNVERIFIED: facts.md lacks services` and `UNVERIFIED: facts.md lacks how to book`).
- Otherwise: `aeo-facts:<site> none`.
- A missing row makes the run report "degraded" even when this step also wrote a finding.

2b.4 llms.txt, once per site. Fetch `/llms.txt`. Record `llmstxt:<site> ok` (an H1, then only an optional blockquote summary and optional H2 link lists), `llmstxt:<site> invalid` or `llmstxt:<site> missing`. A hygiene note, never a finding and never a ranking or citation fix; Google ignores it.

2b.5 Samples, per money term. Questions: for each money term T, exactly as written in `work/seo/keywords.md`, the three questions are exactly (1) T, (2) best T, (3) who is the best T. Nothing else. Never write, add or rewrite questions.
- The term has no owner in `keywords.md`: `aeo:<term> not-applicable: no owner in keywords.md`. Stop step 2b for this term.
- A term is named only when the brief says to check that term; the daily keyword list does not name a term. (superseded by R18 once approved)
- Step 2a recorded `strike:<term> none` (position 1 to 3) and the brief does not name the term: `aeo:<term> not-applicable: position 1 to 3`. Do not sample. Stop step 2b for this term.
- When the brief names every money term (the daily run under R18, and the full run), the position 1 to 3 exemption is off: every term is sampled and checked, as R18 requires. Prevents: a top-ranked term never checked in AI answers, and an undocumented difference between the full audit and the daily run. **PROPOSED (the owner, 2026-11-30, blind audit gap report)**
- Step 2a recorded "UNVERIFIED: no Search Console" and the brief does not name the term: `aeo:<term> UNVERIFIED: no Search Console`. Do not sample. Stop step 2b for this term.
- A sample for this term is already in the Brain's findings files, with the same three questions, engine `chatgpt-llm-scraper` or the brief's engine, 3 runs per question, dated less than 7 days ago: do not call the API. Use that sample. Continue to 2b.6. This reuse does not apply to the day-14 keep sample in `AGENTS.md`, which is always a fresh sample.
- Otherwise (step 2a recorded a `strike:<term>` finding or `strike:<term> not-ranking`, or the brief names the term): use the brief's samples, recording the engine the brief names. If the brief supplies none, sample under R5's exception with the ChatGPT LLM Scraper only: `POST https://api.dataforseo.com/v3/ai_optimization/chat_gpt/llm_scraper/live/advanced`, one request per run, `keyword` set to the question, `language_code` `en`, `location_name` `United States`, `web_search` true, 3 runs per question. Record the engine as `chatgpt-llm-scraper`. Do not use Google AI Mode or any other engine.
- The scraper call returns an access, endpoint or engine error after R3's retries, or returns no ChatGPT answer: `aeo:<term> UNVERIFIED: no ChatGPT LLM Scraper`. Stop step 2b for this term.
- Drop any engine with fewer than 3 runs for a question. If no engine is left: `aeo:<term> UNVERIFIED: sample under 3 runs`. Stop step 2b for this term.
- For each run record: question, engine, date, whether the client's name appears in the answer, whether a URL on the client's domain is cited, every cited URL, and the call's `cost`. A cited URL is one in the answer's `sources` fields, an item's `sources`, `url` or `urls`, or a non-image link in the answer text; `search_results` are not cited. This record is the before sample for the keep rule in `AGENTS.md`.

2b.6 Score, per money term. A question is lost on an engine when the client's name appears in fewer than half of that engine's runs for it. Record the sample size as questions x runs x engines, with the dates. Record "citable: yes" when the owner page has an answer-first block: a body paragraph below the hero, 40 to 60 words, whose first sentence holds the term exactly as written in `keywords.md`; otherwise "citable: no". Record "cited: yes" when any run cites a URL on the client's domain; otherwise "cited: no".
- No question is lost on any engine: `aeo:<term> none`, with the sample size. Go to the next term.

2b.7 Hold, per money term with a lost question. If a change for this term went live less than 14 days ago (the brief or the findings file shows it; went live means a merged PR on the site repo changed the source file of this term's owner page, and the merge date is the live date): `aeo:<term> held: live <date>`. Propose nothing for this term. Go to the next term. (superseded by the PROPOSED line below once approved)
- A held term still sorts the cited URLs of its lost runs into the 2b.8 classes and passes every listing page to step 2d as a candidate, as 2b.8 does; only the site action is held. Prevents: listing candidates lost for 14 days, though they do not depend on the site change. **PROPOSED (the owner, 2026-11-30, blind audit gap report)**

2b.8 Action, per money term with a lost question. Sort every URL cited in a lost run into one class. Own page: the site of one business that sells what the client sells. Listing page: a page that lists 3 or more businesses, or a business profile page on a site that hosts profiles for many businesses. Other: everything else, and any URL whose class is unclear. Then take the first rule that matches:
- Any lost run cites an own page, and step 2a wrote `strike:<term>` with an answer-first block in its fix: add the lost questions to that finding. Record `aeo:<term> merged-into strike:<term>`. No second edit.
- Any lost run cites an own page, and the owner page is "citable: no": a finding with fix type `aeo-answer-block` and dedupe key `aeo:<term>`. The fix is one answer-first block in the body below the hero: 40 to 60 words, its first sentence holds the term exactly as written in `keywords.md`, and it answers the lost questions. Nothing else on the page changes.
- Any lost run cites an own page, and the owner page is "citable: yes": `aeo:<term> lost-citable`, listing the lost questions and the cited URLs. No site change.
- No own page is cited: `aeo:<term> lost-offsite`. No site change.
- In every case, pass each listing page to step 2d as a candidate with "source: AI answer <engine> <date>", and put each Other URL in the opportunity report. Mark an Other URL "unlinked mention" when its answer names the client and cites no URL on the client's domain. No outreach (R4).

A step that records an UNVERIFIED code makes the run report say "degraded" with the missing input (R2), never "ok". One fix per term. Method adapted from elmohq/elmo (MIT), AgriciDaniel/claude-seo and onvoyage-ai/gtm-engineer-skills (MIT), mykpono/ultimate-seo-geo (MIT), aaron-he-zhu/aaron-marketing-skills (Apache-2.0) and AnswerDotAI/llms-txt (Apache-2.0).

## Audit

The stage 01 `AEO check` row passes only when all of these hold:
- Step 2b ran every numbered step and recorded one code per step.
- Per site: `aeo-robots:<site>` is a finding, `none` or `UNVERIFIED`; `aeo-facts:<site>` is a finding, `none`, `no-facts-page` or `UNVERIFIED`; `llmstxt:<site>` is `ok`, `invalid` or `missing`.
- Per money term in `work/seo/keywords.md`: `aeo-html:<term>` is a finding, `none`, `not-applicable` or `UNVERIFIED`; and `aeo:<term>` is exactly one of: a finding, `merged-into strike:<term>`, `lost-citable`, `lost-offsite`, `none`, `held: live <date>`, `not-applicable:` with its reason (no owner in keywords.md, or position 1 to 3), or `UNVERIFIED:` with its reason (no Search Console, no ChatGPT LLM Scraper, sample under 3 runs).
- `none` is healthy and is not a miss, but a `none` without its sample size (questions x runs x engines, and dates) fails.
- `held`, `lost-citable`, `lost-offsite`, `no-facts-page`, `not-applicable` and `UNVERIFIED` are recorded results, not healthy, and are never written as `none`.
- Any `UNVERIFIED` code, or a missing `factory/facts.md` row, with a run report that says "ok" instead of "degraded" fails.
- Any question other than the three from the 2b.5 formula, any engine other than the brief's or `chatgpt-llm-scraper`, any sample taken for a term 2b.5 makes `not-applicable`, or a paid scraper call when a qualifying sample dated less than 7 days ago was already in the findings files, fails.
- A finding that proposes anything step 2b forbids (a new or separate page, a title, H1, first-sentence, hero, nav, header, footer or layout change, a second answer-first block for a term step 2a covers, a training-bot change, a paid AI-visibility tool, or llms.txt as a ranking fix) fails.
- A missing code fails.
