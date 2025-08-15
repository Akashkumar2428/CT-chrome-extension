// background.js (MV3 service worker - simplified example)
const BACKEND = "http://127.0.0.1:8000";
const HEARTBEAT_SEC = 5;
const IDLE_TIMEOUT = 60;
let currentDomain = null;
let lastActiveTs = Date.now()/1000;
let isWindowFocused = true;

function domainFromUrl(url) {
  try { return new URL(url).hostname.replace(/^www\./,''); } catch { return null; }
}

async function saveLocalBlock(block) {
  const {queue=[]} = await chrome.storage.local.get(["queue"]);
  queue.push(block);
  await chrome.storage.local.set({queue});
}

async function flushQueue() {
  const {queue=[]} = await chrome.storage.local.get(["queue"]);
  if (queue.length === 0) return;
  try {
    const res = await fetch(`${BACKEND}/api/heartbeat`, {
      method: "POST",
      headers: {"Content-Type":"application/json"},
      body: JSON.stringify({events: queue})
    });
    if (res.ok) await chrome.storage.local.set({queue: []});
  } catch(e) { /* keep queue for next attempt */ }
}

async function tick() {
  const now = Date.now()/1000;
  if (!isWindowFocused || !currentDomain) { lastActiveTs = now; return; }
  const elapsed = now - lastActiveTs;
  if (elapsed >= HEARTBEAT_SEC && elapsed < IDLE_TIMEOUT) {
    await saveLocalBlock({domain: currentDomain, started_at: Math.round(now - elapsed), duration_sec: Math.round(elapsed)});
    lastActiveTs = now;
  }
}

chrome.tabs.onActivated.addListener(async ({tabId}) => {
  try {
    const tab = await chrome.tabs.get(tabId);
    currentDomain = domainFromUrl(tab.url);
    lastActiveTs = Date.now()/1000;
  } catch(e) {}
});

chrome.tabs.onUpdated.addListener((_id, changeInfo, tab) => {
  if (tab.active && changeInfo.url) {
    currentDomain = domainFromUrl(changeInfo.url);
    lastActiveTs = Date.now()/1000;
  }
});

chrome.windows.onFocusChanged.addListener(winId => {
  isWindowFocused = winId !== chrome.windows.WINDOW_ID_NONE;
  lastActiveTs = Date.now()/1000;
});

chrome.idle.onStateChanged.addListener(state => {
  if (state !== "active") lastActiveTs = Date.now()/1000 + IDLE_TIMEOUT;
});

setInterval(tick, 1000);
setInterval(flushQueue, 15000);

chrome.runtime.onMessage.addListener((msg,_sender,sendResponse) => {
  if (msg.type === "getQuickStats") {
    chrome.storage.local.get(["queue"]).then(({queue=[]}) => {
      const total = queue.reduce((acc,e)=> acc + (e.duration_sec||0), 0);
      sendResponse({pendingSec: Math.round(total), currentDomain});
    });
    return true;
  }
});
