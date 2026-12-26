#!/usr/bin/env python3
"""Runs `rustface auth` when the Site Lock extension asks. Listens on this laptop only."""
import hashlib
import hmac
import json
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = 47831
RUSTFACE = Path(__file__).resolve().parent.parent / "target/release/rustface"
# Only this extension may ask. Its ID is given on the command line.
ORIGINS = {"chrome-extension://" + sys.argv[1]}
ORIGINS.update("moz-extension://" + uuid for uuid in sys.argv[2:])
ORIGINS.add("chrome-extension://YOUR_ID")
ORIGINS.add("chrome-extension://gebgcckjnlailkeiffjhcilklkhkgdac")
# Held in memory (tmpfs), private to you, and deleted after each check.
PREVIEW = Path(os.environ["XDG_RUNTIME_DIR"]) / "rustface-preview.jpg"
# Only one check may use the camera at a time.
CAMERA = threading.Lock()

PIN_FILE = Path.home() / ".local/share/rustface/pin.json"
MAX_WRONG = 5
WAIT_SECONDS = 60
PIN_LOCK = threading.Lock()
wrong = 0
blocked_until = 0.0
current = None  # the running camera check


def authenticate():
    global current
    if not CAMERA.acquire(blocking=False):
        return False
    try:
        env = dict(os.environ, RUSTFACE_PREVIEW=str(PREVIEW))
        current = subprocess.Popen(
            [str(RUSTFACE), "auth"], env=env,
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        try:
            _, errors = current.communicate(timeout=30)
        except subprocess.TimeoutExpired:
            current.kill()
            current.communicate()
            return False
        print(errors.decode(errors="replace"), end="", flush=True)
        return current.returncode == 0
    except OSError:
        return False
    finally:
        current = None
        PREVIEW.unlink(missing_ok=True)
        CAMERA.release()


def cancel():
    """Stops a running check, which also frees the camera."""
    process = current
    if process is not None and process.poll() is None:
        process.terminate()


def check_pin(pin):
    global wrong, blocked_until
    with PIN_LOCK:
        left = blocked_until - time.monotonic()
        if left > 0:
            return False, f"Too many tries. Wait {int(left) + 1} seconds."
        try:
            saved = json.loads(PIN_FILE.read_text())
            salt = bytes.fromhex(saved["salt"])
            expected = bytes.fromhex(saved["hash"])
        except (OSError, ValueError, KeyError):
            return False, "No PIN set. Run set-pin.py first."
        digest = hashlib.scrypt(pin, salt=salt, n=2**14, r=8, p=1)
        if hmac.compare_digest(digest, expected):
            wrong = 0
            return True, ""
        wrong += 1
        if wrong >= MAX_WRONG:
            wrong = 0
            blocked_until = time.monotonic() + WAIT_SECONDS
        return False, "Wrong PIN."


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        allowed = (
            self.headers.get("Origin") in ORIGINS
            and self.headers.get("Host") == f"127.0.0.1:{PORT}"
        )
        if not allowed:
            print("Refused origin:", self.headers.get("Origin"), flush=True)
            self.send_error(403)
        elif self.path == "/auth":
            self.reply("application/json", json.dumps({"ok": authenticate()}).encode())
        elif self.path == "/cancel":
            cancel()
            self.reply("application/json", b"{}")
        elif self.path == "/pin":
            length = self.headers.get("Content-Length", "")
            if not (length.isdigit() and 0 < int(length) <= 32):
                self.send_error(400)
                return
            ok, message = check_pin(self.rfile.read(int(length)))
            self.reply("application/json", json.dumps({"ok": ok, "message": message}).encode())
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
