#!/usr/bin/env python3
"""Lets the extension run `rustface auth`. Speaks Chrome's native messaging format."""
import json
import struct
import subprocess
import sys
from pathlib import Path

RUSTFACE = Path(__file__).resolve().parent.parent / "target/release/rustface"


def main():
    header = sys.stdin.buffer.read(4)
    if len(header) != 4:
        return
    message = json.loads(sys.stdin.buffer.read(struct.unpack("=I", header)[0]))
    ok = False
    if message == {"cmd": "auth"}:
        try:
            result = subprocess.run([str(RUSTFACE), "auth"], capture_output=True, timeout=30)
            ok = result.returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            ok = False
    reply = json.dumps({"ok": ok}).encode()
    sys.stdout.buffer.write(struct.pack("=I", len(reply)) + reply)
    sys.stdout.buffer.flush()


main()
