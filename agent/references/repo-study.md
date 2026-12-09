# Repo study: how the best public agent and SEO repos are built

What Ratatoskr's public form copies and avoids, from 22 public repos verified on GitHub on 2026-12-08 (stars, license, last push, latest release and CI workflows read with `gh`), plus a frontier scan of AI search and SEO agent tooling. It feeds `public-agent-plan.md` and every improvement round. the prospecting owner's study (`agents/fenrir/references/repo-study.md`) did not exist on main when this was written; when it lands, overlapping rows are kept once, there.

Measured columns: stars, license, last push, release habit, CI workflow count, top-level layout. Install path and time to first result are measured by a clean clone in the section "Measured install times".

## Open agent repos packaged for others to install

| Repo | Stars | License | Last push | Release habit | CI | What drives adoption |
|---|---|---|---|---|---|---|
| obra/superpowers | 335,100 | MIT | 2026-12-08 | tagged, v7.0.2, RELEASE-NOTES.md | 3 | One source, a manifest per host (`.claude-plugin`, `.codex-plugin`, `gemini-extension.json`); skills that change behaviour, with tests |
| anthropics/skills | 206,002 | none at repo level | 2026-12-04 | none | 2 | The reference shape for skills: `skills/`, `spec/`, `template/`, a plugin manifest |
| modelcontextprotocol/servers | 92,666 | Other | 2026-12-08 | changesets, v2.7.0, RELEASING.md | 21 | Reference servers, a written release process, AGENTS.md for contributors |
| ComposioHQ/awesome-claude-skills | 81,278 | none | 2026-09-18 | none | list | A list; reach without product |
| hesreallyhim/awesome-claude-code | 59,691 | Other | 2026-12-09 | none | 6 | README generated from a CSV by a script with tests |
| wshobson/agents | 43,367 | MIT | 2026-12-08 | none | 12 | `plugins/`, `evals/`, `scorecards/`; CLAUDE.md, AGENTS.md, ARCHITECTURE.md |
| microsoft/playwright-mcp | 40,798 | Apache-2.0 | 2026-12-07 | tagged, v0.0.86 | 12 | `server.json` registry entry, one-line `npx` install per client |
| ChromeDevTools/chrome-devtools-mcp | not captured | Apache-2.0 | 2026-12 | release-please, CHANGELOG.md, v1.15.0 | 11 | Plugin manifests for Claude and other hosts plus `skills/` beside the MCP server |
| Ryze-AI-Adgent/open-seo-mcp-claude-skills | 11,764 | MIT | 2026-12-03 | none | 0 | `install.sh`, read-only public-data skills |
| unifapi-agent/agents | 632 | MIT | 2026-09-05 | none | 1 | One repo installs into Claude and Codex |

## SEO, GEO and AI-visibility repos

| Repo | Stars | License | Last push | Release habit | CI | What drives adoption |
|---|---|---|---|---|---|---|
| GoogleChrome/lighthouse | 31,339 | Apache-2.0 | 2026-12-09 | tagged, v13.7.0 | 11 | The scoring engine everyone wraps |
| harlan-zw/unlighthouse | 4,988 | MIT | 2026-12-07 | tagged, v0.20.0 | 10 | Site-wide Lighthouse from one command; wraps, does not re-score |
| onvoyage-ai/gtm-engineer-skills | 1,393 | MIT | 2026-10-11 | none | 0 | `evals/` and TESTING.md beside an AEO audit skill |
| JustinBeckwith/linkinator | 1,294 | MIT | 2026-12-09 | release-please, CHANGELOG.md | 4 | One job (broken links), done well, CLI and library |
| google/schema-dts | 1,270 | Apache-2.0 | 2026-11-01 | tagged, v2.1.0 | n/a | Typed schema.org |
| seo-skills/seo-audit-skill | 1,228 | MIT | 2026-12-08 | CHANGELOG.md | n/a | A countable rule set (332 rules in 20 categories) |
| AgriciDaniel/jev-seo | 1,116 | MIT | 2026-09-22 | CHANGELOG.md | 1 | `.env.example`, SKILL.md, tests, reports in PDF, XLSX and MD |
| scrapinghub/extruct | 991 | BSD-3 | 2026-10-15 | none | n/a | JSON-LD, microdata and RDFa extraction as a library |
| yaojingang/GEOInflow | 900 | MIT | 2026-12-01 | CHANGELOG.md | 7 | AI crawler and AI referral analytics; `env.example` |
| StJudeWasHere/seonaut | 885 | MIT | 2026-10-08 | n/a | 4 | Self-hosted crawler with a web UI, Docker |
| elmohq/elmo | 828 | MIT | 2026-12-08 | n/a | 13 | Open AI-answer tracker across 7 engines; `evals/`, `e2e/`, `mcp/`, CITATION.cff |
| dataforseo/mcp-server-typescript | 264 | Apache-2.0 | 2026-12-08 | n/a | 3 | Official vendor MCP; OAuth first, login and password as env fallback |

Rejected after checking: StanGirard/seo-audits-toolkit (830 stars, last push 2023-02-06), kwrds-ai-mcp (7 stars), sharozdawa/awesome-seo-mcp-servers (5 stars), amplifying-ai/awesome-generative-engine-optimization (no license).

## Measured install times

Measured 2026-12-08 on the MacBook (Node 24, Python 3.14), each in a fresh directory under `/tmp/repostudy/`, with `git clone --depth 1`, the documented install into `/tmp` only (npx with a fresh npm cache, or a `python3 -m venv`; nothing global), then the smallest first command that returns a result. Seconds run from the start of the clone to the first result. Network was warm and fast, so read these as a floor.

| Repo | Documented install path | Seconds to first result | First result and keys needed | Docs: quickstart on first screen? | Tests or evals | .env.example |
|---|---|---|---|---|---|---|
| obra/superpowers | `/plugin install superpowers@claude-plugins-official` inside a host (interactive; 16 hosts listed) | 1 (not an install) | Read the plugin manifest (name and version 7.0.2) and counted 15 skills; the real install could not run headless. No keys | No: a pitch and a 16-host table of contents come first | `tests/`, 20 entries | none |
| modelcontextprotocol/servers (src/fetch) | `uvx mcp-server-fetch`, or pip into a venv | 25 | Installed with pip into a venv, ran the server, got an MCP `initialize` reply (tools list not read). No keys | Partly: Installation is about line 57, after a tool list | `tests/`, many files | none |
| microsoft/playwright-mcp | `npx @playwright/mcp@latest` | 3 | MCP `initialize` reply over stdio, cold npm cache; no browser launched. No keys | Yes: "Getting started" at line 28 with the npx config | `tests/`, Playwright specs | none |
| JustinBeckwith/linkinator | `npm install linkinator` | 3 | `npx linkinator https://example.com` scanned 2 links, both 200. No keys | Yes: Installation at line 22 | `test/`, vitest | none |
| harlan-zw/unlighthouse | `npx unlighthouse --site <site>` | 88 | I ran `npx unlighthouse-ci --site https://example.com --build-static` (the CI binary, since the interactive one opens a server); it scanned 1 route in 17s and wrote a static report. Needs a local Chrome. No keys | Yes: "Quick Setup" at line 32, one command | `test/` | none |
| AgriciDaniel/jev-seo | `pip install -r requirements.txt` in a venv (WeasyPrint also needs the Pango system library) | 31 | `bin/jevseo doctor` listed dependencies as ok. A real audit needs `TYPESAFE_API_KEY`; I did not run one. | No: images come first, "Try it" is at line 60 | `tests/test_jevseo.py`, offline, no keys | yes, every key optional except one |
| dataforseo/mcp-server-typescript | `npx dataforseo-mcp-server@latest` | 36 | MCP `initialize` reply with dummy credentials; no API call made. A real result needs a paid DataForSEO login or OAuth | Yes: npx command at line 12 | none found | none (`field-config.example.json` only) |
| scrapinghub/extruct | `pip install extruct` | 10 | Pulled JSON-LD out of a one-line HTML sample. No keys | Yes: Installation near line 43 of the README | `tests/` | none |

Not timed: elmohq/elmo clones in 3s, but its quickstart is `npm install -g @elmohq/cli`, then `elmo init` and `elmo compose up -d`. That means a global install, a Docker daemon, and two paid keys (Cloro and OpenRouter), so I skipped it. It has `evals/`, `e2e/` and no `.env.example` within three levels.

Median of the eight timed repos: 17.5 seconds (sorted: 1, 3, 3, 10, 25, 31, 36, 88). Only linkinator, playwright-mcp and extruct get from clone to a real result in 10 seconds or less with no keys and no extra system software, and all three put a one-line install in the first screen. Only one of the eight ships a `.env.example`.

## Copy this

1. One source, one manifest per host: a Claude plugin manifest, an MCP entry and a plain CLI from the same files (superpowers, chrome-devtools-mcp).
2. A written release path: changesets or release-please plus CHANGELOG.md, semver tags (modelcontextprotocol/servers, linkinator, chrome-devtools-mcp).
3. One instruction surface the agent reads: SKILL.md plus AGENTS.md (jev-seo, wshobson/agents).
4. `.env.example` with every key optional and a comment on what it unlocks (jev-seo, GEOInflow).
5. `evals/` as a first-class folder that runs in CI with no keys (wshobson/agents, elmo, gtm-engineer-skills).
6. A countable rule set, each rule with an id, so a reader can see coverage (seo-audit-skill).
7. Wrap the standard engine rather than re-score it (unlighthouse over Lighthouse).
8. Typed or library-backed structured data checks, not regex (schema-dts, extruct).
9. Do one job per command and do it well (linkinator).
10. A one-line install per host at the top of the README (playwright-mcp).
11. Run AI-answer probes several times and report the spread (elmo tracks across engines; arXiv 2603.08924 shows run-to-run citation change).
12. Generated docs from data, tested (awesome-claude-code).
13. CITATION.cff and a clear license so others can build on it (elmo).

## Avoid this

1. No license, or a license only on parts (ComposioHQ/awesome-claude-skills; anthropics/skills at repo level).
2. Stars without maintenance (seo-audits-toolkit, last push 2023).
3. Thin API wrappers with no release and no tests (kwrds-ai-mcp).
4. A list instead of a tool (awesome-seo-mcp-servers).
5. Selling schema as an AI-citation lever: an Ahrefs study of 1,885 pages found no lift ([Search Engine Roundtable](https://www.seroundtable.com/study-schema-citations-study-41311.html)). Ratatoskr labels schema fixes as validity fixes.
6. Judging AI changes by traffic alone: SearchPilot found 10 of 17 AI-impression changes had no organic-traffic effect ([Search Engine Journal](https://searchenginejournal.com/google-ai-impressions-no-clear-traffic-change-searchpilot/599461)).
7. One-run citation measurement ([arXiv 2603.08924](https://arxiv.org/pdf/2603.08924)).
8. Bot filters keyed on the "Googlebot" string: Google documented 12 more agents that lack it ([Search Engine Journal](https://searchenginejournal.com/google-adds-pageburst-11-other-existing-bots-to-its-crawler-docs/599120)).

## Frontier scan (last 60 days)

| Date | Item | What it means for an SEO agent |
|---|---|---|
| 2026-12-04 | [Google drops its AI features help page](https://ppc.land/google-drops-its-18-month-old-ai-search-help-page-as-mostly-outdated/) | Replaced by "Optimizing your website for generative AI features"; older claims gone |
| 2026-12-02 | [Google Search Central updates](https://developers.google.com/search/updates) | AI features docs consolidated; new section on controlling generative AI appearance |
| 2026-12-01 | [Search Console adds AI clicks and CTR](https://seroundtable.com/google-search-console-generative-ai-data-42650.html) | Free first-party AI Overviews and AI Mode clicks, CTR and impression share |
| 2026-12-01 | [Weekly search roundup](https://anicca.co.uk/blog/weekly-update-search-marketing-01-12-2026/) | AIO CTR down 24.4% net in one market; December core update pre-announced |
| 2026-12-02 | [Which AI platforms show sources](https://stacker.com/blog/which-ai-platforms-show-their-sources-what-6-months-of-data-reveals) | Citation rate by engine: Perplexity 99.7%, ChatGPT 98.4%, AIO 96.9%, AI Mode 85.7% (vendor data) |
| 2026-11-30 | [SearchPilot on AI impressions](https://searchenginejournal.com/google-ai-impressions-no-clear-traffic-change-searchpilot/599461) | Keep-or-kill must measure AI and organic separately |
| 2026-11-25 | [Pageburst and 11 more Google agents](https://searchenginejournal.com/google-adds-pageburst-11-other-existing-bots-to-its-crawler-docs/599120) | robots and bot checks must list them by name |
| 2026-11-05 | [AI Mode citation index](https://machinerelations.ai/index/engines/google_ai_mode) | 66.7% of AI Mode runs cite a source; median 3 sources (date unverified) |
| 2026-12-02 | [Lighthouse 13.7.0](https://github.com/GoogleChrome/lighthouse/releases/tag/v13.7.0) | Current engine for any performance check |
| 2026-12-02 | [chrome-devtools-mcp 1.15.0](https://github.com/ChromeDevTools/chrome-devtools-mcp/releases/tag/chrome-devtools-mcp-v1.15.0) | Browser tooling an agent can call for rendered-page checks |
| 2026-12-05 | [MCP servers 2.7.0](https://github.com/modelcontextprotocol/servers/releases/tag/v2.7.0) | Current reference for an MCP server's shape |
| 2026-11-20 | [unlighthouse 0.20.0](https://github.com/harlan-zw/unlighthouse/releases/tag/v0.20.0) | Site-wide Lighthouse crawl |
| 2026-10-16 to 2026-12-07 | [Search Central updates log](https://developers.google.com/search/updates) | Indexing API quota page (10-16); robots meta, data-nosnippet and the generative AI control (10-21); Data Feed validation tool removed (11-18); generative AI controls and source attribution (11-24); 404 and crawl budget (11-27); AI performance report tips (12-01); aggregator units in AI Mode and AIO (12-04); robots-blocked redirects and lastmod (12-07) |
| 2026-12-08 | [Google AI Mode recipe carousels for unbranded queries](https://www.seroundtable.com/google-ai-mode-recipe-carousels-unbranded-queries-42694.html) | AI Mode now shows card carousels for generic recipe searches; track surface changes by vertical |
| 2026-12-08 | [Nano Banana 3 in Search, AI Mode and Lens](https://www.seroundtable.com/nano-banana-3-google-search-42707.html) | Free image creation inside Google Search; image-led queries may shift |
| 2026-12-08 | [December 2026 spam update](https://www.seroundtable.com/google-december-2026-spam-update-42709.html) | Global rollout of a week or two; hold fix-impact readings until it ends |
| 2026-11-24 | [Bing tests standalone "AI Generated answer" cards](https://www.seroundtable.com/bing-ai-generated-answer-42598.html) | A third Bing answer format beside AI Overviews and Copilot Search; probes must record which one showed |
| 2026-11-23 | [Google AI Mode "Dive deeper" links live](https://seroundtable.com/google-ai-mode-dive-deeper-feature-live-42589.html) | Related-article links with thumbnails at the end of some AI Mode answers; a new referral path to publisher pages |
| 2026-11-23 | [Bing tests going back to the "Copilot Search" label](https://www.seroundtable.com/bing-ai-overviews-to-copilot-search-42584.html) | Engine and feature names move; key probes on behaviour, not label |
| 2026-11-23 | [ChatGPT shopping page drops its "independent of partnerships" line](https://www.seroundtable.com/chatgpt-product-results-may-be-influenced-by-openai-partnerships-42588.html) | Product citations in ChatGPT may not be purely organic; label e-commerce probes |
| 2026-11-16 | [Google AI Mode temporary threads](https://seroundtable.com/google-ai-mode-temporary-thread-42539.html) | Searches kept out of history and personalization; fewer personalised variants to worry about |
| 2026-11-16 | [Bing tests a "Web Mode" tab with no AI answers](https://www.seroundtable.com/bing-web-mode-42535.html) | Some users will see classic results only; AI-visibility counts are a share of searches |
| 2026-11-16 | [ChatGPT tests web-only and "See more" result layouts](https://www.seroundtable.com/chatgpt-search-result-tests-42537.html) | Citation display varies by test bucket; sample repeatedly |
| 2026-11-16 | [Seer Interactive on ChatGPT 5.6 site: queries](https://www.seerinteractive.com/news/search-engine-land-chatgpt5.6-seer) | Per the page, the model ran site-specific searches far more often than 5.5; a model swap can move citations overnight |
| 2026-11-10 | [Businesses in ChatGPT Business Hub, with click data](https://www.seroundtable.com/chatgpt-business-hub-42505.html) | First-party mentions and clicks from ChatGPT in beta; claim the listing and watch for data |
| 2026-11-06 | [OpenAI building a Search Console-style tool for businesses](https://www.seroundtable.com/chatgpt-tools-for-business-42476.html) | Reported analytics and citation tracking; a future free signal, not usable yet |
| 2026-11-11 | [Search Engine Roundtable recap: November core update](https://www.seroundtable.com/recap-11-11-2026-42509.html) | Core update about two weeks long; same recap covers Gemini 4 Carbon in AI Mode and the Business Hub |
| 2026-11-04 | [OpenAI says ChatGPT is at 20% of Google search volume](https://www.seroundtable.com/chatgpt-20-percent-google-42451.html) | Company claim, not measured; supports checking ChatGPT, but verify with referral data |
| 2026-10-30 | [Bing separates AI training from AI grounding controls](https://www.seroundtable.com/microsoft-bing-ai-controls-42429.html) | Owners can opt out of training yet stay in answers; the robots and policy check should read these settings |
| 2026-10-22 | [Three studies question AI-visibility spend](https://www.seroundtable.com/ai-search-studies-42359.html) | AI platforms send far less traffic than Google; report AI visibility as a signal, not a revenue claim |
| 2026-10-14 | [GPT-6 rollout briefly stripped UTM tags from ChatGPT links](https://www.seroundtable.com/utm-parameters-missing-chatgpt-42299.html) | ChatGPT visits can look like direct traffic; do not read a referral dip as a ranking loss |
| 2026-10-13 | [Bing Webmaster Tools adds Topics Portfolio to AI Performance](https://www.seroundtable.com/topics-portfolio-bing-webmaster-tools-42288.html) | Cited queries grouped into themes with demand and growth; a free first-party citation signal |

## Implications for Ratatoskr (ranked; the metric each moves)

1. Name every AI and Google crawler in the robots check (audit recall on the seeded site).
2. Sample each AI-answer probe several times and report the spread (answer_sim AUC stability).
3. Label schema fixes as validity, not citation gains (share of safe fixes passing checks).
4. Read the Search Console generative AI report as a free signal (visibility coverage).
5. Wrap Lighthouse as an optional free check (audit recall).
6. Library-backed structured data extraction (audit precision).
7. Per-host manifests and a clean-clone path (clean-clone time to first report).
8. `evals/` in CI (eval pass rate).
9. Cache SERP data per domain for the x-ray (x-ray cost and time).
10. Changelog and tagged releases (eval pass rate across releases).

## Known gaps in this study

Closed in round 2 (2026-12-08):

- Install path and time to first result are now measured by a clean clone for 8 repos (see "Measured install times"); elmo was skipped on purpose. Wider coverage of the other 13 repos is not done.
- The frontier scan now holds well over 20 distinct URLs dated 2026-10-09 or later. I opened each new page and read its date.

Still open:

- Measured times are one run each on a fast connection with a fresh npm cache but a warm pip cache for some packages; no repeats, so no spread. The superpowers number is a manifest read, not an install, because its install is an interactive command inside a host. The fetch, playwright-mcp and dataforseo checks stop at an MCP `initialize` reply, not a real tool call.
- No dated item since 2026-10-09 turned up for IndexNow, schema.org (the latest release I found, 30.1, is dated 2026-09-16, before the window), the Search Console URL Inspection API, or a new SEO-agent tool launch. A search found nothing, and that is not proof nothing happened.
- Search Console's generative AI data was reported (August 2026 checks) as absent from the Search Analytics API and the bulk export; the 2026-12-01 report in the table may have changed that and I did not read the API docs to check.
- llms.txt evidence found is dated before the window (Ahrefs on 97% unread, Common Crawl on 2026-08-31, Mueller in May and June). Nothing newer was verified.
- Perplexity: only undated or weakly sourced citation claims turned up, so none are in the table.
- Several rows are trade-press or vendor reports (SERoundtable, Seer, Stacker); counts and percentages in them are theirs, not mine.
