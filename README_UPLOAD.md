# DUPATIX USB DSC Desktop Bridge: Phase 6

Upload the **entire `desktop_bridge/` folder** and `tests/test_desktop_bridge.py` into the repository root, plus `requirements-desktop.txt` at the root. Do not overwrite the existing `bridge/` package or any Cloudflare `src/` files.

This is a loopback-only **diagnostic scaffold**, NOT an installable desktop app and NOT a working signing bridge. The `/health` and `/capabilities` endpoints deliberately report signing disabled. No certificate or PIN data is exposed and no signing endpoint exists.

Run locally in an isolated development environment with Python 3.12+:
1. Install requirements: `python -m pip install -r requirements-desktop.txt`
2. Run: `python -m desktop_bridge.run`
3. Check: `http://127.0.0.1:8765/health`
4. Tests: `python -m unittest discover -s tests -p test_desktop_bridge.py -v`

## Remaining before real USB signing
- Native desktop GUI with explicit per-document approval and local PIN entry
- Secure browser pairing with challenge/response, short-lived scoped tokens, CSRF protections and request binding to PDF hash
- Browser Private Network Access compatibility and origin restrictions across Windows/macOS/Linux
- PKCS#11 discovery and pyHanko signing integration with real test token or SoftHSM2
- Signed-PDF verification, download and audit events
- OS-specific signed installers and auto-update security

**Never expose this loopback service on a public interface.** Do not deploy it to Cloudflare or Cloud Run. It does not alter the working chatbot, HRMS or eSign modules.
