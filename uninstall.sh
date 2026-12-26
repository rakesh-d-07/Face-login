#!/usr/bin/env bash
set -Eeuo pipefail

if [[ "${EUID}" -eq 0 ]]; then
  echo "Run as your normal user, not with sudo: ./uninstall.sh" >&2
  exit 1
fi

sudo rm -f /usr/local/bin/rustface
sudo rm -rf /usr/local/share/doc/rustface

read -r -p "Also delete your local RustFace enrollment image? [y/N] " answer
if [[ "$answer" =~ ^[Yy]$ ]]; then
  data_dir="${XDG_DATA_HOME:-$HOME/.local/share}/rustface"
  rm -rf -- "$data_dir"
  echo "Local enrollment data removed: $data_dir"
fi

echo "RustFace program removed. Login configuration was never changed."
