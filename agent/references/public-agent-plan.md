# Public agent plan: Ratatoskr anyone can deploy

How Ratatoskr ships as a public agent at `github.com/JustinHarrisAI/ratatoskr`, built from `repo-study.md`. One source in this repo (`agents/ratatoskr/` plus `agents/ratatoskr/public/`); the public repo is generated from it by `scripts/publish_agent.py` and never edited by hand.

## Who deploys him

1. A business owner with a website and no SEO staff: wants an audit, a short fix list and to know whether AI answers name them.
2. An agency: runs him across client sites, one site profile per client, and hands the reports over.
3. An in-house marketer: wires him into the site repo so safe fixes arrive as pull requests.

All three start the same way: install, answer the onboarding, get a report in minutes with no keys.

## Install paths (one source, four forms)

| Form | Install | First result |
|---|---|---|
| Python CLI | `pipx install git+https://github.com/JustinHarrisAI/ratatoskr` | `ratatoskr onboard`, then `ratatoskr audit` |
| Claude Code plugin and skill | `/plugin marketplace add JustinHarrisAI/ratatoskr`, then `/plugin install ratatoskr@ratatoskr` | `/seo-audit` |
| Single-file bundle | download `ratatoskr.md`, paste into any agent's instructions or a Claude Project | ask for an audit |
| MCP server | `ratatoskr mcp` registered in the client's MCP config (`.mcp.json` example in the repo) | the `ratatoskr_audit` tool |

Repo study items applied: one manifest per host (copy 1), one-line install per host at the top of the README (copy 10), one instruction surface (copy 3).

## The site profile (stands in for a Brain)

`site-profile.yaml`, written by `ratatoskr onboard` (interactive, or `--answers` and `--from` for scripts and CI), validated against `site-profile.schema.json`:

- domain, business name, base URL override (for staging or a local build)
- services and locations
- money terms, each with its one owner page (one owner page per money term, the core rule)
- competitors
- voice and claim rules (banned claims, required disclaimers); every fix that writes text is checked against them
- autofix: which fix kinds may merge without a human (default: none)
- site repo (optional): where fix pull requests go

The JHAI install keeps its Brain adapter: the daily runner reads a business's Brain (`work/seo/keywords.md`, `factory/facts.md`) and never a site profile. A future adapter can write a site profile from a Brain; the public repo never sees a Brain.

## Free first, bring your own keys

Every command runs with no keys: the crawl, every audit check, safe fix proposals, the blog gate and the free half of the visibility report (AI crawler access, structured data, answer-first coverage, entity consistency, answer readiness per money term).

| Key (all optional, `.env.example`) | Unlocks |
|---|---|
| `DATAFORSEO_LOGIN`, `DATAFORSEO_PASSWORD` | AI-answer probes (Google AI Mode, Perplexity, ChatGPT), SERP checks, the prospect x-ray, the rival map and citation hunter |
| `GSC_SERVICE_ACCOUNT_JSON` | Search Console clicks, impressions, URL inspection, the generative AI report |
| `GITHUB_TOKEN` | fix pull requests to the site repo |
| `RATATOSKR_CAP`, `RATATOSKR_FLOOR` | the per-run spend cap (default 2.00) and the balance floor (default 5.00) |

Money rules kept from the core layer: the balance is read before any paid call; a call that would pass the cap or drop the balance under the floor is refused; every paid call's cost is logged in the report.

## Outputs

- `audit`: `report.md` and `report.json`; five-line summary first, then findings grouped by money term with evidence and fix kind. Deterministic: the same site gives the same report.
- `fix`: one diff per safe fix, `fixes.json`, and each fix re-checked against the patched file. With a site repo and a token it opens a branch and a pull request. It never pushes to the default branch and never deploys.
- `gate`: write or skip for a candidate post, with the reason.
- `visibility`: the AI-answer visibility report (free half always; paid half with keys, sampled more than once per term).
- `xray`: one page on whether AI names a business (paid; prints the cost first).

## Quality bar in public

- `evals/` runs in CI with no keys: two seeded fixture sites with planted issues (recall and precision), safe-fix re-check pass rate, gate cases, an MCP handshake.
- A `stranger-clone` CI job clones the repo fresh, onboards both sample profiles and must produce a non-empty audit report for each with no keys.
- Leak guard before every publish (the security owner stage 06 gate, a grep for every business name and domain on the operator list, JHAI-only terms): any finding blocks the sync.

## Versioning and changelog

Semver tags, `CHANGELOG.md` in Keep a Changelog form (repo study copy 2). Each improvement round that merges is a minor version; fixes are patches. The changelog names what changed and the eval numbers before and after.

## How JHAI updates flow out

1. Work lands in `agents/ratatoskr/` or `agents/ratatoskr/public/` by PR in jhai-agents; `scripts/check.py` stays green.
2. On merge to main, the publish workflow runs `scripts/publish_agent.py ratatoskr` with the operator's business list: strip the JHAI layer, map teammates to roles, leak scan, then sync the result to the public repo as one commit naming the source commit.
3. Any leak finding stops the sync and fails the workflow; nothing partial is pushed.

## How an install leads back to JHAI

- The README's last line and the report footer: "Built by JHAI. Custom work and installs: example.com".
- Reports that need paid engines say which key unlocks the section, and that JHAI runs it as a managed install.
- GitHub issues on the public repo are the support channel; a request for custom work is answered with the site link. No tracking, no telemetry.

## License

MIT (ASSUMED in the brief; matches the most-adopted repos in the study).
