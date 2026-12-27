# Install RustFace Web Lock on Windows 10/11

You need an internet connection, a webcam, administrator rights and several GB of free disk space.

Open **PowerShell as Administrator** (Start > type `PowerShell` > Run as administrator) for steps 1 to 3.

## Step 1: Install Visual Studio C++ Build Tools

```powershell
winget install -e --id Microsoft.VisualStudio.2022.BuildTools --override "--wait --passive --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"
```

## Step 2: Install Rust and LLVM

```powershell
winget install -e --id Rustlang.Rustup
winget install -e --id LLVM.LLVM
```

Without `winget`: download `rustup-init.exe` from https://rustup.rs and the Windows 64-bit LLVM installer from https://github.com/llvm/llvm-project/releases

Close PowerShell, open it again as Administrator, then check:

```powershell
rustup default stable-msvc
rustc --version
cargo --version
Test-Path "C:\Program Files\LLVM\bin\libclang.dll"   # should print True
```

## Step 3: Install OpenCV 4.11.0
1. Go to https://github.com/opencv/opencv/releases/tag/4.11.0
2. Download `opencv-4.11.0-windows.exe`.
3. Run it and set the extract folder to `C:\tools`.
4. Check:

```powershell
Test-Path "C:\tools\opencv\build\include"   # should print True
```

## Step 4: Download RustFace
1. Go to https://github.com/rakesh-d-07/Face-login/releases
2. Under **Assets**, download `RustFace-Windows.zip` (not "Source code").
3. Right-click the zip > **Extract All**.

## Step 5: Build and install
In PowerShell as Administrator, go to the extracted folder that contains `install.ps1`. For example:

```powershell
cd "$HOME\Downloads\RustFace-Windows\RustFace"
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

The program is installed to `C:\Program Files\RustFace`. The first build can take several minutes.

## Step 6: Enrol your face
Open a **normal** PowerShell window:

```powershell
cd "C:\Program Files\RustFace"
.\rustface.exe enroll
.\rustface.exe test
```

## Step 7: Add the browser extension
| Browser | Open this address |
|---|---|
| Chrome | `chrome://extensions` |
| Edge | `edge://extensions` |
| Brave | `brave://extensions` |
| Opera | `opera://extensions` |

Turn on **Developer mode**, click **Load unpacked** and choose `C:\Program Files\RustFace\extension`.

**Firefox:** open `about:debugging#/runtime/this-firefox`, click **Load Temporary Add-on** and choose `manifest.json` in that folder. It must be loaded again after each restart.

## Step 8: Pair the browser
1. Open a locked site, such as `instagram.com`, and click **Unlock**.
2. The page shows a command. Run it in PowerShell:

```powershell
cd "C:\Program Files\RustFace"
.\rustface.exe allow chrome-extension://YOUR-ID
```

(Firefox shows a `moz-extension://` address.)

3. Click **Unlock** again, look at the camera and blink once.

## Common problems
| Problem | Fix |
|---|---|
| `cargo` not recognized | Close and reopen PowerShell. |
| `link.exe` not found | Repeat step 1. |
| `libclang` not found | Run `$env:LIBCLANG_PATH="C:\Program Files\LLVM\bin"`, then step 5 again. |
| OpenCV not found | Run `$env:OPENCV_ROOT="your\path\opencv\build"`, then step 5 again. |
| Camera does not open | Settings > Privacy & security > Camera > allow desktop apps. |
