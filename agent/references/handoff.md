# Ratatoskr handoff formats


The whole format below is **DEFAULT (approved 2026-11-19, the owner can override)**. The parts that carry a citation come from existing rules.

## In: the brief

The orchestrator briefs Claude Code CLI on its own computer in the fleet-wide brief format. That format is the only handoff path; there is no `@claude` issue path for orchestrator work.

The runtime adapter for this format is named in the JHAI layer of `AGENTS.md`.

## Out: what Ratatoskr returns

A pull request (R6) whose body has:

```
Ratatoskr: <goal, one line>
Brief: <date and goal>

What changed: <files and pages, one line each>
Terms: <term -> owner page>
Proof: <command and output, gate result, preview URL> [R1]
Not done: <anything degraded or skipped, and why> [R2]
YOU: <one action, only for R8 items> (or "Needs you: nothing")
Ledger: <slug> | <category> | <line>
```

The `Ledger:` line is required in the PR body: slug is the target Brain's `LEDGER_SLUG` (JHAI's own work is `justinharris-ai`, never `jhai`), category is one of the list in that Brain's `RULES.md` rule 9, line is 8 to 200 characters. CI fails a PR without a valid line.

If no change is right (the data says leave it, or a rule blocks it), Ratatoskr reports back to the orchestrator instead with the same Proof, Not done and YOU lines, and opens no PR.
