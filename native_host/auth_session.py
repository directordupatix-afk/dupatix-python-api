"""Native-only pairing and replay-resistant request authorization primitives.
Pairing approval must occur in a trusted desktop UI. This module does not expose an API.
"""
import hashlib
import hmac
import secrets
import time

class AuthorizationError(ValueError):
    pass

class NativeSessionManager:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self._pending = None
        self._sessions = {}

    def new_pairing_code(self):
        code = secrets.token_urlsafe(32)
        self._pending = {'hash': hashlib.sha256(code.encode()).digest(),
                         'expires': self.clock() + 120, 'approved': False}
        return code  # Show only in native desktop UI, never send to webpage.

    def approve_locally(self):
        p = self._pending
        if not p or self.clock() >= p['expires']:
            return False
        p['approved'] = True
        return True

    def redeem(self, code):
        p, self._pending = self._pending, None
        if not p or not isinstance(code, str) or len(code) > 128:
            raise AuthorizationError('Pairing rejected')
        if self.clock() >= p['expires'] or not p['approved'] or not hmac.compare_digest(hashlib.sha256(code.encode()).digest(), p['hash']):
            raise AuthorizationError('Pairing rejected')
        token = secrets.token_urlsafe(32)
        self._sessions[hashlib.sha256(token.encode()).digest()] = {'expires': self.clock()+600, 'seen': set()}
        return token

    def authorize(self, token, request_id):
        if not isinstance(token, str) or not (32 <= len(token) <= 128):
            raise AuthorizationError('Invalid session')
        if not isinstance(request_id, str) or not (1 <= len(request_id) <= 128):
            raise AuthorizationError('Invalid request ID')
        key = hashlib.sha256(token.encode()).digest()
        s = self._sessions.get(key)
        if not s or self.clock() >= s['expires']:
            self._sessions.pop(key, None)
            raise AuthorizationError('Session expired or missing')
        if request_id in s['seen'] or len(s['seen']) >= 1024:
            raise AuthorizationError('Duplicate request or session limit')
        s['seen'].add(request_id)
        return True

    def revoke(self, token):
        if isinstance(token, str):
            self._sessions.pop(hashlib.sha256(token.encode()).digest(), None)
