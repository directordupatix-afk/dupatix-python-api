"""Native-only consent, PIN, signing and cryptographic verification coordinator."""
import hashlib
from .pin_prompt import request_token_pin
from .verification import inspect_signatures

class NativeSigningWorkflow:
    def __init__(self, approvals, ui, signer):
        self.approvals=approvals
        self.ui=ui
        self.signer=signer

    def sign_approved_document(self, session_token, pdf_bytes, certificate_id,
                               certificate_subject, file_name, *, library_path,
                               token_label, key_label, cert_label):
        if not isinstance(pdf_bytes,bytes) or not pdf_bytes.startswith(b'%PDF-') or len(pdf_bytes)>10*1024*1024:
            raise ValueError('Invalid PDF')
        digest=hashlib.sha256(pdf_bytes).hexdigest()
        request_id=self.approvals.request(session_token,digest,certificate_id)
        if not self.ui.approve_document(request_id,file_name,digest,certificate_subject):return None
        if not self.approvals.consume(request_id,session_token,pdf_bytes,certificate_id):return None
        pin=request_token_pin()
        if not pin:return None
        try:
            signed=self.signer(pdf_bytes,library_path=library_path,token_label=token_label,
                               key_label=key_label,cert_label=cert_label,pin=pin)
        finally:
            pin=None
        checked=inspect_signatures(signed)
        if not checked['signatures'] or not all(x['intact'] and x['cryptographicallyValid'] for x in checked['signatures']):
            raise RuntimeError('Cryptographic signature verification failed')
        return signed
