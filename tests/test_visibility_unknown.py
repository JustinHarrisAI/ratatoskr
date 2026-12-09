"""Crawler access is never reported as allowed when robots.txt was not reached."""
import unittest

from ratatoskr_seo.visibility import free_sections
from tests.helpers import page_html, profile, site_from

P = profile()


def crawler_section(site):
    secs, _ = free_sections(P, site)
    return next(s for s in secs if s["title"] == "AI crawler access")


class VisibilityUnknown(unittest.TestCase):
    def test_unreachable_robots_is_unknown(self):
        s = site_from(P, {"/drain-cleaning/": page_html()})
        for status in (0, 429, 503):
            s.robots_text, s.robots_status = (None if status == 0 else "<html>Too many requests</html>"), status
            sec = crawler_section(s)
            self.assertEqual(sec["status"], "unknown", status)
            self.assertFalse(any(line.endswith(": allowed") for line in sec["lines"]))

    def test_missing_robots_404_means_allowed(self):
        sec = crawler_section(site_from(P, {"/drain-cleaning/": page_html()}))  # 404 robots.txt: everything allowed
        self.assertEqual(sec["status"], "ok")


if __name__ == "__main__":
    unittest.main()
