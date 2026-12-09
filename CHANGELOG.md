# Changelog

All notable changes to this project are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project follows [Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-12-08

### Added
- `ratatoskr` command with `onboard`, `audit`, `fix`, `gate`, `visibility`, `xray`, `mcp` and `evals`.
- Stdlib crawler that reads robots.txt, the sitemap and internal links, with a polite delay and a per-request timeout.
- Deterministic audit with 29 checks, each with an id, a severity, evidence and a fix kind. Reports in markdown and JSON.
- Safe fix proposals as unified diffs against a local checkout, each re-checked by re-running its audit check, with claim rules enforced. Optional pull request through `gh`. Never pushes to a default branch.
- Blog gate, built on the pure decision functions of the JHAI blog-gate skill.
- AI-answer visibility report: free checks always, paid sections with DataForSEO keys, cap and floor enforced after a free balance read.
- X-ray wrapper with a free home page term discovery fallback.
- MCP server over stdio with five tools, standard library only.
- Claude Code plugin and marketplace manifest, a skill, two slash commands, and a single file agent bundle.
- Two fictional fixture sites with planted issues, and evals that score recall, precision, fix re-check pass rate, gate accuracy and the MCP handshake.
- GitHub Actions workflow with a stranger-clone job that installs from a fresh clone and audits a sample site.
