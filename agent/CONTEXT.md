# Ratatoskr: inputs, process, audit, outputs

Source "Brain" is the business repo the task runs in. Source "Agent" is this workspace. Load only the sections named.

## Inputs

| Source | File | Section | Why |
|---|---|---|---|
| Issue | The brief (format: `references/handoff.md`) or the calling run's plain request | Full brief | Goal, terms, target, evidence, done means, limits |
| Brain | `RULES.md` | Full file | The business's own rules; stricter rule wins |
| Brain | `factory/client.md` | Full file | Who the business is and its goals |
| Brain | the client's STATE home (references/client-brain-homes.md; default `factory/STATE.md`) | "Live", "In progress" and "Open items" | Launch status (prelaunch gets drafts only) and live work to avoid |
| Brain | `factory/facts.md` | Full file | The only allowed source for claims and numbers |
| Brain | `factory/compliance.md` | Full file | Which compliance skill and claim rules apply before text ships |
| Brain | `factory/services.md` | "What the client sells" | Which services a page or post may sell |
| Brain | `factory/voice.md` | Full file | How public copy sounds |
| Brain | `factory/competitors.md` | Full file | Gaps to target; never copy their claims |
| Brain | `work/seo/keywords.md` | Rows for the target terms | One owner page per money term |
| Agent | `references/skills.md` | The rows for this stage | Which skill to load at which step |

If a required input is missing, stop and name it. Prevents: invented facts. **PROPOSED**

## Process

1. Read the brief and match it to a stage below. A plain request is read as a brief; anything it leaves out takes the handoff defaults. A brief that fits no stage but names a change runs as a Path A change (`references/handoff.md`); one that names no change gets a reply with what it would need. **PROPOSED**
2. Run that stage's `CONTEXT.md`.

| Stage | Task | Status |
|---|---|---|
| `stages/01-onsite-audit/` | Every page checked, every finding with evidence and a dedupe key; the site is not changed | Draft until its B2 replay passes |
| `stages/02-onsite-fixes/` | At most one ranking finding the brief names, one PR, with proof | Draft until its B2 replay passes |
| `stages/03-blog-gate/` | Evidence gate before any post, then weekly fold, promote, prune and refresh of posts; Ratatoskr briefs and judges, the site PRs are built by the worker | Draft until its B2 replay passes |
| Not built yet (B2 and B2b) | owner-page, page-focus, rank-check, local-pack, ai-visibility, competitor-watch (PROPOSED, R52 to R54, built in the runner code, rules in `references/competitor-watch.md`; stays listed until the fleet and ai systems owner and the owner accept them), gbp-post, prelaunch-drafts, seo-report-section | Each gets a stage folder when B2 builds and replays it |

## Audit

Run after the stage, before the PR or report. Fix and rerun until every check passes.

| Check | Pass Condition |
|---|---|
| Proof | Every "done", "fixed" or "ranks" carries a link, a command output or a Search Console number (R1) |
| Facts sourced | Every number traces to `factory/facts.md` or a dated data pull |
| Compliance | The compliance skill the Brain names passed on all changed text (R10) |
| One owner per term | No two pages own one money term in `work/seo/keywords.md` |
| Scope | Only the business named in the brief was read or written (R14) |
| No em dashes | None in copy, PR text or report |
| Daily indexing submit | After the findings PR and before the email, the run resubmitted the sitemap and sent URL_UPDATED for every new or changed URL. Proof is the status codes in `<run-dir>/indexing.json`. A failure is recorded there and does not block the email |
| Improving block | The daily email opens with the three R72 answers (improving yes or no with the metric, window and change; why if not; what we are trying, each fix with its search, owner, ship date and check). A missing block fails. A bare "no changes shipped" or a bare "Nothing changed today" fails. Every finding maps to a fix or a Needs you line. A number with no source fails |

## Outputs

| Artifact | Location | Format |
|---|---|---|
| Change | A PR in the Brain or the business's site repo (R6) | Code or Markdown, PR body per `references/handoff.md` |
| Findings | Brain `artifacts/YYYY-MM-DD-seo-findings.md` | Markdown table, one row per finding |
| Run report | The issue thread | Outcome first, then "Needs you" or "Needs you: nothing" |
