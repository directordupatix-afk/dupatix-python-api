# DUPATIX USB DSC persistent Native Messaging transport

Replace `extension/background.js` and `native_host/host.py` with the two files in this package. Add `tests/test_persistent_host.py` to `tests/`.

The extension now uses `chrome.runtime.connectNative()` and the host processes multiple length-prefixed stdio messages in one process. This addresses the process-lifetime limitation of `sendNativeMessage`.

**Not complete:** Existing `auth_session.py`, native approval, and `document_transfer.py` are NOT wired into this transport. SIGN_PDF is blocked, pairing is not active, and all responses remain unauthenticated/disconnected. The frontend therefore must keep signing disabled. No real token tests or native installers have been performed. This is a transport integration checkpoint only.

Do not deploy to Cloudflare. Do not install as a production connector. To test the Python host protocol: `python -m unittest discover -s tests -p test_persistent_host.py -v`. Browser/native integration must also be tested on a machine with the registered host and extension.
