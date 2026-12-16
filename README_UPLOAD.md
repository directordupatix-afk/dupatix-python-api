# DUPATIX Native Messaging: authenticated-session primitives

Upload the two new files to `native_host/` and `test_auth_session.py` to `tests/`.
No existing files need replacement. No frontend changes or Cloudflare deployment.

This adds native-approved, single-use pairing codes, 10-minute session tokens, request replay detection, and strict action/origin validation. Six negative/contract unit tests are included.

**Important:** These are security primitives only. They are NOT yet wired into `native_host/host.py` or the browser extension. A native UI must display and approve pairing; an extension identity and trusted native-host installation must be validated. A webpage-provided code or nonce alone does not authenticate a host. The request policy intentionally blocks SIGN_PDF. Real PDF signing, chunked transport integration and installers remain pending.

Run: `python -m unittest discover -s tests -p test_auth_session.py -v`.
