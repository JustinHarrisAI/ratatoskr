import tempfile
import unittest
from pathlib import Path

from ratatoskr_seo import fix as fx
from ratatoskr_seo import htmledit as he
from ratatoskr_seo.audit import blocked_ai_agents, run_audit
from ratatoskr_seo.report import build_report
from tests.helpers import page_html, profile, site_from

P = profile()
OWN = "/drain-cleaning/"


def report_for(pages, **kw):
    s = site_from(P, pages, **kw)
    return build_report(P, s, run_audit(P, s))


class FixTests(unittest.TestCase):
    def run_fix(self, files: dict, pages=None, **kw):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        repo = Path(td.name) / "repo"
        for rel, text in files.items():
            f = repo / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text)
        rep = report_for(pages or {OWN: files["drain-cleaning/index.html"]}, **kw)
        res = fx.run_fixes(P, rep, repo, Path(td.name) / "out", apply=True)
        return repo, res

    def test_title_fix_passes_recheck_and_writes_diff(self):
        repo, res = self.run_fix({"drain-cleaning/index.html": page_html(title="Plumbing | Acme Test")})
        f = [x for x in res["fixes"] if x["kind"] == "title"][0]
        self.assertEqual(f["status"], "proposed")
        self.assertTrue(f["recheck"]["passed"])
        self.assertIn("<title>Drain Cleaning in Riverton | Acme Test</title>", (repo / "drain-cleaning/index.html").read_text())

    def test_alt_text_and_viewport_and_canonical(self):
        html = page_html(canonical=None, viewport=False, extra='<img src="/img/clean-drain-photo.jpg">')
        repo, res = self.run_fix({"drain-cleaning/index.html": html})
        kinds = {x["kind"]: x["status"] for x in res["fixes"]}
        self.assertEqual(kinds.get("alt-text"), "proposed")
        self.assertEqual(kinds.get("viewport"), "proposed")
        self.assertEqual(kinds.get("canonical"), "proposed")
        out = (repo / "drain-cleaning/index.html").read_text()
        self.assertIn('alt="Clean drain photo"', out)
        self.assertIn('rel="canonical" href="https://acme-test.example/drain-cleaning/"', out)

    def test_banned_claim_blocks_a_fix(self):
        p = profile(claim_rules={"banned_claims": ["drain"]})
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        repo = Path(td.name) / "r"
        (repo / "drain-cleaning").mkdir(parents=True)
        (repo / "drain-cleaning/index.html").write_text(page_html(desc=None))
        s = site_from(p, {OWN: (repo / "drain-cleaning/index.html").read_text()})
        res = fx.run_fixes(p, build_report(p, s, run_audit(p, s)), repo, Path(td.name) / "o")
        meta = [x for x in res["fixes"] if x["kind"] == "meta-description"][0]
        self.assertEqual(meta["status"], "blocked")
        self.assertIn("claim_rules", meta["reason"])

    def test_nothing_is_written_without_apply(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        repo = Path(td.name) / "r"
        (repo / "drain-cleaning").mkdir(parents=True)
        html = page_html(desc=None)
        (repo / "drain-cleaning/index.html").write_text(html)
        res = fx.run_fixes(P, report_for({OWN: html}), repo, Path(td.name) / "o", apply=False)
        self.assertEqual((repo / "drain-cleaning/index.html").read_text(), html)
        self.assertGreaterEqual(res["stats"]["proposed"], 1)

    def test_missing_source_file_is_skipped_not_invented(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        res = fx.run_fixes(P, report_for({OWN: page_html(desc=None)}), Path(td.name), Path(td.name) / "o")
        self.assertTrue(all(x["status"] == "skipped" for x in res["fixes"]))

    def test_recheck_rejects_a_bad_edit(self):
        old = page_html(title=None)
        finding = {"check": "title-missing", "url": OWN, "evidence": []}
        rc = fx.recheck(P, "title", finding, OWN, old, old, False, {}, {})
        self.assertFalse(rc["passed"])

    def test_robots_allow(self):
        text = "User-agent: *\nDisallow: /admin/\n\nUser-agent: GPTBot\nUser-agent: CCBot\nDisallow: /\n\nSitemap: https://acme-test.example/sitemap.xml\n"
        self.assertEqual(blocked_ai_agents(P, text, 200), ["GPTBot"])
        new = fx.robots_allow(P, text, ["GPTBot"])
        self.assertEqual(blocked_ai_agents(P, new, 200), [])
        self.assertIn("User-agent: CCBot", new)  # a crawler the owner did not ask about stays blocked
        self.assertIn("Sitemap:", new)

    def test_markdown_front_matter(self):
        text = "---\ntitle: Old\n---\nBody\n"
        new = fx.md_set(text, "title", "New | Acme")
        self.assertIn('title: "New | Acme"', new)
        self.assertTrue(new.endswith("Body\n"))
        self.assertIn('description: "Hi"', fx.md_set(text, "description", "Hi"))

    def test_locate_file(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            (repo / "public/a").mkdir(parents=True)
            (repo / "public/a/index.html").write_text("x")
            (repo / "b.html").write_text("y")
            self.assertEqual(fx.locate_file(repo, "/a/"), repo / "public/a/index.html")
            self.assertEqual(fx.locate_file(repo, "/b"), repo / "b.html")
            self.assertIsNone(fx.locate_file(repo, "/nope/"))

    def test_open_pr_guards(self):
        res = {"fixes": [], "stats": {"files_changed": ["a.html"]}}
        self.assertIn("site_repo", fx.open_pr(P, Path("."), res, dry_run=False, env={"GITHUB_TOKEN": "t"})["reason"])
        norepo = fx.open_pr(P, Path("."), res, dry_run=True, env={})  # the preview works before site_repo is set
        self.assertTrue(norepo["ok"] and norepo["files"] == ["a.html"] and "site_repo" in norepo["repo"])
        withrepo = profile(site_repo="acme/site")
        self.assertIn("GITHUB_TOKEN", fx.open_pr(withrepo, Path("."), res, dry_run=False, env={})["reason"])
        preview = fx.open_pr(withrepo, Path("."), res, dry_run=True, env={})  # a preview needs no token
        self.assertTrue(preview["ok"] and preview["dry_run"] and preview["files"] == ["a.html"] and preview["title"])
        r = fx.open_pr(withrepo, Path("."), res, dry_run=True, env={"GITHUB_TOKEN": "t"})
        self.assertTrue(r["ok"] and r["dry_run"])
        self.assertTrue(r["branch"].startswith("ratatoskr/"))
        self.assertFalse(any(" main" in c.split("push")[-1] for c in r["commands"] if "push" in c))

    def test_open_pr_failure_restores_checkout(self):
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            g = lambda *a: subprocess.run(["git", "-C", d, *a], capture_output=True, text=True)  # noqa: E731
            g("init", "-q", "-b", "main"); g("config", "user.email", "t@example.test"); g("config", "user.name", "t")
            (Path(d) / "a.html").write_text("old"); g("add", "a.html"); g("commit", "-qm", "init")
            (Path(d) / "a.html").write_text("new")  # the applied fix
            res = {"fixes": [], "stats": {"files_changed": ["a.html"]}}
            r = fx.open_pr(profile(site_repo="acme/site"), Path(d), res, dry_run=False, env={"GITHUB_TOKEN": "t", "PATH": __import__("os").environ["PATH"]})
            self.assertFalse(r["ok"])  # no remote: the push fails
            self.assertIn("kept on local branch", r["reason"])
            self.assertEqual(g("rev-parse", "--abbrev-ref", "HEAD").stdout.strip(), "main")
            self.assertEqual((Path(d) / "a.html").read_text(), "old")
            self.assertEqual(g("show", f"{r['branch']}:a.html").stdout, "new")

    def test_htmledit_basics(self):
        self.assertIn("<title>A &amp; B</title>", he.set_title("<head></head>", "A & B"))
        with self.assertRaises(he.EditError):
            he.demote_extra_h1("<h1>a</h1>")
        self.assertEqual(he.demote_extra_h1("<h1>a</h1><h1>b</h1>"), "<h1>a</h1><h2>b</h2>")


if __name__ == "__main__":
    unittest.main()
