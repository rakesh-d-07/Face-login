// Sites to lock. Subdomains are included.
const SITES = ["instagram.com", "web.whatsapp.com", "snapchat.com"];

function isLocked(url) {
  try {
    const { protocol, hostname } = new URL(url);
    return (protocol === "https:" || protocol === "http:") &&
      SITES.some((site) => hostname === site || hostname.endsWith("." + site));
  } catch {
    return false;
  }
}

// Which locked site an address belongs to, or undefined.
function siteOf(url) {
  if (!isLocked(url)) return undefined;
  const { hostname } = new URL(url);
  return SITES.find((s) => hostname === s || hostname.endsWith("." + s));
}
