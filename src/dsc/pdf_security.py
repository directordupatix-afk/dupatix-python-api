"""Pure PDF input validation for a future authorized signing service.
This module DOES NOT sign, verify signatures, or store documents.
"""
import hashlib
import re

MAX_PDF_BYTES = 10 * 1024 * 1024
_SHA256 = re.compile(r"[0-9a-fA-F]{64}\Z")

class PdfValidationError(ValueError):
    pass

def validate_pdf_bytes(data, expected_sha256=None):
    if not isinstance(data, bytes):
        raise PdfValidationError("PDF must be bytes")
    if not data:
        raise PdfValidationError("PDF is empty")
    if len(data) > MAX_PDF_BYTES:
        raise PdfValidationError("PDF exceeds 10 MiB")
    if not data.startswith(b"%PDF-"):
        raise PdfValidationError("PDF header is invalid")
    if expected_sha256 is not None:
        if not isinstance(expected_sha256, str) or not _SHA256.fullmatch(expected_sha256):
            raise PdfValidationError("Invalid SHA-256 digest")
    actual = hashlib.sha256(data).hexdigest()
    if expected_sha256 is not None and actual != expected_sha256.lower():
        raise PdfValidationError("PDF digest mismatch")
    return {"sha256": actual, "sizeBytes": len(data)}

# Note: Header and digest checks are NOT complete PDF structural validation.
# The dedicated signing service must use a PDF parser, reject malicious or
# encrypted documents as required, and enforce resource/time limits.
