# DUPATIX Native Messaging host integration patch

Upload/replace:
- `native_host/host.py` (replace existing)
- `extension/background.js` (replace existing)
- `tests/test_host_integration.py` (new)

Keep the existing `native_host/request_policy.py` and `native_host/auth_session.py` untouched. No frontend or Cloudflare changes. No deployment to Cloudflare.

This connects the native host request handler to the existing strict request policy, and aligns the extension service worker with that handler. All responses remain **unauthenticated and disconnected**. SIGN_PDF is deliberately blocked. The previously uploaded pairing/session and document-transfer modules are **not yet connected**. This is a protocol integration checkpoint, not end-to-end signing.

IMPORTANT: Chrome Native Messaging `sendNativeMessage` launches a new host process per message, so in-memory pairing sessions do not persist between requests. Actual pairing and chunk transfer require a long-lived `connectNative` port and trusted native application session lifecycle. Browser-provided nonces do not authenticate the native host. Never claim signing is ready until a secure native consent flow and real cryptographic tests pass.

Test: `python -m unittest discover -s tests -p test_host_integration.py -v`.
