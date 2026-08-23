#!/usr/bin/env python3
"""Local static server and market-data API gateway."""
from __future__ import annotations

import json
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlparse

from env_config import load_env
from market_sources import binance, shfe, sina, yahoo

ROOT = Path(__file__).resolve().parent
load_env(ROOT / ".env")


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path != "/api/market":
            return super().do_GET()
        query = parse_qs(parsed.query)
        get = lambda name, default="": query.get(name, [default])[0]
        source, symbol, interval = get("source"), get("symbol"), get("interval", "5m")
        api_key = self.headers.get("X-Market-API-Key", "").strip() or os.getenv("BINANCE_API_KEY", "").strip()
        try:
            if source == "binance":
                data = binance(symbol, interval, min(int(get("limit", "500")), 1500), api_key)
            elif source == "yahoo":
                data = yahoo(symbol, interval, get("range", "1mo"))
            elif source == "sina":
                data = sina(symbol, interval)
            elif source == "shfe":
                data = shfe(symbol, min(int(get("limit", "90")), 90))
            else:
                raise ValueError("未知数据源")
            self.respond(200, {"source":source, "symbol":symbol, "interval":interval, "bars":data})
        except (ValueError, KeyError, HTTPError, URLError, TimeoutError, json.JSONDecodeError) as error:
            self.respond(502, {"error":str(error)})

    def respond(self, status, body):
        payload = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"期货看板：http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
