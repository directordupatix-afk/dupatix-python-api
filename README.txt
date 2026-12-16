DUPATIX DSC Phase 3: PDF security foundation (additive, safe)

Upload src/dsc/pdf_security.py and src/dsc/signing_contract.py into the existing GitHub src/dsc/ folder.
Optional: upload tests/test_pdf_security.py into a tests/ folder.

No existing files need replacement. No entry.py, hrms/routes.py, frontend, Gemini, or HRMS auth changes.
No dependency installation or new environment secrets.
This is validation and provider contract scaffolding ONLY. It does not add an upload API, persistent storage, cryptographic signing or signature verification. Existing endpoints continue to return DSC_NOT_CONFIGURED.

Next architectural dependency: an isolated signing/verification service that accepts real PDF bytes over authenticated transport. USB token signing requires a local PKCS#11 bridge, while cloud signing requires an authorized remote provider. Never send token PINs/private keys to Cloudflare.
