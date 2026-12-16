"""Public X.509 metadata only; private keys never leave the token."""
from datetime import timezone
from cryptography import x509
from cryptography.hazmat.primitives import serialization

def certificate_info(der_bytes, identifier):
    cert = x509.load_der_x509_certificate(der_bytes)
    return {
        "id": identifier,
        "subject": cert.subject.rfc4514_string(),
        "issuer": cert.issuer.rfc4514_string(),
        "serialNumber": format(cert.serial_number, "X"),
        "validFrom": cert.not_valid_before_utc.isoformat(),
        "validTo": cert.not_valid_after_utc.isoformat(),
        "provider": "usb",
        "method": "usb",
        "fingerprintSha256": cert.fingerprint(__import__("cryptography.hazmat.primitives.hashes", fromlist=["SHA256"]).SHA256()).hex(),
    }
