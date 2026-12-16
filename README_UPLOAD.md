# DUPATIX USB DSC Phase 9 integration package

Upload `desktop_bridge/integration.py` and `desktop_bridge/verification.py` into your existing `desktop_bridge/` folder, and `tests/test_phase9.py` into `tests/`.

No existing files are replaced. No changes to Cloudflare `src/`, Gemini, HRMS, eSign or frontend. Do NOT deploy this code to Cloudflare.

The integration calls your previously uploaded `bridge/token_adapter.py`, `bridge/pdf_signer.py`, `desktop_bridge/native_workflow.py` and approval/UI modules. Verification inspects signatures using pyHanko, but production trust policy and revocation are NOT configured.

This is **native-only integration code**, not end-to-end browser signing. The desktop HTTP bridge intentionally still has NO browser-accessible signing route. Native UI pairing and approval remain unconnected to an authenticated browser transport. No real SoftHSM2 or hardware cryptographic signing has been run here; only mock/negative tests pass.

Before declaring Phase 9 complete: install pyHanko and python-pkcs11 in an isolated development environment; create a SoftHSM2 test token and certificate; perform real sign + verify tests; design authenticated browser-to-local transport with origin/PNA/CSRF defenses and native consent; review PKCS#11 signer compatibility; build secure signed-PDF handoff. Never send a token PIN to the website or Cloudflare.

Run `python -m unittest discover -s tests -p test_phase9.py -v` from repository root (with the previous modules installed).
