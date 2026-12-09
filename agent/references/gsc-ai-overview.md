# Search Console Generative AI performance report (Google AI answers)

**PROPOSED (the owner, 2026-12-02: "GSC is now showing ai overview clicks, this should make finding this information much more reliable, please find out about it and put it in our process").** Rules: R57 to R63 in `../RULES.md` (R62: the export leads the client email's Where you stand and a stale export stays on the line and says so; R63: the DataForSEO AI Overview count is Full details only). Built in code: `apps/ratatoskr-runner/ratatoskr/gsc_ai.py` in the Brain's runner repo.

## What it is

- On 2026-12-01 Google added Clicks and average CTR to the Search generative AI performance report (and the Discover version). Before that it showed impressions only: live from 2026-06-03 for a subset of sites, for all properties worldwide from 2026-08-31.
- It is its own report in the Search Console UI (Generative AI performance report), not a Performance report filter and not a searchAppearance value.
- It covers AI Overviews and AI Mode together: one combined number, no split. It leaves out Search Labs experiments, the Gemini app and other non-Search products. It may not appear when a property has too few AI feature impressions or has opted out of Search generative AI features.
- Metrics: clicks, impressions, CTR. Tabs: Pages (the final, canonical URL the AI feature linked), Countries, Devices (desktop, mobile, tablet), Dates (daily, weekly, monthly; Pacific Time). Search type filter: Web text, Web multimodal. The Export button gives the chart and table data.
- Platform properties (YouTube, Instagram, TikTok, X) get the same reports, and property groups (a unified overview, for accounts with 2 or more related verified properties including a platform property) were announced the same day. Neither feeds the daily run.

## Counting rules

- An impression is a link to the site shown in the AI feature. A click on an external link in an AI Overview or AI Mode answer counts.
- The chart is aggregated by property (two links from one site in one AI answer is one impression); the table is by page.
- Limits as in the Performance report: 1,000 rows in the table, the newest data can be preliminary. History window for this report: UNVERIFIED (the normal Performance report keeps 16 months; the help page was not confirmed for this report).
- No individual AI queries (AI queries are too unique, a privacy limit). Instead the "Generative AI features" card in the Search Console Insights report shows query groups (top, trending up, trending down) with impressions and an impression share as a 5-band range (0 to 20% up to 80 to 100%), for groups over 100 impressions. Beta, rolling out gradually to a global subset.
- `~` and `-` in an export count as zero, per Google's note.
- Clicks from AI features were always inside the normal Performance report under Web. The AI report is a subset view, never added to Web.

## How to read AI CTR

Compare it with the site's CTR over the same dates, never with a benchmark. Early industry numbers (Search Engine Roundtable, 2026-12-02) ran from 0.09% to 4.74% across 10 sites, average 0.15%; they say nothing about a client. A low AI CTR with growing impressions means the answers cite the site but few people click through; read it with the Pages tab to see which pages are cited.

## API status (probed 2026-12-02)

NOT exposed. Search Console API discovery doc revision 20261130: `type` = WEB, IMAGE, VIDEO, NEWS, DISCOVER, GOOGLE_NEWS, WEB_MULTIMODAL; `dimensions` = DATE, QUERY, PAGE, COUNTRY, DEVICE, SEARCH_APPEARANCE, HOUR, BRANDED_CLASSIFICATION. Live probe on https://example.com/ (service account, webmasters.readonly, 2026-11-03 to 2026-11-30, final data): type `aiMode` and `generativeAi` returned HTTP 400; searchAppearance filters AI_OVERVIEW, AI_MODE and GENERATIVE_AI returned HTTP 400; the searchAppearance dimension returned only TRANSLATED_RESULT (0 clicks, 72 impressions). The daily run repeats this check every day (R58) and wires the pull the day it flips (R60).

## Our numbers (example.com)

Web, 2026-11-03 to 2026-11-30, Search Console API, final: 29 clicks, 36,015 impressions, CTR 0.08%, average position 20.0. The AI-only clicks number is UNVERIFIED: the report was not opened (no signed-in browser), so nobody has exported it yet.

## In the client email (R62)

The first line of Where you stand is `Google AI answers: <clicks> clicks, <impressions> impressions (<window>, Google Search Console, exported <date>).` from the latest export. An export older than 7 days is not dropped: the line says `exported Nov 20, 12 days old`. With no export: `Google AI answers: not measured, no Search Console export on file.` CTR, share of site clicks, the top pages and the site comparison stay in Full details.

## Export steps

Anyone with a Search Console login on the property: open the property, Performance, Generative AI report, set 28 days, Dates tab then Pages tab, Export as CSV, save as `work/seo/gsc-ai/<YYYY-MM-DD>-dates.csv` and `<YYYY-MM-DD>-pages.csv` in that client's Brain. Weekly, Monday (R60). The Brain folder's README repeats this.

## Sources

- Google Search Central blog, 2026-12-01, "Deeper insights into your Search generative AI and property group performance in Search Console": https://developers.google.com/search/blog/2026/12/search-generative-ai-insights
- Google Search Central blog, 2026-06-03, launch of the generative AI performance reports: https://developers.google.com/search/blog/2026/06/gen-ai-performance-reports
- Search Console Help, Generative AI performance report (Search): https://support.google.com/webmasters/answer/16984139
- Search Analytics API, query method, last updated 2026-11-16: https://developers.google.com/webmaster-tools/v1/searchanalytics/query
- Search Console API discovery doc, revision 20261130: https://searchconsole.googleapis.com/$discovery/rest?version=v1
- Search Engine Journal, 2026-12-01: https://www.searchenginejournal.com/google-search-console-ai-overviews-ai-mode-clicks/599547/
- Search Engine Roundtable, 2026-11-29 and 2026-12-02: https://www.seroundtable.com/google-search-console-to-add-click-data-for-generative-al-features-report-42639.html and https://www.seroundtable.com/google-ai-mode-ai-overview-ctr-42658.html
