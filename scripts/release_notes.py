#!/usr/bin/env python3
"""Print the package version (--version) or that version's CHANGELOG section (--notes). Used by the release workflow;
exits 1 if CHANGELOG.md has no section for the version, so a release never ships without notes."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def version() -> str:
    m = re.search(r'^version\s*=\s*"([^"]+)"', (ROOT / "pyproject.toml").read_text(), re.M)
    if not m:
        sys.exit("no version in pyproject.toml")
    return m.group(1)


def notes(v: str) -> str:
    text = (ROOT / "CHANGELOG.md").read_text()
    m = re.search(rf"^## \[{re.escape(v)}\][^\n]*\n(.*?)(?=^## \[|\Z)", text, re.M | re.S)
    if not m or not m.group(1).strip():
        sys.exit(f"CHANGELOG.md has no section for {v}")
    return m.group(1).strip() + "\n"


if __name__ == "__main__":
    v = version()
    print(v if "--version" in sys.argv else notes(v), end="" if "--notes" in sys.argv else "\n")
