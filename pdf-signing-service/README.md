# DUPATIX standalone PDF signing lab

This is an isolated **development** service for PDF signing with a local PKCS#12 test certificate and PDF signature inspection. It is not a USB PKCS#11 bridge, not a cloud provider adapter, and not production-ready.

## Setup (Python 3.12+)

Create a virtual environment and install `requirements.txt`. Set:
- `DUPATIX_DEV_API_TOKEN`: long random bearer token
- `DUPATIX_DEV_PKCS12_PATH`: absolute path to a development-only .p12 file
- `DUPATIX_DEV_PKCS12_PASSWORD`: password for that development-only file

Generate a self-signed test certificate using OpenSSL (do NOT use it for legally trusted signing):

```
openssl req -x509 -newkey rsa:3072 -keyout dev.key -out dev.crt -days 7 -nodes -subj "/CN=DUPATIX Development Only"
openssl pkcs12 -export -out dev.p12 -inkey dev.key -in dev.crt
```

Store `dev.key`, `dev.crt`, and `dev.p12` **outside GitHub**. Delete unencrypted `dev.key` after exporting the .p12. Use a dedicated test machine.

Start on loopback ONLY:
`uvicorn service:app --host 127.0.0.1 --port 8766`

For a PDF named `sample.pdf`, compute SHA-256, then submit multipart `pdf` and `document_sha256` with `Authorization: Bearer <token>` to `/sign/dev`. `/verify` accepts multipart `pdf` and the same Authorization header.

Do not connect this service to the public DUPATIX website or Cloudflare yet. It has no browser pairing, CORS, per-document consent, secure storage, rate limiting, provider authentication, trusted certificate policy, or revocation checks. The self-signed certificate is untrusted by design. Integrate USB PKCS#11 and a contracted cloud DSC provider only after those safeguards and real provider requirements are implemented.

Tests: `python -m unittest test_service -v`.
