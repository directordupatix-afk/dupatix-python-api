"""Metadata validation only. A digest is not a substitute for PDF bytes."""
import re

_SHA256 = re.compile(r"[0-9a-fA-F]{64}\Z")

def validate_sign_metadata(body):
    method = body.get("method")
    if method not in ("usb", "cloud"):
        return ("INVALID_DSC_METHOD", "Select USB or Cloud DSC signing", 400)
    digest = body.get("documentSha256")
    if digest is not None and (not isinstance(digest, str) or not _SHA256.fullmatch(digest)):
        return ("INVALID_DOCUMENT_HASH", "Document SHA-256 must be 64 hexadecimal characters", 400)
    cert = body.get("certificateId")
    if cert is not None and (not isinstance(cert, str) or len(cert) > 256):
        return ("INVALID_CERTIFICATE", "Invalid certificate identifier", 400)
    return None
