// Persistent native host connection; all privileged actions remain disabled.
const HOST = 'com.dupatix.usb_dsc';
const CHANNEL = 'dupatix.hrms.usb_dsc.v1';
const ORIGIN = 'https://www.dupatix.com';
const ALLOWED = new Set(['HANDSHAKE', 'LIST_CERTIFICATES']);
const pending = new Map();
let port = null;
let sequence = 0;
function fail(req, code, message) {
  return {channel: CHANNEL, direction:'extension_to_page', kind:'RESPONSE',
    requestId:req.requestId, sessionNonce:req.sessionNonce,
    ok:false, authenticated:false, status:'disconnected', error:{code,message}};
}
function closeAll(code) {
  for (const item of pending.values()) {
    clearTimeout(item.timer);
    item.respond(fail(item.req, code, 'Native host disconnected or timed out.'));
  }
  pending.clear(); port = null;
}
function getPort() {
  if (port) return port;
  const p = chrome.runtime.connectNative(HOST);
  port = p;
  p.onMessage.addListener((message) => {
    if (!message || message.channel !== CHANNEL || message.direction !== 'extension_to_page') return;
    const key = message.requestId;
    const item = pending.get(key);
    if (!item || item.req.sessionNonce !== message.sessionNonce) return;
    pending.delete(key); clearTimeout(item.timer);
    item.respond({...message, ok:false, authenticated:false, status:'disconnected'});
  });
  p.onDisconnect.addListener(() => { if (port === p) closeAll('HOST_DISCONNECTED'); });
  return p;
}
chrome.runtime.onMessage.addListener((message, sender, respond) => {
  let url;
  try { url = new URL(sender.tab?.url || ''); } catch { return false; }
  const req = message?.request;
  if (url.origin !== ORIGIN || message?.kind !== 'DUPATIX_REQUEST' ||
      req?.channel !== CHANNEL || req?.direction !== 'page_to_extension' ||
      req?.origin !== ORIGIN || !ALLOWED.has(req?.action) ||
      !/^[A-Za-z0-9_-]{8,128}$/.test(req?.requestId || '') ||
      !/^[A-Za-z0-9_-]{8,128}$/.test(req?.sessionNonce || '')) return false;
  if (pending.has(req.requestId) || pending.size >= 8) {
    respond(fail(req, 'BUSY', 'Duplicate or excessive requests.')); return false;
  }
  try {
    const p = getPort();
    const timer = setTimeout(() => {
      const item = pending.get(req.requestId);
      if (item) { pending.delete(req.requestId); item.respond(fail(req, 'TIMEOUT', 'Native host timed out.')); }
    }, req.action === 'HANDSHAKE' ? 3000 : 7000);
    pending.set(req.requestId, {req, respond, timer});
    p.postMessage(req);
  } catch {
    pending.delete(req.requestId);
    respond(fail(req, 'HOST_UNAVAILABLE', 'Native host unavailable.'));
  }
  return true;
});
