import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from ratatoskr_seo import cli, money, onboard
from ratatoskr_seo.mcp_server import handle, serve
from ratatoskr_seo.profile import ProfileError, load_profile
from tests.helpers import ROOT


class Quiet(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        stack.enter_context(contextlib.redirect_stderr(io.StringIO()))
        self.addCleanup(stack.close)


class McpTests(Quiet):
    def test_handshake_and_list(self):
        r = handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}})
        self.assertEqual(r["result"]["serverInfo"]["name"], "ratatoskr")
        self.assertIsNone(handle({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        names = sorted(t["name"] for t in handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})["result"]["tools"])
        self.assertEqual(names, ["ratatoskr_audit", "ratatoskr_fix_preview", "ratatoskr_gate", "ratatoskr_visibility", "ratatoskr_xray"])

    def test_unknown_method_and_bad_json(self):
        self.assertEqual(handle({"jsonrpc": "2.0", "id": 3, "method": "x"})["error"]["code"], -32601)
        out = io.StringIO()
        serve(io.StringIO("not json\n"), out)
        self.assertEqual(json.loads(out.getvalue())["error"]["code"], -32700)

    def test_tool_error_is_reported_not_raised(self):
        r = handle({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "ratatoskr_gate", "arguments": {"profile": "missing.yaml", "post": "x"}}})
        self.assertTrue(r["result"]["isError"])


class OnboardTests(Quiet):
    def test_from_copies_and_overrides_base_url(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "p.yaml"
            self.assertEqual(onboard.run(None, str(ROOT / "examples/profiles/dental-clinic.yaml"), str(out), "http://127.0.0.1:1234"), 0)
            self.assertEqual(load_profile(out).base_url, "http://127.0.0.1:1234")

    def test_answers_file_json_and_invalid(self):
        with tempfile.TemporaryDirectory() as td:
            ans = Path(td) / "a.json"
            ans.write_text(json.dumps({"domain": "x-shop.example", "name": "X", "services": ["a"], "locations": [{"city": "Y"}],
                                       "money_terms": [{"term": "x y", "owner_page": "/x/"}]}))
            self.assertEqual(onboard.run(str(ans), None, str(Path(td) / "o.yaml"), None), 0)
            ans.write_text(json.dumps({"domain": "bad"}))
            self.assertEqual(onboard.run(str(ans), None, str(Path(td) / "o2.yaml"), None), 2)
            self.assertFalse((Path(td) / "o2.yaml").exists())

    def test_interactive_with_scripted_answers(self):
        answers = iter(["quick-fix.example", "Quick Fix", "Repairs, Installs", "Riverton", "ST", "", "", "(555) 010-0001",
                        "repairs = /repairs/", "", "", "", "n", "", "", ""])
        with tempfile.TemporaryDirectory() as td:
            out = onboard.interactive(Path(td) / "p.yaml", inp=lambda _p: next(answers), say=lambda *_a: None)
            p = load_profile(out)
            self.assertEqual(p.money_terms[0]["owner_page"], "/repairs/")
            self.assertEqual(p.services, ["Repairs", "Installs"])

    def test_missing_from_file(self):
        self.assertEqual(onboard.run(None, "nope.yaml", "x.yaml", None), 2)


class MoneyTests(unittest.TestCase):
    ENV = {"DATAFORSEO_LOGIN": "a", "DATAFORSEO_PASSWORD": "b"}

    def test_no_keys_never_spends(self):
        pf = money.preflight(0.1, env={}, balance_fn=lambda: self.fail("balance read without keys"))
        self.assertFalse(pf.ok)
        self.assertIn("DATAFORSEO_LOGIN", pf.reason)

    def test_cap_floor_and_balance_first(self):
        calls = []
        pf = money.preflight(1.0, 2.0, 5.0, self.ENV, lambda: calls.append(1) or 5.9)
        self.assertEqual(calls, [1])
        self.assertFalse(pf.ok)
        self.assertFalse(money.preflight(2.5, 2.0, 5.0, self.ENV, lambda: 99).ok)
        self.assertTrue(money.preflight(1.0, 2.0, 5.0, self.ENV, lambda: 99).ok)

    def test_balance_error_refuses(self):
        def boom():
            raise OSError("down")
        self.assertFalse(money.preflight(0.1, 2.0, 5.0, self.ENV, boom).ok)

    def test_env_cap_and_floor(self):
        self.assertEqual(money.cap_floor(env={"RATATOSKR_CAP": "0.5", "RATATOSKR_FLOOR": "9"}), (0.5, 9.0))
        self.assertEqual(money.cap_floor(env={}), (2.0, 5.0))


class CliTests(Quiet):
    def test_parser_has_every_command(self):
        sub = cli.build_parser()._subparsers._group_actions[0].choices
        self.assertEqual(sorted(sub), ["audit", "demo", "evals", "fix", "gate", "mcp", "onboard", "visibility", "xray"])

    def test_invalid_profile_exit_code(self):
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "p.yaml"
            bad.write_text("domain: nope\n")
            self.assertEqual(cli.main(["audit", "--profile", str(bad)]), 2)


class GateTests(unittest.TestCase):
    def test_verdicts(self):
        from ratatoskr_seo.gate import run_gate
        base = ROOT / "evals" / "gate_cases"
        p = load_profile(ROOT / "examples/profiles/plumbing-company.yaml")
        self.assertEqual(run_gate(p, str(base / "write-water-heater-leak.md"))["verdict"], "write")
        self.assertEqual(run_gate(p, str(base / "write-water-heater-leak.md"), volume=3)["code"], "skip-1 reason=volume")
        with self.assertRaises(ValueError):
            run_gate(p, str(base / "missing.md"))


if __name__ == "__main__":
    unittest.main()
