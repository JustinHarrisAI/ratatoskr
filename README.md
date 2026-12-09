# Ratatoskr

An SEO and AI-search agent you install and run on your own machine. It crawls your site, tells you what is wrong in plain words, proposes safe fixes as pull requests, and checks whether AI answer engines can read and cite you.

Free checks run first. Paid data engines run only when you add keys, and they never spend past a cap you set.

## Five minute start

```
git clone https://github.com/JustinHarrisAI/ratatoskr && cd ratatoskr
python3 -m venv .venv && . .venv/bin/activate && pip install -e .
ratatoskr demo                                          # audits a bundled sample site with planted problems, no keys
```

Needs Python 3.10 or newer. The only required dependency is PyYAML. `ratatoskr demo` prints the top findings and writes `ratatoskr-out/demo/plumbing-company/report.md` (each sample site gets its own folder).

Then run it on your own site:

```
ratatoskr onboard --url https://your-site.example       # drafts site-profile.yaml from your home page and menu
ratatoskr audit --profile site-profile.yaml             # report.md and report.json in ./ratatoskr-out/<date>/
```

Open `site-profile.yaml` after the draft and correct the money terms (the searches that bring paying customers, one page each) and the city. `ratatoskr onboard` with no flags asks the questions in a terminal instead.

The two profiles in `examples/profiles/` describe made-up businesses on `.example` domains. They show what a finished profile looks like; auditing them directly only reports that the made-up domains do not resolve. To see each one audited, run `ratatoskr demo --site plumbing-company` or `ratatoskr demo --site dental-clinic`, which serve the matching sample site locally.

Safe fixes become a pull request, never a push to your live site. `--repo` is your local git checkout of the files that build the site (for a static site, the folder whose pages match your URLs). Try it on the bundled sample first:

```
ratatoskr fix --profile ratatoskr-out/demo/plumbing-company/site-profile.yaml --report ratatoskr-out/demo/plumbing-company/report.json \
  --repo fixtures/sites/plumbing-company --open-pr --dry-run       # after `ratatoskr demo`: the sample's fixes and PR preview
ratatoskr fix --profile site-profile.yaml --repo path/to/site-checkout                       # preview diffs, change nothing
ratatoskr fix --profile site-profile.yaml --repo path/to/site-checkout --open-pr --dry-run   # show the pull request it would open
ratatoskr fix --profile site-profile.yaml --repo path/to/site-checkout --open-pr             # needs GITHUB_TOKEN and site_repo in the profile; without them it changes nothing
```

## Four ways to use it

**1. Command line** (the base form, everything else calls it)

```
pipx install git+https://github.com/JustinHarrisAI/ratatoskr
# or pin a release: pipx install git+https://github.com/JustinHarrisAI/ratatoskr@v0.1.5 (see Releases and CHANGELOG.md)
ratatoskr audit --profile site-profile.yaml
ratatoskr --help
```

**2. Claude Code plugin and skill**

```
/plugin marketplace add JustinHarrisAI/ratatoskr
/plugin install ratatoskr@ratatoskr
/seo-audit site-profile.yaml
```

The plugin adds the `ratatoskr` skill, the `/seo-audit` and `/seo-visibility` commands, and an MCP server entry. It runs the CLI, so install the CLI too.

**3. Single file bundle, `ratatoskr.md`**

```
curl -O https://raw.githubusercontent.com/JustinHarrisAI/ratatoskr/main/ratatoskr.md
mkdir -p .claude/agents && mv ratatoskr.md .claude/agents/
# or paste the file into a Claude Project as its instructions
```

One file with the agent's rules and how to drive the CLI. Use it when you cannot install a plugin.

**4. MCP server**

```
pipx install git+https://github.com/JustinHarrisAI/ratatoskr
claude mcp add ratatoskr -- ratatoskr mcp
# any MCP client: command "ratatoskr", args ["mcp"], transport stdio
```

Tools: `ratatoskr_audit`, `ratatoskr_visibility`, `ratatoskr_gate`, `ratatoskr_fix_preview`, `ratatoskr_xray`.

## What each command does

| Command | What you get |
|---|---|
| `ratatoskr onboard` | Asks about your business and writes `site-profile.yaml`. Non-interactive: `--answers file.yaml` or `--from examples/profiles/x.yaml`. |
| `ratatoskr audit` | Crawls the site (sitemap and internal links, robots.txt respected, 0.2 seconds between requests) and runs the checks below. Writes `report.md` and `report.json`. |
| `ratatoskr fix` | Turns findings into small diffs against a local checkout. Writes one `.diff` per fix and `fixes.json`. `--apply` writes them into the checkout. `--open-pr` opens a pull request. |
| `ratatoskr gate` | Decides whether a candidate blog post should be written, with the reason. Needs `--profile` and `--post` (a markdown file, HTML file or URL), for example `ratatoskr gate --profile site-profile.yaml --post drafts/new-post.md --query "drain cleaning cost" --source suggestion --volume 90`. Without `--source` (where the query came from) and `--volume` (monthly searches) it answers SKIP and says which evidence is missing. |
| `ratatoskr visibility` | Can AI answer engines read you, and how ready is each money term? Run it against your live site (or a running copy): if robots.txt cannot be reached, crawler access shows as unknown. Paid sections add who the engines actually cite. |
| `ratatoskr xray` | Does AI name this business? Paid. Without keys it lists the terms it found and what the run would cost. |
| `ratatoskr mcp` | The MCP server over stdio. |
| `ratatoskr evals` | Runs the evals from a repository clone. |

### What the audit checks

Status codes, redirect chains, canonical missing or wrong, noindex on a money page, titles (missing, duplicate, too long), meta descriptions (missing, duplicate), H1 (missing, multiple), money term in the title, H1 and first sentence of its owner page, two pages competing for one term, broken internal links, orphan pages, sitemap URLs that do not answer 200, image alt text, JSON-LD (invalid, no LocalBusiness or Organization on the home page, or a local business block missing name or address; a validity fix, not a citation lever), name, address and phone matching your profile, robots.txt blocking AI crawlers (GPTBot, OAI-SearchBot, ChatGPT-User, PerplexityBot, ClaudeBot, Claude-SearchBot, Google-Extended, GoogleOther, Google-CloudVertexBot), robots.txt keeping Googlebot or Bingbot off a money page (that also removes it from AI Overviews and AI Mode, which use Googlebot), snippet controls that hide a page's text from AI answers (`nosnippet`, `max-snippet:0`, `data-nosnippet` over most of the main text), owner pages without an answer-first opening paragraph, thin content, mixed content, missing viewport, and your own claim rules (banned claims, required disclaimers).

The report opens with a five line summary, then lists findings grouped by money term. Each finding shows its evidence and its fix kind.

## Free and paid

| | Free | Needs DataForSEO keys |
|---|---|---|
| Audit, all checks | yes | |
| Fix proposals, pull requests | yes | |
| Blog gate | yes | |
| Visibility: AI crawler access, llms.txt, schema coverage, answer-first coverage, entity consistency, answer readiness per term | yes | |
| Visibility: which pages and rivals AI engines cite for your terms | | yes |
| Citation hunt: which cited page to displace first | | yes |
| X-ray: does AI name this business | term discovery only | yes |

Set `DATAFORSEO_LOGIN` and `DATAFORSEO_PASSWORD` (see `.env.example`) to turn the paid sections on. Ratatoskr reads your balance first, which is free, and refuses any call that would pass `RATATOSKR_CAP` (default 2.00 dollars a run) or leave the balance under `RATATOSKR_FLOOR` (default 5.00). No keys means no paid call, and the report says which section needs which key.

## What fixes do

Fixes are small, mechanical and reversible: title, meta description, H1, alt text, canonical link, a JSON-LD block, the viewport tag, and the allow lines for AI crawlers in robots.txt. Anything that needs judgment, like rewriting body copy or moving a page, stays in the report for a person.

- Every proposed fix is re-checked by running the audit check again on the patched file. A fix that does not clear its finding, or that causes a new one, is rejected.
- Your `claim_rules` are enforced on every word Ratatoskr writes.
- `ratatoskr fix --open-pr` makes a new branch and opens a pull request with `gh`. It needs `GITHUB_TOKEN` and `site_repo` in your profile.
- It never pushes to a default branch and never deploys. A person reviews and merges, and your own release process ships it.
- `autofix` in the profile lists the fix kinds you are happy to merge without a close read. The default is none.

## Outputs

Everything lands in `./ratatoskr-out/<date>/` unless you pass `--out`.

| File | What it is |
|---|---|
| `report.md`, `report.json` | The audit. Same input gives the same bytes. |
| `fixes.json`, `fixes/*.diff` | Proposed fixes with their re-check result. |
| `visibility.md`, `visibility.json` | The visibility report. |
| `ai/` | Raw output from the paid tools, when you run them. |

## The site profile

`site-profile.yaml` holds the facts Ratatoskr needs: domain, name, services, locations, money terms with the one owner page for each, competitors, voice, claim rules, and which fixes may merge alone. The schema is `site-profile.schema.json`. Two worked examples are in `examples/profiles/`.

## Evals

```
python evals/run_evals.py
```

No keys, no network beyond localhost. It serves two fixture sites that have planted problems, audits them, scores recall and precision against `planted.json`, proposes and applies fixes and re-audits, runs the blog gate cases, does an MCP handshake, and checks the no-keys paths. It writes `ratatoskr-out/evals/results.json` and exits 1 if any case fails.

## Help and custom work

Built by JHAI, custom work and installs: [justinharris.ai](https://justinharris.ai)
