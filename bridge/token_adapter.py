"""Fail-closed PKCS#11 adapter contract. No PIN collection or signing yet."""
class TokenUnavailable(RuntimeError):
    pass

class TokenAdapter:
    def list_certificates(self):
        raise TokenUnavailable("PKCS#11 token discovery is not configured")

    def sign_pdf(self, pdf_bytes, certificate_id):
        raise TokenUnavailable("Hardware-backed PDF signing is not configured")
