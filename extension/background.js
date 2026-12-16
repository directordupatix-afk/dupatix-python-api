// DUPATIX Native Messaging fail-closed connector.
// This is an extension service worker, not browser page JavaScript.
const HOST = 'com.dupatix.usb_dsc';
const CHANNEL = 'dupatix.hrms.usb_dsc.v1';
const ORIGIN = 'https://www.dupatix.com';
const ACTIONS = new Set(['HANDSHAKE', 'LIST_CERTIFICATES']);
function rejected(req, code, message) {
  return {channel: CHANNEL, direction: 'extension_to_page', kind: 'RESPONSE',
    requestId: req.requestId, sessionNonce: req.sessionNonce,
    ok: false, authenticated: false, status: 'disconnected',
    error: {code, message}};
}
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (!sender.tab || !sender.tab.url) return false;
  let url;
  try { url = new URL(sender.tab.url); } catch { return false; }
  if (url.origin !== ORIGIN || message?.kind !== 'DUPATIX_REQUEST') return false;
  const req = message.request;
  if (!req || req.channel !== CHANNEL || req.direction !== 'page_to_extension' ||
      req.origin !== ORIGIN || !ACTIONS.has(req.action) ||
      typeof req.requestId !== 'string' || !/^[A-Za-z0-9_-]{8,128}$/.test(req.requestId) ||
      typeof req.sessionNonce !== 'string' || !/^[A-Za-z0-9_-]{8,128}$/.test(req.sessionNonce)) return false;
  // SIGN_PDF intentionally not forwarded. Native approval and chunk transfer are not wired.
  chrome.runtime.sendNativeMessage(HOST, req, (reply) => {
    if (chrome.runtime.lastError || !reply || reply.channel !== CHANNEL ||
        reply.direction !== 'extension_to_page' ||
        reply.requestId !== req.requestId || reply.sessionNonce !== req.sessionNonce) {
      sendResponse(rejected(req, 'HOST_UNAVAILABLE', 'Native host unavailable or response invalid.'));
      return;
    }
    // Never claim authenticated based on an unpaired native host response.
    sendResponse({...reply, ok: false, authenticated: false, status: 'disconnected'});
  });
  return true;
});
