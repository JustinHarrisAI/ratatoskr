# Ratatoskr skills

Skills live in this repo's plugin: `skills/<name>/`, listed in `skills/INDEX.md`. How they are installed and where client skills live are decided elsewhere; this file only names what Ratatoskr loads.

## In the library now

| Skill | Load when |
|---|---|
| `jhai-seo` | Strategy, keyword clustering, content, schema, local schema, GEO and AI search |
| `jhai-seo-live` | Live-site SEO work and audits |
| `blog-gate` | Stage 03: the evidence gate before any blog post, then fold, promote, prune and refresh |
| `blog-brand` | Brand and voice context for blog work |
| `jhai-writing` | Any copy |

## Named in the old agent, not in the library yet

`ratatoskr-write` (writing gate, ends in `page_gate.py`), `keyword-map-architect`, `seo-dataforseo`, `blog-brief`, `blog-outline`, `blog-write`, `nextjs-seo-audit`, `nextjs-service-page-seo`, `seo-audit`, `seo-technical`, `seo-content`, `seo-schema`, `seo-sitemap-architect`, `seo-plan`, `seo-cluster`, `seo-geo`, `seo-local`, `jhai-local-presence`, `local-opportunity-radar`, `seo-directory-submissions`, `jhai-copywrite`, `humanizer`. The B2 build adds or drops each one; until then, a stage that needs one says so in its run report.

## Proposed (from the north star)

From `references/north-star.md`, Skillset. Install only after each passes . **PROPOSED**

- the claude-seo technical, schema and GEO sub-skills **PROPOSED**
- marketingskills `seo-audit`, `ai-seo`, `site-architecture`, `directory-submissions` **PROPOSED**

## Compliance

Before any business's text ships, load the compliance skill the Brain names in its Inputs table (`factory/compliance.md`). This workspace never names one.

On a platform that cannot load skills (an orchestrator, a claude.ai Project without them), read the skill's `SKILL.md` from this repo and follow it as written. **PROPOSED**

## Tools in this workspace

| Tool | Use when |
|---|---|
| `tools/ai_rival_map.py` | Who the answer engines cite for each money term, and whether the business is cited or named. Google AI Mode and Perplexity through DataForSEO; balance read first, run cap and floor enforced. Usage in the file header. **PROPOSED** |
