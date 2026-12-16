import io,struct,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from native_host.host import process,read_message,write_message,CHANNEL
class Tests(unittest.TestCase):
 def test_handshake_fail_closed(self):
  result=process({'channel':CHANNEL,'action':'HANDSHAKE','requestId':'r','sessionNonce':'n','origin':'https://www.dupatix.com'})
  self.assertFalse(result['authenticated']);self.assertFalse(result['ok'])
 def test_sign_denied(self):
  self.assertIsNone(process({'channel':CHANNEL,'action':'SIGN_PDF','requestId':'r','sessionNonce':'n','origin':'https://www.dupatix.com'}))
 def test_origin_denied(self):
  self.assertIsNone(process({'channel':CHANNEL,'action':'HANDSHAKE','requestId':'r','sessionNonce':'n','origin':'https://evil.example'}))
 def test_frame(self):
  f=io.BytesIO();write_message(f,{'a':1});f.seek(0);self.assertEqual(read_message(f),{'a':1})
 def test_oversize(self):
  self.assertIsNone(read_message(io.BytesIO(struct.pack('<I',65537))))
if __name__=='__main__':unittest.main()
