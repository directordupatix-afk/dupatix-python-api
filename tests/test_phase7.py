import unittest
from fastapi.testclient import TestClient
from desktop_bridge.app import app
from desktop_bridge.pairing import PairingManager
from desktop_bridge.approval import ApprovalManager

class Tests(unittest.TestCase):
    def test_pairing_needs_native_approval(self):
        m=PairingManager();code=m.issue_code();self.assertIsNone(m.redeem(code))
    def test_pairing_single_use(self):
        m=PairingManager();code=m.issue_code();self.assertTrue(m.native_approve())
        token=m.redeem(code);self.assertTrue(m.authenticated(token));self.assertIsNone(m.redeem(code))
        m.revoke(token);self.assertFalse(m.authenticated(token))
    def test_pairing_expiry(self):
        clock=[0];m=PairingManager(clock=lambda:clock[0]);code=m.issue_code();m.native_approve();clock[0]=121
        self.assertIsNone(m.redeem(code))
    def test_document_approval(self):
        m=ApprovalManager();digest='a'*64;rid=m.request('session',digest,'cert')
        self.assertFalse(m.consume(rid,'session',b'file','cert'))
        import hashlib
        pdf=b'%PDF-1.7';rid=m.request('session',hashlib.sha256(pdf).hexdigest(),'cert')
        self.assertTrue(m.native_approve(rid));self.assertTrue(m.consume(rid,'session',pdf,'cert'))
        self.assertFalse(m.consume(rid,'session',pdf,'cert'))
    def test_document_mismatch(self):
        import hashlib
        m=ApprovalManager();rid=m.request('session',hashlib.sha256(b'one').hexdigest(),'cert');m.native_approve(rid)
        self.assertFalse(m.consume(rid,'session',b'two','cert'))
    def test_api_fail_closed(self):
        c=TestClient(app);self.assertFalse(c.get('/health').json()['signingEnabled'])
        self.assertEqual(c.post('/sign').status_code,405)
        self.assertNotIn('access-control-allow-origin',c.get('/health').headers)
        self.assertEqual(c.get('/health',headers={'Origin':'https://evil.example'}).status_code,403)
if __name__ == '__main__': unittest.main()
