# RustFace

RustFace is an on-demand Linux face-detection and enrollment prototype written
in Rust using OpenCV. It is not a login/authentication product yet.

# Windows installation
[Windows installation steps ] (https://github.com/rakesh-d-07/Face-login/blob/main/Windows-instalation.md)

## Requirements (Kubuntu/Ubuntu)

```bash
sudo apt update
sudo apt install build-essential pkg-config libopencv-dev libopencv-contrib-dev opencv-data libclang-dev clang cmake
```

Install Rust with rustup, then check `rustc --version` and `cargo --version`.

## Build and install

```bash
chmod +x install.sh uninstall.sh
./install.sh
```

The installer builds the release binary and installs it to `/usr/local/bin`.
It does not change PAM, SDDM, KDE lock-screen or startup-login configuration.

## Commands

```bash
rustface help
rustface preview
rustface enroll
rustface verify-demo
rustface status
```

Press ESC or Q in the preview window to exit. Enrollment stores one normalized
grayscale face crop at `${XDG_DATA_HOME:-~/.local/share}/rustface/enrollment-demo.png`.

## Camera and cascade overrides

```bash
RUSTFACE_CAMERA=1 rustface preview
RUSTFACE_CASCADE=/path/to/haarcascade_frontalface_default.xml rustface preview
```

## Uninstall

```bash
./uninstall.sh
```

The uninstaller asks whether to delete the local enrollment image.

## Security warning

The `verify-demo` command only compares normalized pixel values. It is not
robust face recognition, can be fooled, and must never be used to unlock a
computer. The `auth` module always refuses. No PAM or desktop login integration
is installed. Keep password authentication enabled.
# Face-login
