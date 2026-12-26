#!/usr/bin/env python3
"""Runs `rustface auth` when the Site Lock extension asks. Listens on this laptop only."""
import json
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

PORT = 47831
RUSTFACE = Path(__file__).resolve().parent.parent / "target/release/rustface"
# Only this extension may ask. Its ID is given on the command line.
ORIGIN = "chrome-extension://" + sys.argv[1]


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        allowed = (
            self.path == "/auth"
            and self.headers.get("Origin") == ORIGIN
            and self.headers.get("Host") == f"127.0.0.1:{PORT}"
        )
        if not allowed:
            self.send_error(403)
            return
        try:
            result = subprocess.run([str(RUSTFACE), "auth"], capture_output=True, timeout=30)
            ok = result.returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            ok = False
        body = json.dumps({"ok": ok}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


# One request at a time, so only one check uses the camera.
HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
