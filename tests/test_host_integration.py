import io
import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from native_host.host import process, read_message, write_message, CHANNEL

class HostTests(unittest.TestCase):
    def request(self, action='HANDSHAKE', origin='https://www.dupatix.com'):
        return {'channel': CHANNEL, 'direction': 'page_to_extension', 'origin': origin,
                'action': action, 'requestId': 'request_12345', 'sessionNonce': 'nonce_123456'}
    def test_handshake_is_fail_closed(self):
        result = process(self.request())
        self.assertFalse(result['authenticated'])
        self.assertFalse(result['ok'])
    def test_signing_rejected(self):
        self.assertIsNone(process(self.request('SIGN_PDF')))
    def test_origin_rejected(self):
        self.assertIsNone(process(self.request(origin='https://evil.example')))
    def test_invalid_id_rejected(self):
        req = self.request(); req['requestId'] = 'bad id'
        self.assertIsNone(process(req))
    def test_frame_roundtrip(self):
        stream = io.BytesIO()
        write_message(stream, self.request())
        stream.seek(0)
        self.assertEqual(read_message(stream), self.request())
    def test_oversized_frame(self):
        self.assertIsNone(read_message(io.BytesIO(struct.pack('<I', 65537))))
if __name__ == '__main__': unittest.main()
