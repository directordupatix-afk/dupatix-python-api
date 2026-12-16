# DUPATIX Windows USB DSC: consolidated source code

This is **one complete source package of the code prepared so far**, not a tested, fully operational USB DSC product. It is not a production release or a ready-to-install Windows application.

## Contents
- `bridge/`: PKCS#11 discovery, certificate metadata and pyHanko PDF signing adapters.
- `desktop_bridge/`: native approval, PIN prompt, pairing and signing workflow components.
- `extension/`: Chrome/Edge MV3 extension prototype.
- `native_host/`: persistent Native Messaging host, session security and bounded PDF transfer.
- `tests/`: unit tests from earlier development phases.
- `windows/`: Windows build dependencies, PyInstaller development build script and native host manifest template.

## Windows build (development only)
Windows 10/11, Python 3.12, PowerShell and the token vendor's PKCS#11 middleware are required on the **developer/build machine**. The build script uses PyInstaller to create a native-host executable. It does not create an installer or register the extension/host. End users should eventually receive a signed installer that bundles the runtime.

## Critical gaps before operation
1. The host's `SIGN_PDF` action is deliberately blocked. Authentication and chunked transfer modules are not yet connected to its message dispatcher.
2. Native user approval, certificate selection and PIN prompt are not integrated into an end-to-end browser flow.
3. The frontend's single-message base64 PDF protocol must be revised to support authenticated chunk transfer. Use Google AI Studio for frontend changes.
4. pyHanko/python-pkcs11 versions and real PKCS#11 PDF signing have not been validated against SoftHSM2 or a physical token.
5. Cryptographic signature trust, revocation, PDF integrity, Windows installer registration, code signing and enterprise deployment remain to be completed.

## Safety
Do not publish this as working DSC software, expose the native host to the network, store token PINs in the browser, or deploy the desktop code into Cloudflare Worker `src/`. Preserve existing chatbot/HRMS/eSign code. Do not commit test private keys, API secrets, PINs or real certificates.

## Validation performed
Python syntax compilation of included Python files. This does not demonstrate real signing or a working Windows executable.
