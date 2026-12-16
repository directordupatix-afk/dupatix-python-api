# DUPATIX USB DSC: bounded document-transfer primitives

Upload `native_host/document_transfer.py` to the existing `native_host/` folder and `tests/test_document_transfer.py` to `tests/`.

This is **not yet wired** to the browser extension or the native host's stdio handler. It provides bounded, ordered, session-scoped, single-use PDF transfer and 192 KiB outgoing chunks. The caller must first implement verified extension/native pairing, native authorization, and a secure chunked message protocol before invoking it. Session keys must be cryptographically random, secret, and established by a trusted local pairing flow. Never accept a session key supplied solely by an untrusted webpage.

It does NOT sign PDFs or prove PDF structural validity. Do not enable SIGN_PDF. Do not deploy to Cloudflare. Run: `python -m unittest discover -s tests -p test_document_transfer.py -v`.
