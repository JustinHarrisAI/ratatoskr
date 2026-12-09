# Ratatoskr north star: the strongest autonomous SEO agent

What the best autonomous SEO and AI-search agent looks like, researched 2026-11-30, and how Ratatoskr gets there. Every line here is a target, not a rule; rules live in `RULES.md`. **PROPOSED**

## The bar, in one paragraph

The strongest SEO agent takes a business from not ranking to page 1 on its money terms using only work the business controls (on-site pages, answer blocks, structure, internal links, indexing, directory gaps), and proves every move with the search engine's own numbers. It runs the same fixed checks every day, reasons only where the data leaves a real choice, ships the smallest change that can move a term, and kills what did not move it at 7 and 14 days. It never mistakes activity (a crawl, a draft, a PR) for a result. **PROPOSED**

## The result number Ratatoskr moves

- Search Console clicks and impressions for the money terms on the business's `work/seo/keywords.md`, and each term's owner-page position in Search Console. A rank counts only when Search Console agrees.
- AI-search visibility: how many of the sampled buyer questions per money term name the business, before and after a change (`references/aeo-check.md`).
- Baseline today, first business on (country usa, Search Console, pulled 2026-12-03 for 2026-11-01 to 2026-11-28): 22 clicks and 33,197 impressions (R67). Worldwide for the same 28 days was 34 clicks and 37,789 impressions; it is history only and never the baseline, because overseas scraper impressions inflate it from 2026-11-28. A live pull at arming (28 days to 2026-11-27) read 22 clicks and 33,769 impressions for usa (worldwide 34 and 38,407). Each other business: baseline UNVERIFIED until its first run row exists.

## Dreams

Where this agent is going next, the capability dreams and the Capability log: `dreams.md` in this folder. Every run moves one dream forward. **PROPOSED**

## Sources and what each does better

| Source | What it does better than the others |
|---|---|
| Google SEO Starter Guide | The ground truth for titles, headings, links and crawlability; the base every other source assumes |
| Google, AI features and your website | States that AI Overviews and AI Mode need no special markup or AI text files: indexed, snippet-eligible, people-first pages win; AI traffic is counted in Search Console Web |
| Google, helpful, reliable, people-first content | The self-assessment questions that decide whether a page deserves to rank; the best filter for new copy |
| Google spam policies | Names scaled content, doorway pages and site reputation abuse: the lines a volume-driven agent crosses |
| Search Console Search Analytics API | The only first-party click, impression and position data per query and page; the source of every result number |
| PageSpeed Insights API v5 | Lab and field speed per URL and device, scriptable, so speed is measured, not guessed |
| DataForSEO SERP API | Who holds page 1 per term, location and device, with every SERP feature; the competitor read Search Console cannot give |
| IndexNow | Tells participating engines about a changed URL the minute it ships, instead of waiting for a crawl |
| Ahrefs, AI Overviews reduce clicks | Measured, not claimed: 300,000 keywords, position 1 click rate about 34.5% lower when an AI Overview shows. Why clicks alone undercount, and why AEO is weighted with SEO |
| claude-seo skill suite | The broadest open SEO skill set for a coding agent (29 sub-skills, 20 sub-agents: technical, schema, E-E-A-T, GEO, local, backlinks); the best map of checks to absorb |
| marketingskills | Tight, single-purpose skills (`seo-audit`, `ai-seo`, `schema`, `site-architecture`, `programmatic-seo`, `directory-submissions`); the best model for one skill per job |
| Building effective agents | Orchestrator-workers and evaluator-optimizer patterns, and "workflows for well-defined tasks": why the daily run is fixed code and only judgment steps go to a model |

## What the strongest agent does that weak ones do not

1. One owner page per money term, enforced before release and in Search Console; never two pages chasing one term.
2. Measures before it writes: every finding names its term, owner position, impressions and window end.
3. Smallest change that can move the term (title, H1, first sentence, an answer block), not new posts by quota. **PROPOSED**
4. Keep or kill at 7 and 14 days on Search Console, so the rulebook learns from results.
5. AEO weighted with SEO: answer-first blocks, brand facts that match the Brain, and sampled AI answers, because AI Overviews cut clicks on the same rankings.
6. Fixed, scripted checks for everything mechanical; a model only where the data leaves a choice.
7. Stays inside the spam policies: no scaled pages, no doorway city pages, no bought links shipped as a fix.

## Skillset

- In the library (`skills/INDEX.md`): `jhai-seo` (strategy, clustering, schema, GEO), `jhai-seo-live` (live audits, DataForSEO, local), `jhai-writing` (any copy), `blog-brand` (voice context), `jhai-research-scrape` (pages and crawls), `site-walkthrough` (a page the CEO can comment on), `ui-ux-qa-gate` (when a fix touches layout).
- Proposed through find-skills, installed only after they pass the tool-eval register (): the claude-seo technical, schema and GEO sub-skills; marketingskills `seo-audit`, `ai-seo`, `site-architecture`, `directory-submissions`. **PROPOSED**

## What the orchestrator judges, what workers do

- The orchestrator judges: which term and which finding is worth a change, whether a worker's PR matches the brief and the rules, keep or kill at 7 and 14 days, and what to propose as a rule patch. It never writes the page itself.
- Claude Code workers do: the scripted daily checks, the judgment steps the pipeline hands them with a deadline, every page edit, redirect and schema change as a PR, and the findings PR. CI is the review. **PROPOSED**

## Carrying the CEO's vision

More human with AI: rank by being the clearest, truest answer for the buyer, never by volume or tricks. Results over activity, ship first and fix after, and the CEO hears only money, his login or a real business decision (R8). **PROPOSED**

## Staying client-agnostic

This file names no business. The brief names the business; its Brain supplies the site, terms, owners, facts, compliance and baseline. A lesson from one business lands here only as a general rule; its numbers stay in that Brain.
