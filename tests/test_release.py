"""Version, changelog and release notes stay in step, so every tagged release has notes and a sane date."""
import datetime as dt
import re
import subprocess
import sys
import unittest
from pathlib import Path

import ratatoskr_seo

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "release_notes.py"


class ReleaseTests(unittest.TestCase):
    def run_script(self, flag):
        return subprocess.run([sys.executable, str(SCRIPT), flag], capture_output=True, text=True, check=True).stdout

    def test_version_matches_package(self):
        self.assertEqual(self.run_script("--version").strip(), ratatoskr_seo.__version__)

    def test_current_version_has_notes(self):
        self.assertGreater(len(self.run_script("--notes").strip()), 20)

    def test_changelog_dates_not_in_future(self):
        today = dt.date.today() + dt.timedelta(days=1)  # one day of slack for time zones
        for d in re.findall(r"^## \[[^\]]+\] - (\d{4}-\d{2}-\d{2})", (ROOT / "CHANGELOG.md").read_text(), re.M):
            self.assertLessEqual(dt.date.fromisoformat(d), today, d)

    def test_citation_file(self):
        cff = (ROOT / "CITATION.cff").read_text()
        self.assertIn("cff-version: 1.2.0", cff)
        self.assertIn("license: MIT", cff)


if __name__ == "__main__":
    unittest.main()
