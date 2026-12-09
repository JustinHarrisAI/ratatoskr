"""Load and validate site-profile.yaml.

Validation is hand rolled (no jsonschema dependency) and reads the same schema file that ships
with the package, so the schema and the checker cannot drift apart.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import yaml

SCHEMA_PATH = Path(__file__).resolve().parent / "data" / "site-profile.schema.json"


class ProfileError(ValueError):
    """The profile is unreadable or breaks the schema."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


def load_schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


_TYPES = {
    "string": lambda v: isinstance(v, str),
    "boolean": lambda v: isinstance(v, bool),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "array": lambda v: isinstance(v, list),
    "object": lambda v: isinstance(v, dict),
}


def _check(value: Any, schema: dict, path: str, errors: list[str]) -> None:
    t = schema.get("type")
    if t and not _TYPES[t](value):
        errors.append(f"{path or 'profile'}: expected {t}, got {type(value).__name__}")
        return
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: must be one of {', '.join(map(str, schema['enum']))}")
    if isinstance(value, str):
        if len(value.strip()) < schema.get("minLength", 0):
            errors.append(f"{path}: must not be empty" if schema.get("minLength") == 1 else f"{path}: too short")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append(f"{path}: does not match the expected format ({schema['pattern']})")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errors.append(f"{path}: needs at least {schema['minItems']} item(s)")
        if "items" in schema:
            for i, item in enumerate(value):
                _check(item, schema["items"], f"{path}[{i}]", errors)
    if isinstance(value, dict):
        props = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{path + '.' if path else ''}{key}: required")
        for key, sub in value.items():
            if key in props:
                _check(sub, props[key], f"{path + '.' if path else ''}{key}", errors)
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path + '.' if path else ''}{key}: unknown field")
    if "oneOf" in schema:
        if not any(not _errs(value, s, path) for s in schema["oneOf"]):
            errors.append(f"{path}: matches none of the allowed shapes")


def _errs(value: Any, schema: dict, path: str) -> list[str]:
    out: list[str] = []
    _check(value, schema, path, out)
    return out


def validate(data: Any, schema: dict | None = None) -> list[str]:
    """Return a sorted list of problems. Empty means valid."""
    errors: list[str] = []
    _check(data, schema or load_schema(), "", errors)
    return sorted(set(errors))


def _words(s: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", s.lower())


class Profile:
    """Read only view over a validated profile dict."""

    def __init__(self, data: dict):
        self.data = data

    # plain fields
    @property
    def domain(self) -> str:
        return self.data["domain"]

    @property
    def name(self) -> str:
        return self.data["name"]

    @property
    def schema_type(self) -> str:
        return self.data.get("schema_type") or "LocalBusiness"

    @property
    def regulated(self) -> bool:
        return bool(self.data.get("regulated", False))

    @property
    def services(self) -> list[str]:
        return list(self.data["services"])

    @property
    def locations(self) -> list[dict]:
        return list(self.data["locations"])

    @property
    def money_terms(self) -> list[dict]:
        return [dict(t) for t in self.data["money_terms"]]

    @property
    def voice(self) -> str:
        return self.data.get("voice", "")

    @property
    def banned_claims(self) -> list[str]:
        return list((self.data.get("claim_rules") or {}).get("banned_claims") or [])

    @property
    def required_disclaimers(self) -> list[dict]:
        return list((self.data.get("claim_rules") or {}).get("required_disclaimers") or [])

    @property
    def autofix(self) -> list[str]:
        return list(self.data.get("autofix") or [])

    @property
    def site_repo(self) -> str | None:
        return self.data.get("site_repo")

    @property
    def base_url(self) -> str | None:
        return self.data.get("base_url")

    @property
    def keep_blocked(self) -> list[str]:
        return [a.lower() for a in (self.data.get("robots") or {}).get("keep_blocked") or []]

    @property
    def gsc_property(self) -> str | None:
        return self.data.get("gsc_property")

    # derived
    @property
    def competitors(self) -> list[dict]:
        out = []
        for c in self.data.get("competitors") or []:
            if isinstance(c, str):
                out.append({"host": c, "name": ""})
            else:
                out.append({"host": c["host"], "name": c.get("name", "")})
        return out

    def competitor_names(self) -> list[str] | None:
        """Brand names for the blog gate brand check. None when no competitors are listed."""
        if not self.competitors:
            return None
        names = []
        for c in self.competitors:
            if c["name"]:
                names.append(c["name"])
            else:
                label = c["host"].lower().replace("www.", "").split(".")[0]
                names.append(label.replace("-", " "))
        return sorted(set(names))

    def phones(self) -> list[str]:
        """Ten digit phone numbers from every location."""
        out = []
        for loc in self.locations:
            d = re.sub(r"\D", "", loc.get("phone", ""))
            if len(d) >= 10:
                out.append(d[-10:])
        return sorted(set(out))

    def streets(self) -> list[str]:
        return sorted({"".join(_words(loc["street"])) for loc in self.locations if loc.get("street")})

    def location_tokens(self) -> list[str]:
        toks = set()
        for loc in self.locations:
            toks.update(_words(loc["city"]))
        return sorted(toks)

    def location_words(self) -> set[str]:
        toks = set(self.location_tokens())
        for loc in self.locations:
            toks.update(_words(loc.get("region", "")))
        return toks

    def internal_hosts(self, base_url: str | None = None) -> set[str]:
        from urllib.parse import urlparse

        hosts = {self.domain.lower(), "www." + self.domain.lower()}
        b = base_url or self.base_url
        if b:
            hosts.add(urlparse(b).netloc.lower())
        return hosts

    def canonical_url(self, path: str) -> str:
        return f"https://{self.domain}{path}"

    def owner_paths(self) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        for t in self.money_terms:
            out.setdefault(t["owner_page"], []).append(t["term"])
        return {k: sorted(v) for k, v in sorted(out.items())}

    def to_dict(self) -> dict:
        return json.loads(json.dumps(self.data))


def parse_profile_text(text: str) -> dict:
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as e:
        raise ProfileError([f"not valid YAML: {str(e).splitlines()[0]}"]) from e
    if not isinstance(data, dict):
        raise ProfileError(["profile must be a mapping of field names to values"])
    return data


def load_profile(path: str | Path, base_url: str | None = None) -> Profile:
    p = Path(path)
    if not p.is_file():
        raise ProfileError([f"profile not found: {p}"])
    data = parse_profile_text(p.read_text(encoding="utf-8"))
    if base_url:
        data["base_url"] = base_url
    errors = validate(data)
    if errors:
        raise ProfileError(errors)
    return Profile(data)
