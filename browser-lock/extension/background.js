importScripts("sites.js");

const LOCK_PAGE = chrome.runtime.getURL("lock.html");
const lockUrl = (url) => LOCK_PAGE + "?url=" + encodeURIComponent(url);

// Run one job at a time so two tab events cannot overwrite each other.
let queue = Promise.resolve();
const run = (job) => (queue = queue.then(job).catch(console.error));

// The address a tab is on, or (on the lock page) is waiting to open.
function addressOf(tab) {
  const url = tab.pendingUrl || tab.url || "";
  return url.startsWith(LOCK_PAGE) ? new URL(url).searchParams.get("url") || "" : url;
}

async function getUnlocked() {
  const { unlocked = [] } = await chrome.storage.session.get("unlocked");
  return unlocked;
}

// Lock every site that no longer has a tab.
async function prune() {
  const unlocked = await getUnlocked();
  const open = (await chrome.tabs.query({})).map((tab) => siteOf(addressOf(tab)));
  await chrome.storage.session.set({ unlocked: unlocked.filter((s) => open.includes(s)) });
}

async function guard(tabId, url) {
  const site = url && siteOf(url);
  if (!site || (await getUnlocked()).includes(site)) return;
  await chrome.tabs.update(tabId, { url: lockUrl(url) });
}

async function unlockSite(url, fromTab) {
  const site = siteOf(url);
  if (!site) return;
  await chrome.storage.session.set({ unlocked: [...new Set([...(await getUnlocked()), site])] });
  // Other tabs waiting on the lock page for this site open too.
  for (const tab of await chrome.tabs.query({})) {
    if (tab.id !== fromTab && (tab.url || "").startsWith(LOCK_PAGE) && siteOf(addressOf(tab)) === site) {
      await chrome.tabs.update(tab.id, { url: addressOf(tab) });
    }
  }
}

chrome.runtime.onMessage.addListener((message, sender, reply) => {
  if (message.type !== "unlock" || !(sender.url || "").startsWith(LOCK_PAGE)) return false;
  run(() => unlockSite(message.url, sender.tab?.id)).then(() => reply(true));
  return true;
});

chrome.tabs.onUpdated.addListener((tabId, change, tab) => {
  if (!change.url && change.status !== "loading") return;
  run(async () => {
    await prune();
    await guard(tabId, change.url || tab.url);
  });
});
chrome.tabs.onRemoved.addListener(() => run(prune));
chrome.tabs.onReplaced.addListener(() => run(prune));
chrome.tabs.onActivated.addListener(({ tabId }) =>
  run(async () => guard(tabId, (await chrome.tabs.get(tabId)).url)));

async function guardAll() {
  await prune();
  for (const tab of await chrome.tabs.query({})) await guard(tab.id, tab.url);
}
chrome.runtime.onStartup.addListener(() => run(guardAll));
chrome.runtime.onInstalled.addListener(() => run(guardAll));
