import unittest
from desktop_bridge.native_workflow import NativeSigningWorkflow
from desktop_bridge.approval import ApprovalManager
from unittest.mock import patch
class FakeUI:
    def __init__(self, approve): self.approve=approve
    def approve_document(self, request_id, file_name, digest, subject):
        return self.approve and self.manager.native_approve(request_id)
class Tests(unittest.TestCase):
    def test_denied(self):
        m=ApprovalManager();ui=FakeUI(False);ui.manager=m
        flow=NativeSigningWorkflow(m,ui,lambda *a,**kw: b'signed')
        self.assertIsNone(flow.sign_approved_document('session',b'%PDF-1.7','cert','subject','file.pdf',library_path='lib',token_label='token',key_label='key',cert_label='cert'))
    @patch('desktop_bridge.native_workflow.request_token_pin',return_value=None)
    def test_pin_cancel(self, _):
        m=ApprovalManager();ui=FakeUI(True);ui.manager=m
        flow=NativeSigningWorkflow(m,ui,lambda *a,**kw: b'signed')
        self.assertIsNone(flow.sign_approved_document('session',b'%PDF-1.7','cert','subject','file.pdf',library_path='lib',token_label='token',key_label='key',cert_label='cert'))
    @patch('desktop_bridge.native_workflow.request_token_pin',return_value='1234')
    def test_mock_signer_only(self, _):
        m=ApprovalManager();ui=FakeUI(True);ui.manager=m
        def signer(data, **kwargs): return b'%PDF-MOCK-ONLY'
        flow=NativeSigningWorkflow(m,ui,signer)
        self.assertEqual(flow.sign_approved_document('session',b'%PDF-1.7','cert','subject','file.pdf',library_path='lib',token_label='token',key_label='key',cert_label='cert'),b'%PDF-MOCK-ONLY')
if __name__ == '__main__': unittest.main()
