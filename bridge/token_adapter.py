"""PKCS#11 certificate discovery with stable certificate identifiers."""
import hashlib
from cryptography import x509
from cryptography.hazmat.primitives import hashes

class TokenUnavailable(RuntimeError): pass

class TokenAdapter:
    def __init__(self, library_path=None, token_label=None):
        self.library_path = library_path
        self.token_label = token_label

    def list_certificates(self):
        if not self.library_path:
            raise TokenUnavailable('PKCS#11 library not configured')
        try:
            import pkcs11
            from pkcs11 import Attribute, ObjectClass
            library = pkcs11.lib(self.library_path)
            token = library.get_token(token_label=self.token_label) if self.token_label else library.get_token()
            found = []
            with token.open(rw=False) as session:
                for obj in session.get_objects({Attribute.CLASS: ObjectClass.CERTIFICATE}):
                    der = bytes(obj[Attribute.VALUE])
                    cert = x509.load_der_x509_certificate(der)
                    found.append({
                        'id': cert.fingerprint(hashes.SHA256()).hex(),
                        'subject': cert.subject.rfc4514_string(),
                        'issuer': cert.issuer.rfc4514_string(),
                        'serialNumber': format(cert.serial_number,'X'),
                        'validFrom': cert.not_valid_before_utc.isoformat(),
                        'validTo': cert.not_valid_after_utc.isoformat(),
                        'provider': 'usb', 'method': 'usb',
                        'tokenLabel': self.token_label or '',
                        'keyUsage': 'digitalSignature',
                        'thumbprint': cert.fingerprint(hashes.SHA256()).hex(),
                    })
            return found
        except Exception as exc:
            raise TokenUnavailable('Token discovery failed; check vendor middleware and USB device') from exc
