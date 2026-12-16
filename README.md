# DUPATIX USB DSC bridge starter (Windows, macOS, Linux)

This is a **separate local desktop component**, NOT Cloudflare Worker code. Keep this folder in its own repository or in a top-level `usb-dsc-bridge/` folder, **not** inside `src/` of `dupatix-python-api`.

## Included
- Platform detection for Windows, macOS and Linux
- Validation of a configured vendor PKCS#11 library path
- Strict allowed-origin and ephemeral session primitives
- Explicit fail-closed token adapter contracts
- Unit tests

## Test
`python -m unittest discover -s tests -v`

## Run diagnostic
`python -m bridge.cli`

Optionally set `DUPATIX_PKCS11_LIBRARY` to the installed vendor middleware library path. Do not set a token PIN as an environment variable. The diagnostic does not load the library or detect real tokens.

## Before any real signing
Implement a native desktop app/service with explicit user approval, pairing, per-request consent, strict loopback binding, CSRF/origin protections, short-lived scoped authorization, request-size limits, and a reviewed PKCS#11 + pyHanko implementation. Protect PIN entry within the native app and do not expose PINs or keys to browser JavaScript or Cloudflare. Browser-to-localhost restrictions vary by browser and OS. Cloud signing needs a separate authorized provider adapter. No live signing or verification is enabled by this starter.
