"""Origin and session safety primitives for a future local service."""
import hmac
import secrets

ALLOWED_ORIGIN = "https://www.dupatix.com"

def allowed_origin(origin):
    return isinstance(origin, str) and hmac.compare_digest(origin, ALLOWED_ORIGIN)

def new_session_secret():
    return secrets.token_urlsafe(32)

def valid_session(candidate, expected):
    return (isinstance(candidate, str) and isinstance(expected, str)
            and bool(candidate) and hmac.compare_digest(candidate, expected))
