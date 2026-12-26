#!/usr/bin/env bash
set -Eeuo pipefail

APP="rustface"
PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

if [[ "${EUID}" -eq 0 ]]; then
  echo "Run as your normal user, not with sudo: ./install.sh" >&2
  exit 1
fi

if [[ ! -f /etc/os-release ]]; then
  echo "Cannot identify this Linux distribution." >&2
  exit 1
fi

source /etc/os-release
echo "Installing ${APP} on ${PRETTY_NAME:-Linux}"

for cmd in cargo pkg-config; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "Missing '$cmd'. Install Rust/Cargo and pkg-config, then rerun." >&2
    exit 1
  fi
done

if ! pkg-config --exists opencv4; then
  echo "OpenCV development files not found. On Kubuntu try:" >&2
  echo "  sudo apt install build-essential pkg-config libopencv-dev libopencv-contrib-dev opencv-data libclang-dev clang cmake" >&2
  exit 1
fi

cd "$PROJECT_DIR"
cargo build --release
BIN="$PROJECT_DIR/target/release/$APP"
[[ -x "$BIN" ]] || { echo "Build did not produce $BIN" >&2; exit 1; }

sudo install -Dm755 "$BIN" "/usr/local/bin/$APP"
sudo install -d -m755 /usr/local/share/doc/rustface
sudo install -m644 README.md /usr/local/share/doc/rustface/README.md

printf '\nRustFace installed. Try:\n  rustface help\n  rustface preview\n  rustface enroll\n\nThis prototype does NOT modify PAM, SDDM, KDE or your login settings.\n'
