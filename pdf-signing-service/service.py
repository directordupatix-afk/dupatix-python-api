"""Standalone DEVELOPMENT signing/verification service.
Never expose this server to the internet. Development PKCS#12 is not a production DSC.
"""
import hashlib
import io
import os
import secrets
from pathlib import Path
from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import Response

MAX_BYTES = 10 * 1024 * 1024
app = FastAPI(title="DUPATIX PDF Signing Lab", docs_url=None, redoc_url=None)

def authorize(value):
    expected = os.environ.get("DUPATIX_DEV_API_TOKEN", "")
    if not expected or not value or not value.startswith("Bearer ") or not secrets.compare_digest(value[7:], expected):
        raise HTTPException(401, "Unauthorized")

def read_pdf(upload):
    # Read in bounded chunks to avoid unbounded memory allocation.
    raise NotImplementedError

async def checked_pdf(upload):
    chunks = []
    total = 0
    while True:
        block = await upload.read(65536)
        if not block:
            break
        total += len(block)
        if total > MAX_BYTES:
            raise HTTPException(413, "PDF exceeds 10 MiB")
        chunks.append(block)
    data = b"".join(chunks)
    if not data.startswith(b"%PDF-"):
        raise HTTPException(400, "Invalid PDF header")
    return data

@app.get("/health")
def health():
    return {"status": "online", "mode": "development", "productionReady": False}

@app.post("/sign/dev")
async def sign_dev(pdf: UploadFile = File(...), document_sha256: str = Form(...), authorization: str = Header(default="")):
    authorize(authorization)
    data = await checked_pdf(pdf)
    if not secrets.compare_digest(hashlib.sha256(data).hexdigest(), document_sha256.lower()):
        raise HTTPException(400, "Document SHA-256 mismatch")
    p12 = os.environ.get("DUPATIX_DEV_PKCS12_PATH", "")
    password = os.environ.get("DUPATIX_DEV_PKCS12_PASSWORD", "")
    if not p12 or not Path(p12).is_file() or not password:
        raise HTTPException(503, "Development signing certificate not configured")
    try:
        from pyhanko.sign import signers
        from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
        signer = signers.SimpleSigner.load_pkcs12(p12, passphrase=password.encode())
        if signer is None:
            raise ValueError("Could not load certificate")
        output = io.BytesIO()
        writer = IncrementalPdfFileWriter(io.BytesIO(data))
        metadata = signers.PdfSignatureMetadata(field_name="DupatixDevSignature")
        signers.sign_pdf(writer, metadata, signer=signer, output=output)
        signed = output.getvalue()
        if not signed.startswith(b"%PDF-"):
            raise ValueError("Invalid signed PDF output")
    except Exception:
        raise HTTPException(422, "PDF signing failed; check certificate and PDF")
    return Response(signed, media_type="application/pdf", headers={"Cache-Control": "no-store", "Content-Disposition": "attachment; filename=dupatix-signed-dev.pdf"})

@app.post("/verify")
async def verify(pdf: UploadFile = File(...), authorization: str = Header(default="")):
    authorize(authorization)
    data = await checked_pdf(pdf)
    try:
        from pyhanko.pdf_utils.reader import PdfFileReader
        from pyhanko.sign.validation import validate_pdf_signature
        from pyhanko_certvalidator import ValidationContext
        reader = PdfFileReader(io.BytesIO(data))
        result = []
        for embedded in reader.embedded_signatures:
            status = validate_pdf_signature(embedded, signer_validation_context=ValidationContext(allow_fetching=False))
            result.append({"field": embedded.field_name, "intact": bool(status.intact),
                           "cryptographicallyValid": bool(status.valid),
                           "trusted": bool(status.trusted),
                           "summary": status.summary()})
    except Exception:
        raise HTTPException(422, "PDF signature verification could not be completed")
    return {"signatures": result, "count": len(result),
            "warning": "Trust validation uses default local trust configuration; revocation is not checked online."}
