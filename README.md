# DUPATIX Chrome/Edge Native Messaging prototype

This is a **fail-closed protocol prototype**, not a working USB signing extension. No signing or certificate discovery is enabled. It intentionally reports unauthenticated/disconnected. No user should install this as a production extension.

- `extension/`: Chrome/Edge Manifest V3 content script and service worker.
- `native_host/`: stdio framed Python native host and manifest template.
- `tests/`: protocol unit tests.

## Repository placement
Upload `extension/` and `native_host/` at the **repository root** (separate from `src/`), and `test_host.py` into `tests/`. Do not deploy to Cloudflare Workers.

## Important limitations
- This package does not provide an installer, register a host, or bundle Python for users.
- Native host manifest requires an installed executable path and real extension ID; Chrome and Edge host registration differs by OS.
- Chrome native messaging replies have a 1 MiB limit. Do NOT send full PDFs back in one message. Implement bounded, authenticated chunk transfer before signing.
- `window.postMessage` request IDs and nonces alone do NOT authenticate a page or native host. An actual trusted pairing protocol, document-bound native approval, native PIN UI, extension identity checks, and replay protection must be integrated before enabling SIGN_PDF.
- Corporate environments may block extensions or native hosts; do not bypass policies. Cloud DSC remains the no-install option.

## Test
`python -m unittest discover -s tests -p test_host.py -v`
