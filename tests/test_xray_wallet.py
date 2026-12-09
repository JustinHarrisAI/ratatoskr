"""AI X-ray money path without the network: per-endpoint reserves let every call launch together under the cap,
and a cached clean answer is reused at $0 while a failed one is never cached."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ratatoskr_seo" / "tools"))
import ai_rival_map as arm  # noqa: E402

AI = "/v3/serp/google/ai_mode/live/advanced"
PPX = "/v3/ai_optimization/perplexity/llm_responses/live"
ORG = "/v3/serp/google/organic/live/advanced"


class FakeWallet(arm.Wallet):
    def __init__(self, cap, cache_dir=None, status=20000):
        self.sent, self.status = [], status
        self.cap, self.floor, self.total, self.calls, self.blocked = cap, 5.0, 0.0, [], []
        import threading
        self.lock = threading.Lock()
        self.cache_dir, self.cache_ttl, self.timeout, self.start = (Path(cache_dir) if cache_dir else None), 86400, 45, 50.0

    def http(self, method, path, body=None):
        self.sent.append(path)
        return {"status_code": self.status, "cost": {AI: 0.004, PPX: 0.006, ORG: 0.002}[path], "tasks": []}


class XrayWalletTests(unittest.TestCase):
    def test_four_terms_fit_the_default_cap_at_once(self):
        w = FakeWallet(cap=0.10)
        w.total = 0.01404  # the keyword lookup already spent
        reserve = sum(arm.EST_BY_PATH[p] for p in (AI, PPX, ORG)) * 4
        self.assertLessEqual(w.total + reserve, 0.10)
        for _ in range(4):
            for p in (AI, PPX, ORG):
                w.post("x", p, {"q": p})
        self.assertEqual(w.blocked, [])

    def test_cache_reuses_clean_answers_only(self):
        with tempfile.TemporaryDirectory() as d:
            w = FakeWallet(cap=1.0, cache_dir=d)
            w.post("a", AI, {"keyword": "drain cleaning"})
            w.post("a", AI, {"keyword": "drain cleaning"})
            self.assertEqual(len(w.sent), 1)
            self.assertEqual([c["status"] for c in w.calls], [20000, "cache"])
            self.assertEqual(w.total, 0.004)
            bad = FakeWallet(cap=1.0, cache_dir=d, status=40501)
            bad.post("b", ORG, {"keyword": "x"})
            bad.post("b", ORG, {"keyword": "x"})
            self.assertEqual(len(bad.sent), 2)


if __name__ == "__main__":
    unittest.main()
