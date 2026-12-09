"""The README's quick start, as a stranger runs it: demo, onboard --url, fix preview."""
import contextlib
import io
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import yaml

from ratatoskr_seo import cli
from ratatoskr_seo.devserver import serve_in_thread

ROOT = Path(__file__).resolve().parents[1]


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = cli.main(list(argv))
    return rc, out.getvalue(), err.getvalue()


class QuickStartTest(unittest.TestCase):
    def test_demo_writes_a_report_with_findings(self):
        with tempfile.TemporaryDirectory() as d:
            rc, out, err = run("demo", "--out", d)
            self.assertEqual(rc, 0, err)
            report = Path(d) / "report.md"
            self.assertTrue(report.is_file())
            self.assertGreater(report.read_text().count("\n- ["), 10)
            self.assertIn("findings", out)

    def test_open_pr_without_repo_or_token_changes_nothing(self):
        import os
        import shutil
        with tempfile.TemporaryDirectory() as d:
            rc, _o, err = run("demo", "--out", str(Path(d) / "demo"))
            self.assertEqual(rc, 0, err)
            site = Path(d) / "site"
            shutil.copytree(ROOT / "fixtures" / "sites" / "plumbing-company", site)
            before = {p: p.read_bytes() for p in site.rglob("*") if p.is_file()}
            env_token = os.environ.pop("GITHUB_TOKEN", None)
            try:
                rc, out, err = run("fix", "--profile", str(Path(d) / "demo" / "site-profile.yaml"), "--report",
                                   str(Path(d) / "demo" / "report.json"), "--repo", str(site), "--open-pr")
            finally:
                if env_token is not None:
                    os.environ["GITHUB_TOKEN"] = env_token
            self.assertNotEqual(rc, 0)
            self.assertIn("nothing was changed", out + err)
            self.assertEqual(before, {p: p.read_bytes() for p in site.rglob("*") if p.is_file()})

    def test_demo_default_folder_is_per_site(self):
        import os
        with tempfile.TemporaryDirectory() as d:
            cwd = os.getcwd()
            os.chdir(d)
            try:
                rc, _out, err = run("demo", "--site", "dental-clinic")
            finally:
                os.chdir(cwd)
            self.assertEqual(rc, 0, err)
            self.assertTrue((Path(d) / "ratatoskr-out" / "demo" / "dental-clinic" / "report.json").is_file())
            self.assertFalse((Path(d) / "ratatoskr-out" / "demo" / "report.json").exists())

    def test_onboard_url_drafts_a_valid_profile_from_the_menu(self):
        srv, base = serve_in_thread(ROOT / "fixtures" / "sites" / "plumbing-company")
        try:
            with tempfile.TemporaryDirectory() as d:
                prof = Path(d) / "p.yaml"
                rc, out, err = run("onboard", "--url", base, "--out", str(prof), "--city", "Riverton")
                self.assertEqual(rc, 0, err)
                data = yaml.safe_load(prof.read_text())
                terms = {t["term"] for t in data["money_terms"]}
                self.assertIn("drain cleaning", terms)
                self.assertNotIn("about", terms)
                self.assertEqual(data["locations"][0]["city"], "Riverton")
                rc, out, err = run("audit", "--profile", str(prof), "--out", str(Path(d) / "o"), "--delay", "0")
                self.assertEqual(rc, 0, err)
        finally:
            srv.shutdown()

    def test_packaged_demo_matches_the_fixtures(self):
        import filecmp
        demo = ROOT / "ratatoskr_seo" / "data" / "demo"
        for site in ("plumbing-company", "dental-clinic"):
            src = ROOT / "fixtures" / "sites" / site
            files = [p.relative_to(src) for p in src.rglob("*") if p.is_file() and p.name != "planted.json"]
            _, bad, missing = filecmp.cmpfiles(src, demo / site, [str(f) for f in files], shallow=False)
            self.assertEqual((bad, missing), ([], []), site)
            self.assertTrue(filecmp.cmp(ROOT / "examples" / "profiles" / f"{site}.yaml", demo / f"{site}.yaml", shallow=False))

    def test_live_site_ignores_third_party_menu_links(self):
        from ratatoskr_seo import onboard
        from ratatoskr_seo.htmlparse import parse_html
        html = ('<title>Acme</title><a href="https://social.example/acme">Follow us</a>' * 5 +
                '<a href="/roof-repair/">Roof repair</a><a href="https://acme-roofing.example/gutters/">Gutters</a>')
        with tempfile.TemporaryDirectory() as d, unittest.mock.patch.object(onboard, "_get_follow", lambda u: (
                "https://acme-roofing.example/", type("F", (), {"status": 200, "body": html, "error": None})())):
            data = yaml.safe_load(onboard.from_url("https://acme-roofing.example", Path(d) / "p.yaml").read_text())
        self.assertEqual({t["owner_page"] for t in data["money_terms"]}, {"/roof-repair/", "/gutters/"})

    def test_onboard_without_terminal_names_the_url_path(self):
        rc, out, err = run("onboard", "--out", "/nonexistent/x.yaml")
        self.assertEqual(rc, 2)
        self.assertIn("--url", err)


if __name__ == "__main__":
    unittest.main()
