#!/usr/bin/env bash
# Usage: ./register-firefox.sh INTERNAL_UUID   (no sudo)
set -euo pipefail
uuid="${1:-}"
[[ "$uuid" =~ ^[0-9a-f-]{36}$ ]] || { echo "Give the Internal UUID from about:debugging" >&2; exit 1; }
unit="$HOME/.config/systemd/user/rustface-lock.service"
sed -i -E "s|(server\.py [a-p]{32}).*|\1 $uuid|" "$unit"
systemctl --user daemon-reload
systemctl --user restart rustface-lock
echo "Firefox connected."
