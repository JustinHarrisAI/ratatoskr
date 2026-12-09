import copy
from pathlib import Path

from ratatoskr_seo.audit import run_audit
from ratatoskr_seo.crawl import Page, Site
from ratatoskr_seo.htmlparse import parse_html
from ratatoskr_seo.profile import Profile, load_profile

ROOT = Path(__file__).resolve().parents[1]

DATA = {
    "domain": "acme-test.example", "name": "Acme Test", "schema_type": "Plumber",
    "services": ["Drain cleaning"],
    "locations": [{"city": "Riverton", "region": "ST", "street": "1 Main Street", "postal_code": "00001", "phone": "(555) 010-0100"}],
    "money_terms": [{"term": "drain cleaning", "owner_page": "/drain-cleaning/"}],
    "claim_rules": {"banned_claims": ["best", "guaranteed"],
                    "required_disclaimers": [{"text": "Written quote first.", "applies_to": ["money"]}]},
}


def profile(**over) -> Profile:
    d = {**copy.deepcopy(DATA), **over}
    return Profile(d)


def page_html(title="Drain Cleaning in Riverton | Acme Test", desc="Acme Test clears drains in Riverton.", h1="Drain cleaning in Riverton",
              lede="Drain cleaning in Riverton starts with a camera look at the pipe before any cable goes in.", extra="", head="", body_words=150,
              canonical="https://acme-test.example/drain-cleaning/", viewport=True):
    parts = ["<!doctype html><html lang=en><head><meta charset=utf-8>"]
    if viewport:
        parts.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
    if title is not None:
        parts.append(f"<title>{title}</title>")
    if desc is not None:
        parts.append(f'<meta name="description" content="{desc}">')
    if canonical:
        parts.append(f'<link rel="canonical" href="{canonical}">')
    parts.append(head + "</head><body><header><nav><a href='/'>Home</a></nav></header><main>")
    if h1:
        parts.append(f"<h1>{h1}</h1>")
    parts.append(f"<p>{lede}</p><p>{'word ' * body_words}</p><p>Written quote first.</p>{extra}</main>")
    parts.append("<footer><p>Acme Test, 1 Main Street. (555) 010-0100</p></footer></body></html>")
    return "".join(parts)


def site_from(prof: Profile, pages: dict, sitemap=None, robots=None, edges=None, statuses=None) -> Site:
    s = Site(profile=prof, hosts=prof.internal_hosts())
    for path, html in pages.items():
        s.pages[path] = Page(path=path, status=(statuses or {}).get(path, 200), final_path=path, html=html, doc=parse_html(html))
    s.sitemap_paths = sorted(sitemap or [])
    s.robots_text, s.robots_status = robots, 200 if robots is not None else 404
    s.edges = sorted(edges or [])
    return s


def checks(prof: Profile, pages: dict, **kw) -> set:
    site = site_from(prof, pages, **kw)
    return {(f.check, f.url) for f in run_audit(prof, site)}


def example(name: str) -> Profile:
    return load_profile(ROOT / "examples" / "profiles" / f"{name}.yaml")
