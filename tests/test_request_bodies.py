"""Pins the exact DataForSEO request bodies built by ai_rival_map.ENGINES, in both copies, with no network.
ChatGPT llm_scraper takes force_web_search (web_search is rejected with error 40506); Perplexity llm_responses
takes web_search."""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COPIES = {"agent": ROOT / "tools" / "ai_rival_map.py",
          "public": ROOT / "public" / "ratatoskr_seo" / "tools" / "ai_rival_map.py"}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class RequestBodyTests(unittest.TestCase):
    def test_bodies(self):
        for label, path in COPIES.items():
            with self.subTest(copy=label):
                engines = load(f"arm_{label}", path).ENGINES
                path_c, build_c = engines["chatgpt"]
                self.assertEqual(path_c, "/v3/ai_optimization/chat_gpt/llm_scraper/live/advanced")
                self.assertEqual(build_c("q"), {"keyword": "q", "language_code": "en",
                                                "location_name": "United States", "force_web_search": True})
                path_p, build_p = engines["perplexity-sonar"]
                self.assertEqual(path_p, "/v3/ai_optimization/perplexity/llm_responses/live")
                self.assertEqual(build_p("q"), {"user_prompt": "q", "model_name": "sonar", "web_search": True})


if __name__ == "__main__":
    unittest.main()
