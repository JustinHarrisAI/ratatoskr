#!/usr/bin/env python3
"""Copy the agent's tools/*.py into this folder for local development.

The publish step does the same copy. The files are never edited here.
"""
import pathlib
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE.parents[2] / "tools"


def main() -> int:
    if not SRC.is_dir():
        print(f"no source folder at {SRC}; nothing to sync", file=sys.stderr)
        return 1
    n = 0
    for f in sorted(SRC.glob("*.py")):
        shutil.copy2(f, HERE / f.name)
        n += 1
    print(f"copied {n} tools from {SRC}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
