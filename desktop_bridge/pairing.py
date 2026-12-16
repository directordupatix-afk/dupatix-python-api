"""Single-use native-approved pairing with scoped, short-lived sessions."""
import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass

TTL_PAIR = 120
TTL_SESSION = 600

@dataclass
class Pairing:
    code_digest: bytes
    expires: float
    approved: bool = False

class PairingManager:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.pending = None
        self.sessions = {}

    @staticmethod
    def digest(value):
        return hashlib.sha256(value.encode('ascii')).digest()

    def issue_code(self):
        # Code must be displayed in a native desktop UI, never returned to the browser.
        code = secrets.token_urlsafe(24)
        self.pending = Pairing(self.digest(code), self.clock() + TTL_PAIR)
        return code

    def native_approve(self):
        if not self.pending or self.clock() >= self.pending.expires:
            return False
        self.pending.approved = True
        return True

    def redeem(self, code):
        pending = self.pending
        if not isinstance(code, str) or len(code) > 128 or not pending:
            return None
        # Invalidate on every attempt, including a wrong code, to limit guessing.
        self.pending = None
        if self.clock() >= pending.expires or not pending.approved:
            return None
        if not hmac.compare_digest(self.digest(code), pending.code_digest):
            return None
        token = secrets.token_urlsafe(32)
        self.sessions[self.digest(token)] = self.clock() + TTL_SESSION
        return token

    def authenticated(self, token):
        if not isinstance(token, str) or not token or len(token) > 128:
            return False
        digest = self.digest(token)
        expiry = self.sessions.get(digest)
        return expiry is not None and self.clock() < expiry

    def revoke(self, token):
        if isinstance(token, str) and token and len(token) <= 128:
            self.sessions.pop(self.digest(token), None)
