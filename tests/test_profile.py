import json
import tempfile
import unittest
from pathlib import Path

from ratatoskr_seo.profile import ProfileError, load_profile, validate
from tests.helpers import DATA, ROOT


class ProfileTests(unittest.TestCase):
    def test_examples_are_valid(self):
        for f in sorted((ROOT / "examples" / "profiles").glob("*.yaml")):
            p = load_profile(f)
            self.assertTrue(p.domain.endswith(".example"), f.name)

    def test_valid_data_has_no_errors(self):
        self.assertEqual(validate(DATA), [])

    def test_required_fields(self):
        d = {k: v for k, v in DATA.items() if k not in ("domain", "money_terms")}
        errs = validate(d)
        self.assertIn("domain: required", errs)
        self.assertIn("money_terms: required", errs)

    def test_unknown_field_and_bad_types(self):
        errs = validate({**DATA, "colour": "red", "services": "drains"})
        self.assertTrue(any("colour: unknown field" in e for e in errs))
        self.assertTrue(any(e.startswith("services: expected array") for e in errs))

    def test_domain_and_owner_page_formats(self):
        errs = validate({**DATA, "domain": "https://x.example/", "money_terms": [{"term": "x y", "owner_page": "no-slash"}]})
        self.assertTrue(any(e.startswith("domain:") for e in errs))
        self.assertTrue(any("money_terms[0].owner_page" in e for e in errs))

    def test_competitor_shapes(self):
        self.assertEqual(validate({**DATA, "competitors": ["a.example", {"name": "A", "host": "b.example"}]}), [])
        self.assertTrue(validate({**DATA, "competitors": [{"name": "A"}]}))

    def test_bad_yaml_and_missing_file(self):
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "p.yaml"
            bad.write_text("domain: [unclosed")
            with self.assertRaises(ProfileError):
                load_profile(bad)
            with self.assertRaises(ProfileError):
                load_profile(Path(td) / "missing.yaml")

    def test_base_url_override(self):
        p = load_profile(ROOT / "examples" / "profiles" / "plumbing-company.yaml", base_url="http://127.0.0.1:9")
        self.assertEqual(p.base_url, "http://127.0.0.1:9")
        self.assertIn("127.0.0.1:9", p.internal_hosts())

    def test_schema_copy_matches_package_schema(self):
        a = json.loads((ROOT / "site-profile.schema.json").read_text())
        b = json.loads((ROOT / "ratatoskr_seo" / "data" / "site-profile.schema.json").read_text())
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
