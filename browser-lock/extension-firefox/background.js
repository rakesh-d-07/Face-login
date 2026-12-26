
async function guard(tabId, url) {
  if (!url || !isLocked(url)) return;
  const { until = 0 } = await browser.storage.session.get("until");
  if (Date.now() < until) return;
  const page = browser.runtime.getURL("lock.html") + "?url=" + encodeURIComponent(url);
  await browser.tabs.update(tabId, { url: page });
}

async function guardAll() {
  for (const tab of await browser.tabs.query({})) await guard(tab.id, tab.url);
}

browser.tabs.onUpdated.addListener((tabId, change, tab) => {
  if (change.url || change.status === "loading") guard(tabId, change.url || tab.url);
});
browser.tabs.onActivated.addListener(async ({ tabId }) => {
  const tab = await browser.tabs.get(tabId);
  guard(tabId, tab.url);
});
browser.alarms.onAlarm.addListener(guardAll);
browser.runtime.onStartup.addListener(guardAll);
browser.runtime.onInstalled.addListener(guardAll);
