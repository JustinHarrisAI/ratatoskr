---
description: Run a Ratatoskr SEO audit and walk through the findings
argument-hint: "[path to site-profile.yaml]"
---

Run `ratatoskr audit --profile ${ARGUMENTS:-site-profile.yaml}`. If the profile is missing, run `ratatoskr onboard` first and ask the user the questions it prints.

Then read the newest `ratatoskr-out/*/report.md`. Give the five line summary, then the high severity findings grouped by money term, each with its evidence. Finish by naming the one fix that moves the most: if any finding lists a fix kind, offer `ratatoskr fix --profile <profile> --repo <checkout>` to preview diffs. Do not change any file unless the user says so.
