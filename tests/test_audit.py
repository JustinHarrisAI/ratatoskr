import unittest

from tests.helpers import checks, page_html, profile

P = profile()
OWN = "/drain-cleaning/"


def run(html_by_path, **kw):
    return checks(P, html_by_path, **kw)


class AuditChecks(unittest.TestCase):
    def test_clean_owner_page_has_no_findings(self):
        self.assertEqual(run({OWN: page_html()}), set())

    def test_title_missing_long_duplicate(self):
        self.assertIn(("title-missing", OWN), run({OWN: page_html(title=None)}))
        long = "Drain Cleaning in Riverton " + "x" * 50
        self.assertIn(("title-too-long", OWN), run({OWN: page_html(title=long)}))
        got = run({OWN: page_html(), "/a/": page_html(title="Same", h1="A"), "/b/": page_html(title="Same", h1="B")})
        self.assertIn(("title-duplicate", "/a/"), got)
        self.assertIn(("title-duplicate", "/b/"), got)

    def test_meta_description(self):
        self.assertIn(("meta-description-missing", OWN), run({OWN: page_html(desc=None)}))
        got = run({OWN: page_html(), "/a/": page_html(title="A", desc="same", h1="A"), "/b/": page_html(title="B", desc="same", h1="B")})
        self.assertIn(("meta-description-duplicate", "/a/"), got)

    def test_h1(self):
        self.assertIn(("h1-missing", OWN), run({OWN: page_html(h1=None)}))
        self.assertIn(("h1-multiple", OWN), run({OWN: page_html(extra="<h1>Second</h1>")}))

    def test_canonical(self):
        self.assertIn(("canonical-missing", OWN), run({OWN: page_html(canonical=None)}))
        self.assertIn(("canonical-mismatch", OWN), run({OWN: page_html(canonical="https://acme-test.example/other/")}))
        self.assertIn(("canonical-mismatch", OWN), run({OWN: page_html(canonical="https://elsewhere.example/drain-cleaning/")}))

    def test_noindex_on_money_page_only(self):
        noindex = '<meta name="robots" content="noindex,follow">'
        self.assertIn(("noindex-money-page", OWN), run({OWN: page_html(head=noindex)}))
        self.assertNotIn(("noindex-money-page", "/thanks/"), run({OWN: page_html(), "/thanks/": page_html(head=noindex, title="T", h1="T", canonical="https://acme-test.example/thanks/")}))

    def test_money_term_placement(self):
        got = run({OWN: page_html(title="Plumbing | Acme Test", h1="Pipes", lede="We fix things around town for neighbours every single day.")})
        self.assertIn(("money-term-missing", OWN), got)
        finds = [f for f in __import__("ratatoskr_seo.audit", fromlist=["x"]).run_audit(P, __import__("tests.helpers", fromlist=["x"]).site_from(P, {OWN: page_html(title="Plumbing", h1="Pipes", lede="We fix things around town for neighbours every single day.")})) if f.check == "money-term-missing"]
        self.assertEqual(finds[0].data["missing"], ["title", "h1", "first-sentence"])

    def test_answer_first(self):
        self.assertIn(("answer-first-missing", OWN), run({OWN: page_html(lede="Welcome to Acme Test, where drain cleaning in Riverton begins with a call.")}))
        self.assertIn(("answer-first-missing", OWN), run({OWN: page_html(lede="Need drain cleaning in Riverton and wondering where to start?")}))

    def test_cannibalization(self):
        rival = page_html(title="Drain Cleaning Riverton | Acme Test", h1="Drain cleaning in Riverton", canonical="https://acme-test.example/blog/x/")
        self.assertIn(("cannibalization", "/blog/x/"), run({OWN: page_html(), "/blog/x/": rival}))
        longer = page_html(title="How to prevent drain cleaning emergencies | Acme Test", h1="How to prevent drain cleaning emergencies", canonical="https://acme-test.example/blog/y/")
        self.assertNotIn(("cannibalization", "/blog/y/"), run({OWN: page_html(), "/blog/y/": longer}))

    def test_images_alt(self):
        got = run({OWN: page_html(extra='<img src="/a.jpg"><img src="/b.jpg" alt=""><img src="/c.jpg" alt="ok">')})
        self.assertIn(("image-alt-missing", OWN), got)
        self.assertEqual(run({OWN: page_html(extra='<img src="/b.jpg" alt="">')}), set())

    def test_jsonld(self):
        bad = '<script type="application/ld+json">{"a": 1,}</script>'
        self.assertIn(("jsonld-invalid", OWN), run({OWN: page_html(head=bad)}))
        home = page_html(title="Home | Acme Test", h1="Home", canonical="https://acme-test.example/")
        self.assertIn(("jsonld-missing-business", "/"), run({"/": home, OWN: page_html()}))
        ok = '<script type="application/ld+json">{"@context":"https://schema.org","@type":"Plumber","name":"Acme Test"}</script>'
        self.assertNotIn(("jsonld-missing-business", "/"), run({"/": page_html(title="Home | Acme Test", h1="Home", canonical="https://acme-test.example/", head=ok), OWN: page_html()}))

    def test_nap(self):
        self.assertIn(("nap-mismatch", OWN), run({OWN: page_html(extra="<p>Call (555) 010-0199</p>")}))
        self.assertNotIn(("nap-mismatch", OWN), run({OWN: page_html(extra="<p>Call 555.010.0100</p>")}))
        wrong = '<script type="application/ld+json">{"@type":"Plumber","name":"Acme Test","telephone":"555-010-0123"}</script>'
        self.assertIn(("nap-mismatch", OWN), run({OWN: page_html(head=wrong)}))

    def test_mixed_content_and_viewport(self):
        self.assertIn(("mixed-content", OWN), run({OWN: page_html(extra='<img src="http://x.example/a.jpg" alt="a">')}))
        self.assertIn(("viewport-missing", OWN), run({OWN: page_html(viewport=False)}))

    def test_thin_content(self):
        self.assertIn(("thin-content", OWN), run({OWN: page_html(body_words=10)}))
        self.assertIn(("thin-content", "/blog/z/"), run({OWN: page_html(), "/blog/z/": page_html(title="Z", h1="Z", body_words=5, canonical="https://acme-test.example/blog/z/")}))

    def test_claim_rules(self):
        self.assertIn(("claim-banned-phrase", OWN), run({OWN: page_html(extra="<p>Our work is the best around.</p>")}))
        self.assertNotIn(("claim-banned-phrase", OWN), run({OWN: page_html(extra="<p>We bestow patience.</p>")}))
        noclaim = page_html().replace("Written quote first.", "")
        self.assertIn(("disclaimer-missing", OWN), run({OWN: noclaim}))

    def test_site_level(self):
        pages = {OWN: page_html(), "/orphan/": page_html(title="O", h1="O", canonical="https://acme-test.example/orphan/")}
        got = run(pages, sitemap=[OWN, "/orphan/", "/gone/"], edges=[("/", "/drain-cleaning/", "x", True)])
        self.assertIn(("orphan-page", "/orphan/"), got)
        self.assertNotIn(("orphan-page", OWN), got)

    def test_broken_link_and_status(self):
        pages = {OWN: page_html(), "/gone/": "<html></html>"}
        got = run(pages, edges=[(OWN, "/gone/", "old", False)], statuses={"/gone/": 404})
        self.assertIn(("broken-internal-link", OWN), got)
        self.assertIn(("http-status", "/gone/"), got)

    def test_robots_search_crawler_blocked(self):
        got = run({OWN: page_html()}, robots=f"User-agent: Googlebot\nDisallow: {OWN}\n")
        self.assertIn(("robots-search-crawler-blocked", "/robots.txt"), got)
        self.assertNotIn(("robots-ai-crawlers-blocked", "/robots.txt"), got)  # Googlebot is search, not an AI-only crawler
        self.assertNotIn(("robots-search-crawler-blocked", "/robots.txt"), run({OWN: page_html()}, robots="User-agent: Googlebot\nDisallow: /admin/\n"))
        # Google-Extended controls Gemini training only; blocking it must not read as a search block
        self.assertNotIn(("robots-search-crawler-blocked", "/robots.txt"), run({OWN: page_html()}, robots="User-agent: Google-Extended\nDisallow: /\n"))

    def test_snippet_blocked(self):
        for head, extra in (('<meta name="robots" content="max-snippet:0">', ""), ('<meta name="robots" content="nosnippet">', "")):
            self.assertIn(("snippet-blocked", OWN), run({OWN: page_html(head=head)}))
        wrapped = page_html().replace("<main>", "<main data-nosnippet>", 1)
        self.assertIn(("snippet-blocked", OWN), run({OWN: wrapped}))
        div = page_html().replace("<main>", "<main><div data-nosnippet>", 1).replace("</main>", "</div></main>", 1)
        self.assertIn(("snippet-blocked", OWN), run({OWN: div}))  # a wrapper div hides the page just the same
        small = page_html(extra="<p><span data-nosnippet>internal note</span></p>")  # a small span is a normal use
        self.assertNotIn(("snippet-blocked", OWN), run({OWN: small}))
        self.assertNotIn(("snippet-blocked", OWN), run({OWN: page_html(head='<meta name="robots" content="max-snippet:160">')}))

    def test_jsonld_business_incomplete(self):
        part = '<script type="application/ld+json">{"@type":"Plumber","name":"Acme Test"}</script>'
        self.assertIn(("jsonld-business-incomplete", OWN), run({OWN: page_html(head=part)}))
        full = ('<script type="application/ld+json">{"@type":"Plumber","name":"Acme Test","telephone":"555-010-0100",'
                '"address":{"@type":"PostalAddress","streetAddress":"1 Main St"}}</script>')
        self.assertNotIn(("jsonld-business-incomplete", OWN), run({OWN: page_html(head=full)}))
        brand = '<script type="application/ld+json">{"@type":"Organization","name":"Acme Test","logo":"/l.png"}</script>'
        self.assertNotIn(("jsonld-business-incomplete", OWN), run({OWN: page_html(head=brand)}))  # a publisher node is not a listing

    def test_training_crawlers_are_low(self):
        from tests.helpers import site_from
        from ratatoskr_seo.audit import run_audit
        sev = lambda rb: {f.severity for f in run_audit(P, site_from(P, {OWN: page_html()}, robots=rb)) if f.check == "robots-ai-crawlers-blocked"}  # noqa: E731
        self.assertEqual(sev("User-agent: GPTBot\nDisallow: /\n\nUser-agent: ClaudeBot\nDisallow: /\n"), {"low"})
        self.assertEqual(sev("User-agent: OAI-SearchBot\nDisallow: /\n"), {"high"})

    def test_robots_ai_crawlers(self):
        got = run({OWN: page_html()}, robots="User-agent: GPTBot\nDisallow: /\n")
        self.assertIn(("robots-ai-crawlers-blocked", "/robots.txt"), got)
        self.assertNotIn(("robots-ai-crawlers-blocked", "/robots.txt"), run({OWN: page_html()}, robots="User-agent: *\nAllow: /\n"))
        kept = profile(robots={"keep_blocked": ["GPTBot"]})
        self.assertNotIn(("robots-ai-crawlers-blocked", "/robots.txt"), checks(kept, {OWN: page_html()}, robots="User-agent: GPTBot\nDisallow: /\n"))

    def test_output_is_sorted_and_stable(self):
        from ratatoskr_seo.audit import run_audit
        from tests.helpers import site_from
        s = site_from(P, {OWN: page_html(title=None, h1=None, desc=None)})
        a = [f.to_dict() for f in run_audit(P, s)]
        b = [f.to_dict() for f in run_audit(P, s)]
        self.assertEqual(a, b)
        self.assertEqual(a, sorted(a, key=lambda f: ({"high": 0, "medium": 1, "low": 2}[f["severity"]], f["check"], f["url"], f["term"] or "", f["message"], f["evidence"])))


if __name__ == "__main__":
    unittest.main()
