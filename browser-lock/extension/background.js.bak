importScripts("sites.js");

async function guard(tabId, url) {
  if (!url || !isLocked(url)) return;
  const { until = 0 } = await chrome.storage.session.get("until");
  if (Date.now() < until) return;
  const page = chrome.runtime.getURL("lock.html") + "?url=" + encodeURIComponent(url);
  await chrome.tabs.update(tabId, { url: page });
}

async function guardAll() {
  for (const tab of await chrome.tabs.query({})) await guard(tab.id, tab.url);
}

chrome.tabs.onUpdated.addListener((tabId, change, tab) => {
  if (change.url || change.status === "loading") guard(tabId, change.url || tab.url);
});
chrome.tabs.onActivated.addListener(async ({ tabId }) => {
  const tab = await chrome.tabs.get(tabId);
  guard(tabId, tab.url);
});
chrome.alarms.onAlarm.addListener(guardAll);
chrome.runtime.onStartup.addListener(guardAll);
chrome.runtime.onInstalled.addListener(guardAll);
