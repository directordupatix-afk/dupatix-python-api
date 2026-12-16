"""Document-bound native approval state; no automatic signing."""
import hashlib
import hmac
import secrets
import time

class ApprovalManager:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.pending = {}

    def request(self, session_token, document_sha256, certificate_id):
        if not isinstance(document_sha256, str) or len(document_sha256) != 64:
            raise ValueError('Invalid document digest')
        try:
            bytes.fromhex(document_sha256)
        except ValueError as exc:
            raise ValueError('Invalid document digest') from exc
        if not isinstance(certificate_id, str) or not (1 <= len(certificate_id) <= 256):
            raise ValueError('Invalid certificate')
        request_id = secrets.token_urlsafe(24)
        self.pending[request_id] = {
            'session': hashlib.sha256(session_token.encode()).digest(),
            'digest': document_sha256.lower(),
            'certificate': certificate_id,
            'expires': self.clock() + 120,
            'approved': False,
        }
        return request_id

    def native_approve(self, request_id):
        item = self.pending.get(request_id)
        if not item or self.clock() >= item['expires']:
            return False
        item['approved'] = True
        return True

    def consume(self, request_id, session_token, pdf_bytes, certificate_id):
        item = self.pending.pop(request_id, None)
        if not item or not item['approved'] or self.clock() >= item['expires']:
            return False
        return (hmac.compare_digest(item['session'], hashlib.sha256(session_token.encode()).digest())
                and hmac.compare_digest(item['digest'], hashlib.sha256(pdf_bytes).hexdigest())
                and hmac.compare_digest(item['certificate'], certificate_id))
