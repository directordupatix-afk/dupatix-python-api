"""Provider-neutral contracts for a future isolated PDF signing service.
No real providers are connected; fail closed by design.
"""
from dataclasses import dataclass
from typing import Literal

@dataclass(frozen=True)
class SigningRequest:
    method: Literal["usb", "cloud"]
    certificate_id: str
    document_sha256: str

class SigningNotConfigured(RuntimeError):
    pass

async def sign_pdf(request: SigningRequest, pdf_bytes: bytes) -> bytes:
    raise SigningNotConfigured("No authorized USB or cloud DSC provider is configured")

async def verify_pdf(pdf_bytes: bytes):
    raise SigningNotConfigured("Cryptographic PDF verification service is not configured")
