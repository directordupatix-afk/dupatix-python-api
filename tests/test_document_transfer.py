import base64,hashlib,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from native_host.document_transfer import DocumentTransfer,TransferError,encode_output_chunks
KEY='a'*40
PDF=b'%PDF-1.7\n'+b'x'*1000000
class Tests(unittest.TestCase):
 def setUp(self):
  self.x=DocumentTransfer();self.digest=hashlib.sha256(PDF).hexdigest();self.id=self.x.start(KEY,len(PDF),self.digest)
 def test_roundtrip(self):
  for i,c in enumerate(encode_output_chunks(PDF)):self.x.append(KEY,self.id,i,c)
  self.assertEqual(self.x.finish(KEY,self.id),PDF)
 def test_wrong_owner(self):
  with self.assertRaises(TransferError):self.x.append('b'*40,self.id,0,base64.b64encode(PDF[:5]).decode())
 def test_order(self):
  with self.assertRaises(TransferError):self.x.append(KEY,self.id,1,base64.b64encode(PDF[:5]).decode())
 def test_incomplete(self):
  with self.assertRaises(TransferError):self.x.finish(KEY,self.id)
 def test_tamper(self):
  other=b'%PDF-1.7\n'+b'y'*1000000
  for i,c in enumerate(encode_output_chunks(other)):self.x.append(KEY,self.id,i,c)
  with self.assertRaises(TransferError):self.x.finish(KEY,self.id)
 def test_expiry(self):
  now=[0];x=DocumentTransfer(clock=lambda:now[0]);id=x.start(KEY,len(PDF),self.digest);now[0]=121
  with self.assertRaises(TransferError):x.finish(KEY,id)
if __name__=='__main__':unittest.main()
