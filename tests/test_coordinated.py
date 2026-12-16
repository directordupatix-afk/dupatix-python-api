import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from desktop_bridge.app import app
from bridge.token_adapter import TokenAdapter,TokenUnavailable
from bridge.pdf_signer import sign_with_pkcs11,SigningError
from desktop_bridge.verification import inspect_signatures
class Tests(unittest.TestCase):
 def test_diagnostics_fail_closed(self):
  c=TestClient(app);self.assertFalse(c.get('/health').json()['signingEnabled'])
  self.assertEqual(c.post('/sign').status_code,405)
  self.assertNotIn('access-control-allow-origin',c.get('/health').headers)
 def test_discovery_unconfigured(self):
  with self.assertRaises(TokenUnavailable):TokenAdapter().list_certificates()
 def test_sign_bad_pdf(self):
  with self.assertRaises(SigningError):sign_with_pkcs11(b'bad',library_path='x',key_label='k',cert_label='c',pin='p')
 def test_verification_bad_pdf(self):
  with self.assertRaises(ValueError):inspect_signatures(b'bad')
if __name__=='__main__':unittest.main()
