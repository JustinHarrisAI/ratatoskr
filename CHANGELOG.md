# Changelog

All notable changes to this project are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project follows [Semantic Versioning](https://semver.org/).

## [0.1.5] - 2026-12-08

- Blocking only model-training crawlers (GPTBot, ClaudeBot, Google-Extended, Google-CloudVertexBot) is reported as low severity: it is your choice and does not remove you from AI search answers. Blocking search and answer crawlers stays high.

## [0.1.4] - 2026-12-08

- Every version on main is tagged `vX.Y.Z` and released with its changelog section as the notes, so you can pin one: `pipx install git+https://github.com/JustinHarrisAI/ratatoskr@v0.1.4`.
- `CITATION.cff` for anyone who builds on it.
- A test keeps the package version, the changelog and the release notes in step.
- `ratatoskr demo` writes each sample site to its own folder (`ratatoskr-out/demo/<site>/`), so the README fix walkthrough always reads the matching report.
- `visibility` shows crawler access as unknown when robots.txt cannot be reached, instead of reporting every crawler as allowed.
- `fix --open-pr` checks for `site_repo` and `GITHUB_TOKEN` before it touches the checkout; if either is missing it changes nothing and says so.
- README: the `gate` example carries `--source` and `--volume`, and says what SKIP means.

## [0.1.3] - 2026-12-08

- Audit: robots.txt that keeps Googlebot or Bingbot off a money page (search and AI answers both lose it; Google-Extended alone does not count).
- Audit: snippet controls that hide a page from AI answers: `nosnippet`, `max-snippet:0`, or `data-nosnippet` covering half or more of the main text.
- Audit: a local business JSON-LD block missing name or address (required by Google for LocalBusiness rich results), labelled as a validity fix rather than a citation gain.
- The sample sites plant one more of each, 65 problems in all.

## [0.1.2] - 2026-12-08

- README: the sample profiles are explained (made-up `.example` businesses, see them audited with `ratatoskr demo --site`), what `--repo` points at, a sample fix walkthrough on the bundled site, and `gate`'s required flags.
- `fix --open-pr --dry-run` shows the pull request preview even before `site_repo` is set, and says what to add.
- AI X-ray: every engine call launches at once with per-endpoint cost reserves, a per-call deadline (`--call-timeout`, default 45 s), `--engines`, and an optional answer cache (`--cache-dir`) so a repeat run inside 24 hours costs nothing.

## [0.1.1] - 2026-12-08

- `ratatoskr demo`: one command audits a bundled sample site, no keys and no second terminal.
- `ratatoskr onboard --url`: drafts a profile from a live home page and its menu, no terminal needed.
- `ratatoskr fix --open-pr --dry-run` prints the pull request it would open (title, branch, files, body), with no token.
- Evals write to `ratatoskr-out/evals/results.json` and no longer change tracked files.
- Plain wording in the gate and tool docs.

## [0.1.0] - 2026-12-08

### Added
- `ratatoskr` command with `onboard`, `audit`, `fix`, `gate`, `visibility`, `xray`, `mcp` and `evals`.
- Stdlib crawler that reads robots.txt, the sitemap and internal links, with a polite delay and a per-request timeout.
- Deterministic audit with 29 checks, each with an id, a severity, evidence and a fix kind. Reports in markdown and JSON.
- Safe fix proposals as unified diffs against a local checkout, each re-checked by re-running its audit check, with claim rules enforced. Optional pull request through `gh`. Never pushes to a default branch.
- Blog gate, built on pure, tested decision functions.
- AI-answer visibility report: free checks always, paid sections with DataForSEO keys, cap and floor enforced after a free balance read.
- X-ray wrapper with a free home page term discovery fallback.
- MCP server over stdio with five tools, standard library only.
- Claude Code plugin and marketplace manifest, a skill, two slash commands, and a single file agent bundle.
- Two fictional fixture sites with planted issues, and evals that score recall, precision, fix re-check pass rate, gate accuracy and the MCP handshake.
- GitHub Actions workflow with a stranger-clone job that installs from a fresh clone and audits a sample site.
