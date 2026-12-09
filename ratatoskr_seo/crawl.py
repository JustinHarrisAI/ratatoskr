"""Polite stdlib crawler: robots.txt, sitemap, then internal links."""
from __future__ import annotations

import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

from . import USER_AGENT
from .htmlparse import Doc, parse_html
from .profile import Profile

MAX_BODY = 2_000_000
MAX_HOPS = 10


@dataclass
class Fetched:
    url: str
    status: int
    headers: dict
    body: str
    error: str | None = None


@dataclass
class Page:
    path: str
    status: int = 0
    final_path: str | None = None
    chain: list = field(default_factory=list)  # [(path, status)] for every redirect hop
    headers: dict = field(default_factory=dict)
    html: str = ""
    doc: Doc | None = None
    error: str | None = None

    @property
    def redirected(self) -> bool:
        return bool(self.chain)

    @property
    def ok_html(self) -> bool:
        return self.status == 200 and self.doc is not None and not self.chain

    @property
    def xrobots_noindex(self) -> bool:
        return "noindex" in self.headers.get("x-robots-tag", "").lower()

    @property
    def noindex(self) -> bool:
        return bool(self.doc and self.doc.noindex) or self.xrobots_noindex


@dataclass
class Site:
    profile: Profile
    pages: dict = field(default_factory=dict)
    sitemap_paths: list = field(default_factory=list)
    sitemap_status: int = 0
    robots_text: str | None = None
    robots_status: int = 0
    llms_status: int = 0
    edges: list = field(default_factory=list)  # (source_path, target_path, text, chrome)
    skipped_by_robots: list = field(default_factory=list)
    hosts: set = field(default_factory=set)
    crawled: bool = True
    known_titles: dict = field(default_factory=dict)
    known_descriptions: dict = field(default_factory=dict)

    def titles(self) -> dict:
        t = dict(self.known_titles)
        for p, page in self.pages.items():
            if page.ok_html and page.doc.title:
                t[p] = page.doc.title
        return t

    def descriptions(self) -> dict:
        t = dict(self.known_descriptions)
        for p, page in self.pages.items():
            if page.ok_html and page.doc.description:
                t[p] = page.doc.description
        return t


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def http_get(url: str, timeout: float = 15.0) -> Fetched:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml,application/xml,text/plain;q=0.9,*/*;q=0.5"})
    try:
        with _opener.open(req, timeout=timeout) as r:
            return _read(url, r.status, r.headers, r)
    except urllib.error.HTTPError as e:
        return _read(url, e.code, e.headers, e)
    except Exception as e:  # noqa: BLE001 - network failure is data here
        return Fetched(url, 0, {}, "", error=f"{type(e).__name__}: {str(e)[:100]}")


def _read(url, status, headers, fp) -> Fetched:
    h = {k.lower(): v for k, v in headers.items()}
    ctype = h.get("content-type", "").lower()
    body = ""
    if status < 300 or status >= 400:
        if not ctype or any(x in ctype for x in ("text", "xml", "json", "html")):
            try:
                raw = fp.read(MAX_BODY)
                body = raw.decode("utf-8", errors="replace")
            except Exception:  # noqa: BLE001
                body = ""
    return Fetched(url, status, h, body)


class Crawler:
    def __init__(self, profile: Profile, base_url: str | None = None, max_pages: int = 200, delay: float = 0.2,
                 timeout: float = 15.0, fetch=None):
        self.profile = profile
        b = base_url or profile.base_url or f"https://{profile.domain}"
        self.base = b.rstrip("/")
        self.max_pages = max_pages
        self.delay = delay
        self.timeout = timeout
        self.fetch = fetch or http_get
        self.hosts = profile.internal_hosts(self.base)
        self.hosts.add(urlparse(self.base).netloc.lower())
        self.last = 0.0
        self.requests = 0

    # url helpers
    def to_path(self, url: str) -> str | None:
        u = urlparse(url)
        if u.scheme not in ("http", "https", ""):
            return None
        if u.netloc and u.netloc.lower() not in self.hosts:
            return None
        path = u.path or "/"
        return path + (f"?{u.query}" if u.query else "")

    def url_for(self, path: str) -> str:
        return self.base + path

    def _get(self, path: str) -> Fetched:
        gap = self.delay - (time.monotonic() - self.last)
        if gap > 0:
            time.sleep(gap)
        self.requests += 1
        f = self.fetch(self.url_for(path), self.timeout)
        self.last = time.monotonic()
        return f

    def _load(self, path: str, robots) -> Page:
        page = Page(path=path)
        cur = path
        seen = [path]
        for _ in range(MAX_HOPS + 1):
            f = self._get(cur)
            if f.error:
                page.status, page.error = 0, f.error
                return page
            if 300 <= f.status < 400 and f.headers.get("location"):
                nxt = self.to_path(urljoin(self.url_for(cur), f.headers["location"]))
                page.chain.append((cur, f.status))
                if nxt is None:
                    page.status, page.final_path, page.error = f.status, None, "redirects off site"
                    return page
                if nxt in seen:
                    page.status, page.error = 0, "redirect loop"
                    return page
                if robots is not None and not robots.can_fetch(USER_AGENT, self.url_for(nxt)):
                    page.status, page.final_path, page.error = f.status, nxt, "redirect target blocked by robots.txt"
                    return page
                seen.append(nxt)
                cur = nxt
                continue
            page.status, page.final_path, page.headers = f.status, cur, f.headers
            ctype = f.headers.get("content-type", "").lower()
            if f.status == 200 and f.body and ("html" in ctype or not ctype):
                page.html = f.body
                page.doc = parse_html(f.body)
            return page
        page.status, page.error = 0, "too many redirects"
        return page

    def run(self) -> Site:
        site = Site(profile=self.profile, hosts=set(self.hosts))
        rf = self._get("/robots.txt")
        site.robots_status = rf.status
        robots = None
        if rf.status == 200:
            site.robots_text = rf.body
            robots = RobotFileParser()
            robots.parse(rf.body.splitlines())
            robots.modified()
        sm_paths, site.sitemap_status = self._sitemaps(site.robots_text or "")
        site.sitemap_paths = sorted(set(sm_paths))
        site.llms_status = self._get("/llms.txt").status
        queue = ["/"] + [p for p in site.sitemap_paths if p != "/"]
        queue += [o for o in sorted(self.profile.owner_paths()) if o not in queue]
        done: set = set()
        i = 0
        while i < len(queue) and len(done) < self.max_pages:
            path = queue[i]
            i += 1
            if path in done:
                continue
            done.add(path)
            if robots is not None and not robots.can_fetch(USER_AGENT, self.url_for(path)):
                site.skipped_by_robots.append(path)
                continue
            page = self._load(path, robots)
            site.pages[path] = page
            if page.final_path and page.final_path != path and page.final_path not in done and page.final_path not in queue:
                queue.append(page.final_path)
            if page.ok_html:
                new = []
                for ln in page.doc.links:
                    href = ln["href"].strip()
                    if not href or href.startswith(("#", "mailto:", "tel:", "javascript:", "data:")):
                        continue
                    tgt = self.to_path(urljoin(self.url_for(path), href))
                    if tgt is None:
                        continue
                    site.edges.append((path, tgt, ln["text"], ln["chrome"]))
                    new.append(tgt)
                for t in sorted(set(new)):
                    if t not in done and t not in queue:
                        queue.append(t)
        site.edges = sorted(set(site.edges))
        return site

    def _sitemaps(self, robots_text: str) -> tuple[list, int]:
        urls = ["/sitemap.xml"]
        for line in robots_text.splitlines():
            if line.lower().startswith("sitemap:"):
                p = self.to_path(line.split(":", 1)[1].strip())
                if p and p not in urls:
                    urls.append(p)
        found: list = []
        first_status = 0
        seen: set = set()
        stack = list(reversed(urls))
        while stack and len(seen) < 20:
            sp = stack.pop()
            if sp in seen:
                continue
            seen.add(sp)
            f = self._get(sp)
            if sp == urls[0]:
                first_status = f.status
            if f.status != 200:
                continue
            locs = [x.strip() for x in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", f.body)]
            if "<sitemapindex" in f.body:
                for loc in locs:
                    p = self.to_path(loc)
                    if p:
                        stack.append(p)
            else:
                for loc in locs:
                    p = self.to_path(loc)
                    if p:
                        found.append(p)
        return found, first_status


def crawl(profile: Profile, base_url: str | None = None, max_pages: int = 200, delay: float = 0.2,
          timeout: float = 15.0, fetch=None) -> Site:
    return Crawler(profile, base_url, max_pages, delay, timeout, fetch).run()
