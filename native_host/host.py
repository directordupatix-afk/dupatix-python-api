"""Native Messaging stdio host, fail closed. No PIN, signing or certificates exposed."""
import json
import struct
import sys
CHANNEL = 'dupatix.hrms.usb_dsc.v1'
MAX_MESSAGE = 65536

def process(req):
    if not isinstance(req, dict) or req.get('channel') != CHANNEL or req.get('action') not in ('HANDSHAKE','LIST_CERTIFICATES'):
        return None
    request_id, nonce = req.get('requestId'), req.get('sessionNonce')
    if not all(isinstance(x,str) and 0 < len(x) <= 128 for x in (request_id,nonce)):
        return None
    if req.get('origin') != 'https://www.dupatix.com':
        return None
    return {'channel':CHANNEL,'direction':'extension_to_page','kind':'RESPONSE',
            'requestId':request_id,'sessionNonce':nonce,'ok':False,'authenticated':False,
            'status':'disconnected','hostVersion':'0.1.0',
            'error':{'code':'NATIVE_PAIRING_REQUIRED','message':'Native pairing is not configured.'}}

def read_message(stream):
    header = stream.read(4)
    if len(header) != 4: return None
    size = struct.unpack('<I',header)[0]
    if size > MAX_MESSAGE or size == 0: return None
    raw = stream.read(size)
    if len(raw) != size: return None
    try: return json.loads(raw.decode('utf-8'))
    except (ValueError,UnicodeError): return None

def write_message(stream, message):
    data = json.dumps(message,separators=(',',':')).encode('utf-8')
    if len(data) > 1024*1024: raise ValueError('Response too large')
    stream.write(struct.pack('<I',len(data))+data)
    stream.flush()

def main():
    req = read_message(sys.stdin.buffer)
    res = process(req)
    if res is not None: write_message(sys.stdout.buffer,res)
if __name__ == '__main__': main()
