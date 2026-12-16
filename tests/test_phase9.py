import unittest
from unittest.mock import patch
from desktop_bridge.integration import UsbDscIntegration
from desktop_bridge.verification import inspect_signatures
class Tests(unittest.TestCase):
    def test_bad_pdf(self):
        with patch('desktop_bridge.integration.TokenAdapter'), patch('desktop_bridge.integration.NativeSigningWorkflow'):
            x=UsbDscIntegration(None,None,library_path='lib.so')
            with self.assertRaises(ValueError): x.sign('session',b'x'*(10*1024*1024+1),'cert','subject','file.pdf',key_label='key',cert_label='cert')
    def test_adapter_delegation(self):
        with patch('desktop_bridge.integration.TokenAdapter') as adapter, patch('desktop_bridge.integration.NativeSigningWorkflow'):
            adapter.return_value.list_certificates.return_value=[{'id':'abc'}]
            x=UsbDscIntegration(None,None,library_path='lib.so')
            self.assertEqual(x.certificates(),[{'id':'abc'}])
    def test_no_fake_verification(self):
        with self.assertRaises(ValueError): inspect_signatures(b'not pdf')
if __name__=='__main__': unittest.main()
