#!/usr/bin/env python3
"""Sets the backup PIN for the site lock. Only a salted hash is saved."""
import getpass
import hashlib
import json
import os
from pathlib import Path

folder = Path.home() / ".local/share/rustface"
pin = getpass.getpass("New PIN (6 to 12 digits): ")
if not (pin.isascii() and pin.isdigit() and 6 <= len(pin) <= 12):
    raise SystemExit("Use 6 to 12 digits. Nothing changed.")
if getpass.getpass("Type it again: ") != pin:
    raise SystemExit("PINs do not match. Nothing changed.")
salt = os.urandom(16)
digest = hashlib.scrypt(pin.encode(), salt=salt, n=2**14, r=8, p=1)
folder.mkdir(mode=0o700, parents=True, exist_ok=True)
path = folder / "pin.json"
with open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
    json.dump({"salt": salt.hex(), "hash": digest.hex()}, f)
print("PIN saved.")
