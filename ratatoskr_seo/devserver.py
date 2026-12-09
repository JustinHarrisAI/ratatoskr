"""Serve a static fixture site on localhost.

A site folder may hold `_server.json` (never served) to add behaviour a plain file server lacks:
  {"redirects": {"/old/": "/new/"}, "status": {"/gone/": 410}, "headers": {"/x/": {"X-Robots-Tag": "noindex"}}}
"""
from __future__ import annotations

import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, config=None, **kw):
        self.config = config or {}
        super().__init__(*a, **kw)

    def log_message(self, *a):  # quiet
        pass

    def _special(self):
        path = self.path.split("?")[0]
        if path == "/_server.json":
            self.send_error(404)
            return True
        red = self.config.get("redirects", {})
        if path in red:
            self.send_response(301)
            self.send_header("Location", red[path])
            self.send_header("Content-Length", "0")
            self.end_headers()
            return True
        st = self.config.get("status", {})
        if path in st:
            self.send_error(int(st[path]))
            return True
        return False

    def do_GET(self):
        if not self._special():
            super().do_GET()

    def do_HEAD(self):
        if not self._special():
            super().do_HEAD()

    def end_headers(self):
        extra = self.config.get("headers", {}).get(self.path.split("?")[0], {})
        for k, v in sorted(extra.items()):
            self.send_header(k, v)
        super().end_headers()


def make_server(site_dir: str | Path, port: int = 0, host: str = "127.0.0.1") -> ThreadingHTTPServer:
    root = Path(site_dir).resolve()
    cfg_file = root / "_server.json"
    cfg = json.loads(cfg_file.read_text()) if cfg_file.is_file() else {}
    return ThreadingHTTPServer((host, port), partial(Handler, directory=str(root), config=cfg))


def serve_in_thread(site_dir: str | Path, port: int = 0):
    """Start a server in a daemon thread. Returns (server, base_url)."""
    srv = make_server(site_dir, port)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"
