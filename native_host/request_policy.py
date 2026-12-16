"""Allowlist and bound request validation for native message routing."""
import re

CHANNEL = 'dupatix.hrms.usb_dsc.v1'
ORIGIN = 'https://www.dupatix.com'
ALLOWED = frozenset({'HANDSHAKE','LIST_CERTIFICATES'})

class PolicyError(ValueError):
    pass

def validate_request(req):
    if not isinstance(req, dict) or req.get('channel') != CHANNEL or req.get('origin') != ORIGIN:
        raise PolicyError('Invalid channel or origin')
    if req.get('action') not in ALLOWED:
        raise PolicyError('Action disabled')
    for field in ('requestId','sessionNonce'):
        value = req.get(field)
        if not isinstance(value,str) or not (8 <= len(value) <= 128) or not re.fullmatch(r'[A-Za-z0-9_-]+',value):
            raise PolicyError('Invalid identifier')
    return req
