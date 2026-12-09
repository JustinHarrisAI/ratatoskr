# Stage 02: onsite fixes

Draft; becomes final when its B2 replay passes. Reads the findings file stage 01 wrote.

## Inputs

| Source | File | Section | Why |
|---|---|---|---|
| Brain | `artifacts/YYYY-MM-DD-seo-findings.md` (the brief names the file) | The row for the finding id the brief names | What to fix |
| Issue | The brief | One ranking finding id, at most | The brief names it, with only the action the stage 01 rule produced; never fix a finding the brief does not name |
| Brain | `work/seo/keywords.md` | Rows for the affected terms | Keep one owner per term |
| Brain | `factory/compliance.md` | Full file | The compliance skill to run on changed copy |
| Brain | `RULES.md` | Protected paths | Paths this stage never touches |
| Agent | `references/brain-insights.md` | Full file | First-hand detail for any page drafted or updated, when the Brain keeps an insight store |

## Process

1. Re-check the named finding on the live site. If it is no longer true, mark it resolved and change nothing.
2. Make the smallest change in the site code that fixes it. Skill: `jhai-seo`.
3. Run the Brain's compliance skill on any changed copy, and the writing gate on any changed page (`references/skills.md`; while the gate is not in the library, say so in the run report).
4. Open one PR for the finding, linked to its issue, with before and after proof, and at most one open ranking PR per site at a time. Merge it yourself once CI is green (R6a). If the Brain's `RULES.md` or the brief holds ranking changes for this business, open no ranking PR: Prevents: overriding a Brain hold (a real business decision). the action stays on the run record.
5. Update the finding's status in the findings file.
6. Once the change is live, queue its URLs and request indexing per R25 (`references/indexing.md`).

Stop if the change touches a protected path, the compliance check fails (report it, do not retry). Prevents: broken builds and invented facts (claims the compliance check rejects).

## Audit

| Check | Pass Condition |
|---|---|
| Scope | Only the one ranking finding the brief named was changed, with only the action the stage 01 rule produced, and no other ranking PR was open for the site |
| Proof | Each PR body shows before and after for its finding |
| Gates | Compliance skill and writing gate passed on every changed page |
| CI | CI green on each PR before merge |

## Outputs

| Artifact | Location | Format |
|---|---|---|
| One PR per finding | The business's site repo | Code, PR body per `references/handoff.md` |
| Finding status | The same findings file | Status column: fixed, resolved or blocked |
| Run report | The issue thread | One line per finding with its PR link |
