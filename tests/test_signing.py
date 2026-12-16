import unittest
from bridge.pdf_signer import SigningError, sign_with_pkcs11
from bridge.token_adapter import TokenAdapter, TokenUnavailable
from bridge.security import allowed_origin, new_session_secret, valid_session
class Tests(unittest.TestCase):
    def test_fail_closed_discovery(self):
        with self.assertRaises(TokenUnavailable): TokenAdapter().list_certificates()
    def test_bad_pdf(self):
        with self.assertRaises(SigningError):
            sign_with_pkcs11(b"bad", library_path="token.so", token_label="test", key_label="key", cert_label="cert", pin="1234")
    def test_missing_pin(self):
        with self.assertRaises(SigningError):
            sign_with_pkcs11(b"%PDF-1.7", library_path="token.so", token_label="test", key_label="key", cert_label="cert", pin="")
    def test_origin(self):
        self.assertTrue(allowed_origin("https://www.dupatix.com"))
        self.assertFalse(allowed_origin("https://evil.example"))
    def test_pairing(self):
        secret=new_session_secret()
        self.assertTrue(valid_session(secret,secret))
        self.assertFalse(valid_session("bad",secret))
if __name__ == "__main__": unittest.main()
