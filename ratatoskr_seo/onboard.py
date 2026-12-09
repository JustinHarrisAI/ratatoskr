"""Write site-profile.yaml: interactive questions, or non-interactive from a file."""
from __future__ import annotations

import json
import sys
import re
from pathlib import Path

import yaml

from .profile import ProfileError, parse_profile_text, validate

KEY_ORDER = ["domain", "name", "schema_type", "regulated", "services", "locations", "money_terms", "competitors", "voice",
             "claim_rules", "autofix", "robots", "site_repo", "base_url", "gsc_property"]


def dump_profile(data: dict) -> str:
    ordered = {k: data[k] for k in KEY_ORDER if k in data}
    ordered.update({k: v for k, v in sorted(data.items()) if k not in ordered})
    return yaml.safe_dump(ordered, sort_keys=False, allow_unicode=True, default_flow_style=False, width=100)


def write_profile(data: dict, out: Path) -> Path:
    errors = validate(data)
    if errors:
        raise ProfileError(errors)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(dump_profile(data), encoding="utf-8")
    return out


def from_file(src: Path, out: Path, base_url: str | None = None) -> Path:
    if not src.is_file():
        raise ProfileError([f"file not found: {src}"])
    text = src.read_text(encoding="utf-8")
    data = json.loads(text) if src.suffix == ".json" else parse_profile_text(text)
    if base_url:
        data["base_url"] = base_url
    return write_profile(data, out)


def _get_follow(url: str, hops: int = 4):
    from .crawl import http_get
    from urllib.parse import urljoin
    f = http_get(url)
    while hops and 300 <= f.status < 400 and f.headers.get("location"):
        url, hops = urljoin(url, f.headers["location"]), hops - 1
        f = http_get(url)
    return url, f


def domain_hint(doc, host: str) -> str:
    """The host most absolute links point at: the site's public domain when it is served from elsewhere."""
    from collections import Counter
    from urllib.parse import urlparse
    c = Counter(urlparse(ln.get("href") or "").netloc for ln in doc.links if urlparse(ln.get("href") or "").netloc)
    return c.most_common(1)[0][0] if c else host


def from_url(url: str, out: Path, name: str | None = None, city: str | None = None) -> Path:
    """Draft a minimal profile from a live home page: name from the title, money terms from the menu.

    The draft is a starting point. Edit the money terms and the city in the written file.
    """
    from urllib.parse import urlparse
    from .htmlparse import parse_html
    if not re.match(r"https?://", url):
        url = "https://" + url
    final, f = _get_follow(url)
    if f.status != 200 or not f.body:
        raise ProfileError([f"could not read {url}: status {f.status} {f.error or ''}".strip()])
    doc, host = parse_html(f.body), urlparse(final).netloc
    title = (doc.title or "").split("|")[-1].split(" - ")[-1].strip()
    # Links count as the site's own when they share its host. Only a local or staging origin also accepts the
    # public domain its pages link to most. Prevents: social, booking or CDN links written as money terms.
    local = not re.match(r"^[a-z0-9]([a-z0-9.-]*[a-z0-9])?\.[a-z]{2,}$", host.lower().removeprefix("www.")) or \
        any(x in host.lower() for x in ("localhost", "staging", "preview", "dev."))
    same = {host, domain_hint(doc, host)} if local else {host, "www." + host.removeprefix("www."), host.removeprefix("www.")}
    terms, seen = [], set()
    for ln in doc.links:
        u = urlparse(ln.get("href") or "")
        path, text = u.path or "/", (ln.get("text") or "").strip()
        if (u.netloc and u.netloc not in same) or path == "/" or not text or len(text) > 40 or path in seen:
            continue
        if text.lower() in {"home", "about", "about us", "contact", "contact us", "blog", "login", "careers", "privacy policy", "terms"}:
            continue
        seen.add(path)
        terms.append({"term": text.lower(), "owner_page": path})
        if len(terms) == 6:
            break
    nm = name or title or host
    dom_re = re.compile(r"^[a-z0-9]([a-z0-9.-]*[a-z0-9])?\.[a-z]{2,}$")
    domain = host.lower().removeprefix("www.")
    if not dom_re.match(domain):  # a local or staging origin: take the public domain the page links to
        hosts = [urlparse(ln.get("href") or "").netloc.lower().removeprefix("www.") for ln in doc.links]
        domain = next((h for h in hosts if dom_re.match(h)), "local-site.example")
    data = {"domain": domain, "name": nm, "services": [t["term"] for t in terms] or [nm],
            "locations": [{"city": city or "unknown"}], "money_terms": terms or [{"term": nm.lower(), "owner_page": "/"}]}
    origin = f"{urlparse(final).scheme}://{urlparse(final).netloc}"
    if origin != f"https://{data['domain']}":
        data["base_url"] = origin
    return write_profile(data, out)


def _ask(prompt: str, default: str = "", inp=input) -> str:
    suffix = f" [{default}]" if default else ""
    ans = inp(f"{prompt}{suffix}: ").strip()
    return ans or default


def _list(s: str) -> list[str]:
    return [x.strip() for x in s.split(",") if x.strip()]


def interactive(out: Path, inp=input, say=print) -> Path:
    say("Ratatoskr onboarding. Press Enter to accept a default. Nothing here is sent anywhere.")
    data: dict = {}
    domain = _ask("Site domain, no https:// (example: brightsmile-dental.example)", inp=inp).lower()
    data["domain"] = domain.replace("https://", "").replace("http://", "").strip("/")
    data["name"] = _ask("Business name", inp=inp)
    data["services"] = _list(_ask("Services, comma separated", inp=inp))
    say("First location.")
    loc = {"city": _ask("  City", inp=inp)}
    for key, label in (("region", "  State or region"), ("street", "  Street address"), ("postal_code", "  Postal code"), ("phone", "  Phone")):
        v = _ask(label, inp=inp)
        if v:
            loc[key] = v
    data["locations"] = [loc]
    say("Money terms are the searches that bring paying customers. One owner page per term.")
    terms = []
    while True:
        line = _ask("  Money term and its page, like 'dental implants = /services/dental-implants/' (blank to finish)", inp=inp)
        if not line:
            if terms:
                break
            say("  Add at least one.")
            continue
        if "=" not in line:
            say("  Use the form: term = /path/")
            continue
        term, page = (x.strip() for x in line.split("=", 1))
        terms.append({"term": term, "owner_page": page if page.startswith("/") else "/" + page})
    data["money_terms"] = terms
    comp = _list(_ask("Competitor domains, comma separated (optional)", inp=inp))
    if comp:
        data["competitors"] = comp
    voice = _ask("How should the business sound, in a sentence (optional)", inp=inp)
    if voice:
        data["voice"] = voice
    if _ask("Is this a regulated field such as health, legal or finance? (y/n)", "n", inp=inp).lower().startswith("y"):
        data["regulated"] = True
    banned = _list(_ask("Claims you never want written, comma separated (optional, example: best, guaranteed)", inp=inp))
    if banned:
        data["claim_rules"] = {"banned_claims": banned}
    repo = _ask("GitHub repo that holds the site, owner/name (optional, needed only to open fix PRs)", inp=inp)
    if repo:
        data["site_repo"] = repo
    base = _ask("Crawl a different origin, such as staging (optional)", inp=inp)
    if base:
        data["base_url"] = base
    path = write_profile(data, out)
    say(f"Wrote {path}. Next: ratatoskr audit --profile {path}")
    return path


def run(answers: str | None, from_: str | None, out: str, base_url: str | None, url: str | None = None,
        name: str | None = None, city: str | None = None) -> int:
    outp = Path(out)
    try:
        if url:
            p = from_url(url, outp, name, city)
            print(f"Wrote {p} from {url}. Check its money terms and city, then: ratatoskr audit --profile {p}")
            return 0
        if from_:
            p = from_file(Path(from_), outp, base_url)
        elif answers:
            p = from_file(Path(answers), outp, base_url)
        else:
            if not sys.stdin.isatty():
                print("onboard needs a terminal. Without one use --url https://your-site.example, --answers <yaml|json> or --from <profile.yaml>.", file=sys.stderr)
                return 2
            p = interactive(outp)
        if answers or from_:
            print(f"Wrote {p}")
        return 0
    except ProfileError as e:
        print("The profile is not valid:", file=sys.stderr)
        for err in e.errors:
            print(f"  - {err}", file=sys.stderr)
        return 2
