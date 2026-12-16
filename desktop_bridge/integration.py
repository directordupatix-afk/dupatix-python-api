"""Native-only USB DSC integration. No browser endpoint is exposed.
Calls existing bridge.pdf_signer after explicit local approval.
"""
from bridge.token_adapter import TokenAdapter
from bridge.pdf_signer import sign_with_pkcs11
from desktop_bridge.native_workflow import NativeSigningWorkflow

class UsbDscIntegration:
    def __init__(self, approval_manager, native_ui, *, library_path, token_label=None):
        self.library_path = library_path
        self.token_label = token_label
        self.token = TokenAdapter(library_path=library_path, token_label=token_label)
        self.workflow = NativeSigningWorkflow(approval_manager, native_ui, sign_with_pkcs11)

    def certificates(self):
        return self.token.list_certificates()

    def sign(self, session_token, pdf_bytes, certificate_id, certificate_subject,
             file_name, *, key_label, cert_label):
        if not isinstance(pdf_bytes, bytes) or len(pdf_bytes) > 10 * 1024 * 1024:
            raise ValueError('PDF too large or invalid')
        return self.workflow.sign_approved_document(
            session_token, pdf_bytes, certificate_id, certificate_subject,
            file_name, library_path=self.library_path, token_label=self.token_label,
            key_label=key_label, cert_label=cert_label)
