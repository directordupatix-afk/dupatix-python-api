import base64
import hashlib
import hmac
import json
import time
from common.responses import HRMS_SESSION_SECONDS

def admin_config(env):
    email = str(getattr(env, "HRMS_ADMIN_EMAIL", "") or "").strip().lower()
    password = str(getattr(env, "HRMS_ADMIN_PASSWORD", "") or "")
    secret = str(getattr(env, "HRMS_SESSION_SECRET", "") or "")
    ready = bool(email and password and len(secret.encode("utf-8")) >= 32)
    return email, password, secret, ready

def b64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")

def unb64url(value):
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))

def sign_token(email, secret):
    expiry = int(time.time()) + HRMS_SESSION_SECONDS
    payload = {"sub":email,"role":"admin","exp":expiry,"iat":int(time.time())}
    encoded = b64url(json.dumps(payload,separators=(",",":"),sort_keys=True).encode())
    signature = b64url(hmac.new(secret.encode(),encoded.encode(),hashlib.sha256).digest())
    return encoded + "." + signature, expiry

def verify_token(token, email, secret):
    if not token or len(token) > 2048:
        return None
    try:
        encoded, signature = token.split(".")
        if not encoded or not signature:
            return None
        expected = b64url(hmac.new(secret.encode(),encoded.encode(),hashlib.sha256).digest())
        if not hmac.compare_digest(signature, expected):
            return None
        payload = json.loads(unb64url(encoded))
        now = int(time.time())
        if (payload.get("sub") != email or payload.get("role") != "admin"
            or type(payload.get("exp")) is not int or type(payload.get("iat")) is not int
            or not now < payload["exp"] <= now + HRMS_SESSION_SECONDS
            or payload["iat"] > now + 30):
            return None
        return payload
    except (ValueError,TypeError,KeyError,UnicodeError):
        return None

def iso_utc(timestamp):
    from datetime import datetime, timezone
    return datetime.fromtimestamp(timestamp,timezone.utc).isoformat().replace("+00:00","Z")

def admin_user(email):
    return {"id":"dupatix-hrms-admin","email":email,"name":"DUPATIX Administrator","role":"admin"}
