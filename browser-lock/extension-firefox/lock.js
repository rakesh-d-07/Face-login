const SERVICE = "http://127.0.0.1:47831";
const DARK_BELOW = 70;      // average brightness, 0 to 255
const WHITE_AFTER = 2500;   // ms without a match before the screen turns white
const byId = (id) => document.getElementById(id);
const unlockButton = byId("unlock");
const cancelButton = byId("cancel");
const status = byId("status");
const preview = byId("preview");
const target = new URLSearchParams(location.search).get("url");
const canvas = new OffscreenCanvas(32, 24);
const context = canvas.getContext("2d", { willReadFrequently: true });
let checking = false;
let whiteTimer;

const post = (path, options = {}) => fetch(SERVICE + path, { method: "POST", ...options });

function goWhite() {
  if (!checking || document.body.classList.contains("white")) return;
  document.body.classList.add("white");
  document.documentElement.requestFullscreen().catch(() => {});
}

// Ends the camera view and leaves the white screen.
function stopView() {
  checking = false;
  clearTimeout(whiteTimer);
  preview.hidden = true;
  cancelButton.hidden = true;
  unlockButton.hidden = false;
  document.body.classList.remove("white");
  if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
}

async function unlock() {
  stopView();
  const until = Date.now() + UNLOCK_MINUTES * 60000;
  await browser.storage.session.set({ until });
  browser.alarms.create("relock", { when: until });
  if (target && isLocked(target)) location.replace(target);
}

function brightness(image) {
  context.drawImage(image, 0, 0, 32, 24);
  const data = context.getImageData(0, 0, 32, 24).data;
  let total = 0;
  for (let i = 0; i < data.length; i += 4) total += (data[i] + data[i + 1] + data[i + 2]) / 3;
  return total / (data.length / 4);
}

async function showPreview() {
  let frames = 0;
  while (checking) {
    try {
      const response = await post("/frame");
      if (response.status === 200) {
        const blob = await response.blob();
        const image = await createImageBitmap(blob);
        if (!checking) return;
        const old = preview.src;
        preview.src = URL.createObjectURL(blob);
        preview.hidden = false;
        if (old) URL.revokeObjectURL(old);
        // Skip the first frames while the camera adjusts itself.
        if (++frames > 4 && brightness(image) < DARK_BELOW) goWhite();
      }
    } catch {
      return;
    }
    await new Promise((done) => setTimeout(done, 70));
  }
}

unlockButton.addEventListener("click", async () => {
  checking = true;
  unlockButton.hidden = true;
  cancelButton.hidden = false;
  status.textContent = "Look at the camera and blink once.";
  whiteTimer = setTimeout(goWhite, WHITE_AFTER);
  showPreview();
  try {
    const reply = await (await post("/auth")).json();
    if (reply.ok === true) return unlock();
    status.textContent = "Not unlocked. Try again or use your PIN.";
  } catch (error) {
    status.textContent = "Cannot reach RustFace: " + error.message;
  }
  stopView();
});

cancelButton.addEventListener("click", () => {
  stopView();
  post("/cancel").catch(() => {});
});

// Pressing Esc on the white screen cancels too.
document.addEventListener("fullscreenchange", () => {
  if (!document.fullscreenElement && checking) cancelButton.click();
});

byId("pinform").addEventListener("submit", async (event) => {
  event.preventDefault();
  const pin = byId("pin").value;
  byId("pin").value = "";
  if (!pin) return;
  try {
    const reply = await (await post("/pin", { body: pin })).json();
    if (reply.ok !== true) {
      status.textContent = reply.message;
      return;
    }
    if (checking) await post("/cancel");
    await unlock();
  } catch (error) {
    status.textContent = "Cannot reach RustFace: " + error.message;
  }
});

// Closing or leaving the page frees the camera.
addEventListener("pagehide", () => {
  if (checking) post("/cancel", { keepalive: true });
});
