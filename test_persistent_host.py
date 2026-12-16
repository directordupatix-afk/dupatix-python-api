import io,json,struct,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from native_host.host import serve,write_frame,read_frame,CHANNEL
class Tests(unittest.TestCase):
 def req(self,idx):
  return {'channel':CHANNEL,'origin':'https://www.dupatix.com','action':'HANDSHAKE',
          'requestId':f'request_{idx:08d}','sessionNonce':f'nonce_{idx:08d}'}
 def test_persistent_two_messages(self):
  incoming=io.BytesIO();write_frame(incoming,self.req(1));write_frame(incoming,self.req(2));incoming.seek(0)
  outgoing=io.BytesIO();serve(incoming,outgoing);outgoing.seek(0)
  a=read_frame(outgoing);b=read_frame(outgoing)
  self.assertEqual(a['requestId'],self.req(1)['requestId'])
  self.assertEqual(b['requestId'],self.req(2)['requestId'])
  self.assertFalse(a['authenticated']);self.assertFalse(b['ok'])
 def test_sign_denied(self):
  x=self.req(1);x['action']='SIGN_PDF';incoming=io.BytesIO();write_frame(incoming,x);incoming.seek(0)
  outgoing=io.BytesIO();serve(incoming,outgoing);self.assertEqual(outgoing.getvalue(),b'')
 def test_oversize(self):
  with self.assertRaises(ValueError):read_frame(io.BytesIO(struct.pack('<I',65537)))
 def test_bad_origin(self):
  x=self.req(1);x['origin']='https://evil.example';incoming=io.BytesIO();write_frame(incoming,x);incoming.seek(0)
  outgoing=io.BytesIO();serve(incoming,outgoing);self.assertEqual(outgoing.getvalue(),b'')
if __name__=='__main__':unittest.main()
