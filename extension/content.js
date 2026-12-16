// Strict origin, action, and payload boundaries. No secret material is handled here.
(() => {
  if (location.origin !== 'https://www.dupatix.com') return;
  const CHANNEL = 'dupatix.hrms.usb_dsc.v1';
  const allowed = new Set(['HANDSHAKE', 'LIST_CERTIFICATES', 'SIGN_PDF']);
  window.addEventListener('message', (event) => {
    if (event.source !== window || event.origin !== location.origin) return;
    const m = event.data;
    if (!m || m.channel !== CHANNEL || m.direction !== 'page_to_extension' || !allowed.has(m.action)) return;
    if (typeof m.requestId !== 'string' || m.requestId.length > 128 ||
        typeof m.sessionNonce !== 'string' || m.sessionNonce.length > 128) return;
    if (m.origin !== location.origin) return;
    // Signing is explicitly unavailable until native pairing and chunked transport are implemented.
    if (m.action === 'SIGN_PDF') {
      window.postMessage({channel:CHANNEL,direction:'extension_to_page',kind:'RESPONSE',
        requestId:m.requestId,sessionNonce:m.sessionNonce,ok:false,authenticated:false,
        status:'disconnected',error:{code:'SIGNING_NOT_READY',message:'Secure native signing transport is not ready.'}}, location.origin);
      return;
    }
    chrome.runtime.sendMessage({kind:'DUPATIX_REQUEST',request:m}, (reply) => {
      const response = reply && typeof reply === 'object' ? reply : {
        channel:CHANNEL,direction:'extension_to_page',kind:'RESPONSE',requestId:m.requestId,
        sessionNonce:m.sessionNonce,ok:false,authenticated:false,status:'disconnected',
        error:{code:'HOST_UNAVAILABLE',message:'DUPATIX native host unavailable.'}};
      window.postMessage(response, location.origin);
    });
  });
})();
