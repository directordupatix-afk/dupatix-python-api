const HOST = 'com.dupatix.usb_dsc';
const CHANNEL = 'dupatix.hrms.usb_dsc.v1';
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (!sender.tab || !sender.tab.url || !sender.tab.url.startsWith('https://www.dupatix.com/')) return false;
  if (!message || message.kind !== 'DUPATIX_REQUEST') return false;
  const req = message.request;
  if (!req || req.channel !== CHANNEL || req.origin !== 'https://www.dupatix.com' ||
      !['HANDSHAKE','LIST_CERTIFICATES'].includes(req.action)) return false;
  chrome.runtime.sendNativeMessage(HOST, req, (result) => {
    if (chrome.runtime.lastError || !result || result.requestId !== req.requestId || result.sessionNonce !== req.sessionNonce) {
      sendResponse({channel:CHANNEL,direction:'extension_to_page',kind:'RESPONSE',requestId:req.requestId,
        sessionNonce:req.sessionNonce,ok:false,authenticated:false,status:'disconnected',
        error:{code:'NATIVE_HOST_UNAVAILABLE',message:'Native host is unavailable or response invalid.'}});
      return;
    }
    // Never trust native host 'authenticated' until desktop pairing is implemented.
    sendResponse({...result,authenticated:false,status:'disconnected'});
  });
  return true;
});
