import unittest
from bridge.config import detect_platform, BridgeConfigError, validate_pkcs11_library
from bridge.security import allowed_origin, new_session_secret, valid_session
from bridge.token_adapter import TokenAdapter, TokenUnavailable

class BridgeTests(unittest.TestCase):
    def test_platform(self): self.assertIn(detect_platform(), ("windows", "macos", "linux"))
    def test_bad_library(self):
        with self.assertRaises(BridgeConfigError): validate_pkcs11_library("/missing/token.so")
    def test_origin(self):
        self.assertTrue(allowed_origin("https://www.dupatix.com"))
        self.assertFalse(allowed_origin("https://evil.example"))
    def test_session(self):
        key = new_session_secret()
        self.assertTrue(valid_session(key, key))
        self.assertFalse(valid_session("bad", key))
    def test_fail_closed(self):
        with self.assertRaises(TokenUnavailable): TokenAdapter().list_certificates()

if __name__ == "__main__": unittest.main()
