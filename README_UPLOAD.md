# DUPATIX USB DSC integration package

**Upload only these replacement files to the existing `bridge/` folder:**
- `bridge/token_adapter.py` (replaces previous placeholder)
- `bridge/security.py` (replaces existing file with compatible primitives)
- `bridge/certificate_manager.py` (new)
- `bridge/pdf_signer.py` (new)

Upload `tests/test_signing.py` to `tests/` and `requirements-usb.txt` to the repository root.
Do not upload files into Cloudflare `src/`. Do not deploy this package to Cloudflare Workers.

## What is implemented
- Read-only PKCS#11 X.509 certificate enumeration, with metadata
- Hardware-backed PDF signing integration using pyHanko's PKCS11Signer
- Fail-closed input validation and local-only PIN parameter
- Unit tests for negative/security cases

## Not yet implemented or verified
- The `python-pkcs11` and `pyHanko` packages were NOT available in the build environment, so real PKCS#11 signing has NOT been executed or verified. API compatibility must be checked against installed versions.
- No native desktop app, local HTTP bridge, secure pairing, explicit consent screen, OS installer, certificate trust validation or real SoftHSM2 integration is included.
- No production USB DSC signing is enabled. Real device and middleware compatibility remains untested.
- A certificate's public metadata alone does not prove trust or valid key usage.

## Local/cloud development
This is a native bridge module, not a public cloud service. Use a dedicated isolated development environment with SoftHSM2 and test certificates. Never put a real token PIN, private key, or development credentials into GitHub, browser JS, or Cloudflare. A native app must collect PIN locally and require user approval for each document.

Run basic unit tests from repository root: `python -m unittest discover -s tests -p test_signing.py -v`.
