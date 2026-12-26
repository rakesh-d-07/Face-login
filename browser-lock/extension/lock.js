const button = document.getElementById("unlock");
const status = document.getElementById("status");
const target = new URLSearchParams(location.search).get("url");

button.addEventListener("click", async () => {
  button.disabled = true;
  status.textContent = "Checking... look at the camera and blink.";
  try {
    const response = await fetch("http://127.0.0.1:47831/auth", { method: "POST" });
    const reply = await response.json();
    if (reply && reply.ok === true) {
      const until = Date.now() + UNLOCK_MINUTES * 60000;
      await chrome.storage.session.set({ until });
      chrome.alarms.create("relock", { when: until });
      if (target && isLocked(target)) location.replace(target);
      return;
    }
    status.textContent = "Not unlocked. Try again.";
  } catch (error) {
    status.textContent = "Cannot reach RustFace: " + error.message;
  }
  button.disabled = false;
});
