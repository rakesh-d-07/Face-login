#!/usr/bin/env python3
"""Runs `rustface auth` when the Site Lock extension asks. Listens on this laptop only."""
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = 47831
RUSTFACE = Path(__file__).resolve().parent.parent / "target/release/rustface"
# Only this extension may ask. Its ID is given on the command line.
ORIGIN = "chrome-extension://" + sys.argv[1]
# Held in memory (tmpfs), private to you, and deleted after each check.
PREVIEW = Path(os.environ["XDG_RUNTIME_DIR"]) / "rustface-preview.jpg"
# Only one check may use the camera at a time.
CAMERA = threading.Lock()


def authenticate():
    if not CAMERA.acquire(blocking=False):
        return False
    try:
        env = dict(os.environ, RUSTFACE_PREVIEW=str(PREVIEW))
        result = subprocess.run([str(RUSTFACE), "auth"], env=env, capture_output=True, timeout=30)
        print(result.stderr.decode(errors="replace"), end="", flush=True)
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False
    finally:
        PREVIEW.unlink(missing_ok=True)
        CAMERA.release()


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        allowed = (
            self.headers.get("Origin") == ORIGIN
            and self.headers.get("Host") == f"127.0.0.1:{PORT}"
        )
        if not allowed:
            self.send_error(403)
        elif self.path == "/auth":
            self.reply("application/json", json.dumps({"ok": authenticate()}).encode())
        elif self.path == "/frame":
            try:
                self.reply("image/jpeg", PREVIEW.read_bytes())
            except FileNotFoundError:
                self.send_response(204)
                self.end_headers()
        else:
            self.send_error(404)

    def reply(self, kind, body):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass  # the preview is polled many times a second


ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
