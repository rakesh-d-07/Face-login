#!/usr/bin/env python3
"""RustFace Lock window. The face and app-lock work is done by the Rust program."""
import base64, hashlib, hmac, json, os, re, secrets, shutil, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUSTFACE = ROOT / "target/release/rustface"
DATA = Path.home() / ".local/share/rustface"
FACE, PIN, TRIES = DATA / "embeddings.txt", DATA / "pin.json", DATA / "app-pin-tries"
MINE = Path.home() / ".local/share/applications"
MARK = "# added by RustFace lock-app"
FOLDERS = ["/usr/share/applications", "/usr/local/share/applications",
           "/var/lib/snapd/desktop/applications", "/var/lib/flatpak/exports/share/applications"]
os.environ["RUSTFACE_MODEL_DIR"] = str(ROOT / "models")
signed_in = False
server_process = None


def set_pin(pin):
    if not 6 <= len(pin.encode()) <= 32:
        raise ValueError("Use 6 to 32 characters.")
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(pin.encode(), salt=salt, n=2**14, r=8, p=1)
    PIN.touch(mode=0o600)
    PIN.write_text(json.dumps({"salt": salt.hex(), "hash": digest.hex()}))


def check_pin(pin):
    wrong, until = map(int, TRIES.read_text().split()) if TRIES.exists() else (0, 0)
    if time.time() < until:
        raise ValueError(f"Too many tries. Wait {int(until - time.time())} seconds.")
    saved = json.loads(PIN.read_text())
    digest = hashlib.scrypt(pin.encode(), salt=bytes.fromhex(saved["salt"]), n=2**14, r=8, p=1)
    if not hmac.compare_digest(digest.hex(), saved["hash"]):
        wrong += 1
        TRIES.write_text(f"0 {int(time.time()) + 60}" if wrong >= 5 else f"{wrong} 0")
        raise ValueError("Wrong PIN.")
    TRIES.write_text("0 0")


def icon(name):
    places = [Path(name)] if name.startswith("/") else (
        f for p in ("icons/hicolor/*/apps", "icons/breeze/apps/48", "pixmaps")
        for ext in ("png", "svg") for f in Path("/usr/share").glob(f"{p}/{name}.{ext}"))
    for f in places:
        if f.is_file() and f.suffix in (".png", ".svg"):
            kind = "svg+xml" if f.suffix == ".svg" else "png"
            return f"data:image/{kind};base64," + base64.b64encode(f.read_bytes()).decode()
    return ""


def apps():
    found = {}
    for folder in FOLDERS:
        for file in Path(folder).glob("*.desktop"):
            text = file.read_text(errors="replace").split("\n[Desktop Action")[0]
            keys = dict(re.findall(r"^(Name|Icon|NoDisplay)=(.*)$", text, re.M))
            if keys.get("NoDisplay") == "true" or "rustface-lock" in file.name or "Name" not in keys:
                continue
            mine = MINE / file.name
            found.setdefault(file.name, {"id": file.name, "name": keys["Name"],
                "icon": icon(keys.get("Icon", "")),
                "locked": mine.exists() and mine.read_text(errors="replace").startswith(MARK)})
    return sorted(found.values(), key=lambda a: a["name"].lower())


def sites():
    file = DATA / "sites.json"
    return json.loads(file.read_text()) if file.exists() else {"sites": [], "extension": ""}


def start_server():
    global server_process
    extension = sites()["extension"]
    if extension:
        if server_process:
            server_process.terminate()
        command = [sys.executable, str(ROOT / "browser-lock/server.py"), extension]
        server_process = subprocess.Popen(command, start_new_session=True)
        auto = Path.home() / ".config/autostart/rustface-server.desktop"
        auto.parent.mkdir(parents=True, exist_ok=True)
        auto.write_text("[Desktop Entry]\nType=Application\nName=RustFace website lock\n"
                        f"Exec={' '.join(command)}\n")


def save(chosen, names, extension):
    problems = []
    for app in apps():
        wanted = app["id"] in chosen
        if wanted != app["locked"]:
            done = subprocess.run([str(RUSTFACE), "lock" if wanted else "unlock", app["id"]],
                                  capture_output=True)
            if done.returncode:
                problems.append(app["name"])
    names = [s for s in names if re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", s)]
    if extension and not re.fullmatch(r"[a-p]{32}", extension):
        raise ValueError("The extension ID is 32 letters from a to p.")
    (DATA / "sites.json").write_text(json.dumps({"sites": names, "extension": extension}))
    folder = DATA / "extension"
    shutil.copytree(ROOT / "browser-lock/extension", folder, dirs_exist_ok=True)
    script = folder / "sites.js"
    script.write_text(re.sub(r"const SITES = \[.*?\];", lambda m: f"const SITES = {json.dumps(names)};",
                             script.read_text(), flags=re.S))
    start_server()
    extra = f" Could not change: {', '.join(problems)}." if problems else ""
    return f"Saved. Reload the extension from {folder}.{extra}"


def screen(message=""):
    if PIN.exists() and not signed_in:
        return {"screen": "login", "face": FACE.exists(), "message": message}
    if not signed_in:
        return {"screen": "pin" if FACE.exists() else "face", "message": message}
    return {"screen": "home", "apps": apps(), "face": FACE.exists(), "message": message, **sites()}


def handle(q):
    global signed_in
    cmd = q.get("cmd")
    if cmd == "login":
        check_pin(q["pin"])
        signed_in = True
    elif cmd == "face_login":
        if subprocess.run([str(RUSTFACE), "auth"], timeout=60).returncode:
            raise ValueError("Face not recognised. Use your PIN.")
        signed_in = True
    elif cmd == "skip" and not PIN.exists():
        return {"screen": "pin"}
    elif cmd == "enroll" and (signed_in or not PIN.exists()):
        before = FACE.stat().st_mtime_ns if FACE.exists() else 0
        subprocess.run([str(RUSTFACE), "enroll"], timeout=90)
        if not FACE.exists() or FACE.stat().st_mtime_ns == before:
            raise ValueError("Face not saved. Check the camera and try again.")
        return screen("Face saved.")
    elif cmd == "set_pin" and (signed_in or not PIN.exists()):
        if signed_in and PIN.exists():
            check_pin(q.get("old", ""))
        set_pin(q["pin"])
        signed_in = True
        return screen("PIN saved.")
    elif cmd == "delete_face" and signed_in:
        check_pin(q["old"])
        FACE.unlink(missing_ok=True)
        return screen("Face deleted.")
    elif cmd == "save" and signed_in:
        return {"message": save(q["apps"], q["sites"], q["extension"])}
    elif cmd != "ready":
        raise ValueError("Not allowed.")
    return screen()


class Handler(BaseHTTPRequestHandler):
    def reply(self, kind, text):
        if self.headers.get("Host") != self.server.address:
            return self.send_error(403)
        data = text.encode()
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        page = (ROOT / "desktop/ui.html").read_text()
        self.reply("text/html", page.replace("TOKEN", self.server.token))

    def do_POST(self):
        if self.headers.get("X-Token") != self.server.token:
            return self.send_error(403)
        try:
            answer = handle(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        except Exception as error:
            answer = {"message": str(error)}
        self.reply("application/json", json.dumps(answer))

    def log_message(self, *args):
        pass


def make_server():
    DATA.mkdir(parents=True, exist_ok=True)
    DATA.chmod(0o700)
    server = HTTPServer(("127.0.0.1", 0), Handler)
    server.token = secrets.token_urlsafe(16)
    server.address = f"127.0.0.1:{server.server_port}"
    return server


if __name__ == "__main__":
    from PyQt6.QtCore import QUrl
    from PyQt6.QtGui import QIcon
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtWebEngineWidgets import QWebEngineView

    server = make_server()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    start_server()
    window_app = QApplication(sys.argv)
    window_app.setDesktopFileName("rustface-lock")  # taskbar logo on Wayland
    window_app.setWindowIcon(QIcon(str(ROOT / "desktop/icon.png")))
    view = QWebEngineView()
    view.setWindowTitle("RustFace Lock")
    view.resize(860, 720)
    view.load(QUrl(f"http://{server.address}"))
    view.show()
    sys.exit(window_app.exec())
