"""Read-only PKCS#11 discovery. No PIN is read from browser or environment."""
from .certificate_manager import certificate_info

class TokenUnavailable(RuntimeError):
    pass

class TokenAdapter:
    def __init__(self, library_path=None, token_label=None):
        self.library_path = library_path
        self.token_label = token_label

    def list_certificates(self):
        if not self.library_path:
            raise TokenUnavailable("PKCS#11 middleware library is not configured")
        try:
            import pkcs11
            from pkcs11 import Attribute, ObjectClass
            lib = pkcs11.lib(self.library_path)
            token = lib.get_token(token_label=self.token_label) if self.token_label else lib.get_token()
            results = []
            with token.open(rw=False) as session:
                for obj in session.get_objects({Attribute.CLASS: ObjectClass.CERTIFICATE}):
                    der = bytes(obj[Attribute.VALUE])
                    obj_id = bytes(obj[Attribute.ID]).hex()
                    results.append(certificate_info(der, obj_id))
            return results
        except Exception as exc:
            raise TokenUnavailable("Token discovery failed; check middleware and device") from exc

    def sign_pdf(self, pdf_bytes, certificate_id):
        raise TokenUnavailable("Use native signing engine with explicit local PIN consent")
