"""Cap, floor and balance helpers shared by every paid path.

The rule: read the balance first (that call is free), then refuse any paid call that would pass the
cap for this run or leave the balance under the floor. No keys means no paid call, ever.
"""
from __future__ import annotations

import base64
import json
import os
import urllib.request
from dataclasses import dataclass

API = "https://api.dataforseo.com/v3/appendix/user_data"
EST_PER_CALL = 0.01  # reserved per call before the real cost is known, same figure the tools use
ENGINES = 3          # AI engines ai_rival_map asks per term
DEFAULT_CAP = 2.00
DEFAULT_FLOOR = 5.00

NEEDS_KEY_TEXT = ("Needs DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD. Create a DataForSEO account, add them to your environment "
                  "or a .env file (see .env.example), and run this command again. Nothing was spent.")


def keys_present(env=None) -> bool:
    env = env if env is not None else os.environ
    return bool(env.get("DATAFORSEO_LOGIN") and env.get("DATAFORSEO_PASSWORD"))


def _num(v, default: float) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def cap_floor(cap=None, floor=None, env=None) -> tuple[float, float]:
    env = env if env is not None else os.environ
    c = cap if cap is not None else _num(env.get("RATATOSKR_CAP"), DEFAULT_CAP)
    f = floor if floor is not None else _num(env.get("RATATOSKR_FLOOR"), DEFAULT_FLOOR)
    return round(c, 4), round(f, 4)


def estimate_rival_map(n_terms: int, runs: int = 1) -> float:
    return round(n_terms * ENGINES * max(1, runs) * EST_PER_CALL, 4)


def estimate_xray(n_terms: int) -> float:
    """Two AI engines and one organic call per term, plus one Labs call when terms are discovered."""
    return round(n_terms * 3 * EST_PER_CALL + EST_PER_CALL, 4)


def read_balance(env=None, opener=None) -> float:
    env = env if env is not None else os.environ
    auth = base64.b64encode(f"{env['DATAFORSEO_LOGIN']}:{env['DATAFORSEO_PASSWORD']}".encode()).decode()
    req = urllib.request.Request(API, headers={"Authorization": f"Basic {auth}"})
    with (opener or urllib.request.urlopen)(req, timeout=30) as r:
        data = json.loads(r.read().decode())
    return float(data["tasks"][0]["result"][0]["money"]["balance"])


@dataclass
class Preflight:
    ok: bool
    reason: str
    balance: float | None = None
    estimate: float = 0.0
    cap: float = DEFAULT_CAP
    floor: float = DEFAULT_FLOOR

    def line(self) -> str:
        bal = f"balance {self.balance:.2f}, " if self.balance is not None else ""
        return f"{bal}estimate {self.estimate:.2f}, cap {self.cap:.2f}, floor {self.floor:.2f}: {'go' if self.ok else 'refused'}. {self.reason}".strip()


def preflight(estimate: float, cap=None, floor=None, env=None, balance_fn=None) -> Preflight:
    """Decide before any paid call. balance_fn is injectable so tests never touch the network."""
    env = env if env is not None else os.environ
    c, f = cap_floor(cap, floor, env)
    if not keys_present(env):
        return Preflight(False, NEEDS_KEY_TEXT, None, estimate, c, f)
    if estimate > c:
        return Preflight(False, f"The estimate {estimate:.2f} is over the cap {c:.2f}. Lower --runs or the term count, or raise --cap on purpose.", None, estimate, c, f)
    try:
        bal = (balance_fn or (lambda: read_balance(env)))()
    except Exception as e:  # noqa: BLE001
        return Preflight(False, f"Could not read the balance ({type(e).__name__}); refusing to spend blind.", None, estimate, c, f)
    if bal - estimate < f:
        return Preflight(False, f"Spending {estimate:.2f} would drop the balance {bal:.2f} under the floor {f:.2f}.", bal, estimate, c, f)
    return Preflight(True, "Within cap and above the floor.", bal, estimate, c, f)
