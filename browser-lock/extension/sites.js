// Sites to lock. Subdomains are included.
const SITES = ["instagram.com", "web.whatsapp.com", "snapchat.com"];
const UNLOCK_MINUTES = 525600;

function isLocked(url) {
  try {
    const { protocol, hostname } = new URL(url);
    return (protocol === "https:" || protocol === "http:") &&
      SITES.some((site) => hostname === site || hostname.endsWith("." + site));
  } catch {
    return false;
  }
}
