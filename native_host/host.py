"""DUPATIX Native Messaging host: strict, fail-closed protocol integration.
No signing, certificates, PIN handling or pairing API is exposed yet.
"""
import json
import struct
import sys
try:
    from .request_policy import validate_request, PolicyError
except ImportError:
    from request_policy import validate_request, PolicyError

MAX_INPUT = 65536
MAX_OUTPUT = 1024 * 1024
CHANNEL = 'dupatix.hrms.usb_dsc.v1'

def process(req):
    if not isinstance(req, dict):
        return None
    request_id = req.get('requestId')
    nonce = req.get('sessionNonce')
    try:
        validate_request(req)
    except (PolicyError, ValueError, TypeError):
        # Do not echo unvalidated request identifiers or secrets.
        return None
    return {
        'channel': CHANNEL,
        'direction': 'extension_to_page',
        'kind': 'RESPONSE',
        'requestId': request_id,
        'sessionNonce': nonce,
        'ok': False,
        'authenticated': False,
        'status': 'disconnected',
        'hostVersion': '0.2.0',
        'error': {'code': 'PAIRING_NOT_CONNECTED',
                  'message': 'Native pairing and signing are not yet connected.'},
    }

def read_message(stream):
    header = stream.read(4)
    if len(header) != 4:
        return None
    length = struct.unpack('<I', header)[0]
    if not 0 < length <= MAX_INPUT:
        return None
    raw = stream.read(length)
    if len(raw) != length:
        return None
    try:
        return json.loads(raw.decode('utf-8'))
    except (ValueError, UnicodeError):
        return None

def write_message(stream, message):
    data = json.dumps(message, separators=(',', ':')).encode('utf-8')
    if len(data) > MAX_OUTPUT:
        raise ValueError('Native Messaging response too large')
    stream.write(struct.pack('<I', len(data)))
    stream.write(data)
    stream.flush()

def main():
    # A single request per host invocation, suitable for sendNativeMessage.
    request = read_message(sys.stdin.buffer)
    response = process(request)
    if response is not None:
        write_message(sys.stdout.buffer, response)

if __name__ == '__main__':
    main()
