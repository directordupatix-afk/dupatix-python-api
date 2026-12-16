"""Persistent native messaging transport. Signing intentionally disabled."""
import json
import struct
import sys
try:
    from .request_policy import validate_request, PolicyError
except ImportError:
    from request_policy import validate_request, PolicyError

MAX_IN = 65536
MAX_OUT = 1024 * 1024
CHANNEL = 'dupatix.hrms.usb_dsc.v1'

def read_frame(stream):
    header = stream.read(4)
    if not header:
        return None
    if len(header) != 4:
        raise ValueError('Incomplete frame header')
    length = struct.unpack('<I', header)[0]
    if not 0 < length <= MAX_IN:
        raise ValueError('Invalid frame length')
    raw = stream.read(length)
    if len(raw) != length:
        raise ValueError('Incomplete frame')
    try:
        return json.loads(raw.decode('utf-8'))
    except (ValueError, UnicodeError) as exc:
        raise ValueError('Invalid JSON frame') from exc

def write_frame(stream, message):
    data = json.dumps(message, separators=(',', ':')).encode('utf-8')
    if len(data) > MAX_OUT:
        raise ValueError('Output frame too large')
    stream.write(struct.pack('<I', len(data)) + data)
    stream.flush()

def handle_request(message):
    try:
        validate_request(message)
    except (PolicyError, TypeError, ValueError, AttributeError):
        return None
    return {'channel': CHANNEL, 'direction': 'extension_to_page', 'kind': 'RESPONSE',
            'requestId': message['requestId'], 'sessionNonce': message['sessionNonce'],
            'ok': False, 'authenticated': False, 'status': 'disconnected',
            'hostVersion': '0.3.0', 'error': {'code': 'NATIVE_AUTH_NOT_CONNECTED',
            'message': 'Persistent transport is active; native pairing is not connected.'}}

def serve(reader, writer):
    while True:
        try:
            message = read_frame(reader)
        except ValueError:
            break
        if message is None:
            break
        response = handle_request(message)
        if response is not None:
            write_frame(writer, response)

def main():
    serve(sys.stdin.buffer, sys.stdout.buffer)

if __name__ == '__main__':
    main()
