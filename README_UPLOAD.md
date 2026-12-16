# DUPATIX coordinated Windows DSC replacement patch

Replace exactly these FIVE files in your existing GitHub repository:
- `desktop_bridge/app.py`
- `bridge/token_adapter.py`
- `bridge/pdf_signer.py`
- `desktop_bridge/native_workflow.py`
- `desktop_bridge/verification.py`

Add `tests/test_coordinated.py` to `tests/`. All other files stay unchanged. Do NOT replace `src/`, Gemini, HRMS authentication, eSign or the AI Studio frontend.

What works in code: PKCS#11 discovery adapter, native-only signing coordinator, PDF signing integration, offline cryptographic signature inspection, and guarded localhost diagnostics.

What remains blocked: The localhost API deliberately does not expose browser signing. A secure native pairing/authorization protocol, signed-PDF transport, actual SoftHSM2 or hardware tests, installer and provider compatibility are not yet implemented or verified. Do not call this a fully operational Windows DSC product.

Unit tests: `python -m unittest discover -s tests -p test_coordinated.py -v`. The tests exercise negative/security behavior only; pyHanko and python-pkcs11 runtime signing were not available for end-to-end tests here.
