#!/usr/bin/env bash
# Usage: ./register.sh EXTENSION_ID   (no sudo)
set -euo pipefail
id="${1:-}"
[[ "$id" =~ ^[a-p]{32}$ ]] || { echo "Give the 32-letter extension ID from brave://extensions" >&2; exit 1; }
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
chmod +x "$here/host.py"
dir="$HOME/.config/BraveSoftware/Brave-Browser/NativeMessagingHosts"
mkdir -p "$dir"
cat > "$dir/com.rustface.lock.json" <<JSON
{
  "name": "com.rustface.lock",
  "description": "RustFace site lock",
  "path": "$here/host.py",
  "type": "stdio",
  "allowed_origins": ["chrome-extension://$id/"]
}
JSON
echo "Registered. Restart Brave."
