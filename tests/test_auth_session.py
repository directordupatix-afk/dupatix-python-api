import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from native_host.auth_session import NativeSessionManager,AuthorizationError
from native_host.request_policy import validate_request,PolicyError,CHANNEL,ORIGIN
class Tests(unittest.TestCase):
 def test_approval_required(self):
  m=NativeSessionManager();c=m.new_pairing_code()
  with self.assertRaises(AuthorizationError):m.redeem(c)
 def test_replay_rejected(self):
  m=NativeSessionManager();c=m.new_pairing_code();m.approve_locally();token=m.redeem(c)
  self.assertTrue(m.authorize(token,'request-one'))
  with self.assertRaises(AuthorizationError):m.authorize(token,'request-one')
 def test_expiration(self):
  now=[0];m=NativeSessionManager(clock=lambda:now[0]);c=m.new_pairing_code();m.approve_locally();token=m.redeem(c);now[0]=601
  with self.assertRaises(AuthorizationError):m.authorize(token,'request-one')
 def test_disabled_signing(self):
  req={'channel':CHANNEL,'origin':ORIGIN,'action':'SIGN_PDF','requestId':'request123','sessionNonce':'nonce1234'}
  with self.assertRaises(PolicyError):validate_request(req)
 def test_origin_check(self):
  req={'channel':CHANNEL,'origin':'https://other.example','action':'HANDSHAKE','requestId':'request123','sessionNonce':'nonce1234'}
  with self.assertRaises(PolicyError):validate_request(req)
 def test_valid_metadata(self):
  req={'channel':CHANNEL,'origin':ORIGIN,'action':'HANDSHAKE','requestId':'request123','sessionNonce':'nonce1234'}
  self.assertEqual(validate_request(req),req)
if __name__=='__main__':unittest.main()
