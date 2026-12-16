"""Bounded native-host PDF transfer, independent of signing.
Session authorization MUST be enforced by the caller before using this class.
"""
import base64
import binascii
import hashlib
import re
import secrets
import time

MAX_PDF_BYTES = 10 * 1024 * 1024
CHUNK_BYTES = 192 * 1024
MAX_SESSIONS = 4
TTL_SECONDS = 120
_HEX = re.compile(r"[0-9a-f]{64}\Z")

class TransferError(ValueError):
    pass

class DocumentTransfer:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self._sessions = {}

    def _expire(self):
        for key, value in list(self._sessions.items()):
            if self.clock() >= value['expires']:
                del self._sessions[key]

    def start(self, session_key, expected_size, expected_sha256):
        self._expire()
        if not isinstance(session_key, str) or len(session_key) < 32:
            raise TransferError('Authenticated session required')
        if type(expected_size) is not int or not (5 <= expected_size <= MAX_PDF_BYTES):
            raise TransferError('Invalid PDF size')
        if not isinstance(expected_sha256, str) or not _HEX.fullmatch(expected_sha256):
            raise TransferError('Invalid SHA-256')
        if len(self._sessions) >= MAX_SESSIONS:
            raise TransferError('Too many transfers')
        transfer_id = secrets.token_urlsafe(24)
        self._sessions[transfer_id] = {'owner':hashlib.sha256(session_key.encode()).digest(),
            'expected_size':expected_size,'digest':expected_sha256,'received':0,
            'parts':[],'expires':self.clock()+TTL_SECONDS}
        return transfer_id

    def _get(self, session_key, transfer_id):
        self._expire()
        item = self._sessions.get(transfer_id)
        if not item or not isinstance(session_key,str) or not secrets.compare_digest(item['owner'],hashlib.sha256(session_key.encode()).digest()):
            raise TransferError('Transfer unavailable')
        return item

    def append(self, session_key, transfer_id, sequence, encoded_chunk):
        item = self._get(session_key, transfer_id)
        if type(sequence) is not int or sequence != len(item['parts']):
            raise TransferError('Unexpected chunk sequence')
        if not isinstance(encoded_chunk,str) or len(encoded_chunk) > 4*((CHUNK_BYTES+2)//3):
            raise TransferError('Chunk too large')
        try:
            chunk = base64.b64decode(encoded_chunk,validate=True)
        except (binascii.Error,ValueError) as exc:
            raise TransferError('Invalid base64') from exc
        if not chunk or len(chunk)>CHUNK_BYTES or item['received']+len(chunk)>item['expected_size']:
            raise TransferError('Invalid chunk size')
        item['parts'].append(chunk)
        item['received']+=len(chunk)
        return item['received']

    def finish(self, session_key, transfer_id):
        item = self._get(session_key, transfer_id)
        self._sessions.pop(transfer_id,None)  # single-use even on failure
        if item['received'] != item['expected_size']:
            raise TransferError('Incomplete document')
        pdf = b''.join(item['parts'])
        if not pdf.startswith(b'%PDF-') or not secrets.compare_digest(hashlib.sha256(pdf).hexdigest(),item['digest']):
            raise TransferError('PDF header or digest mismatch')
        return pdf

    def cancel(self, session_key, transfer_id):
        self._get(session_key,transfer_id)
        del self._sessions[transfer_id]


def encode_output_chunks(pdf_bytes):
    if not isinstance(pdf_bytes,bytes) or not pdf_bytes.startswith(b'%PDF-') or len(pdf_bytes)>MAX_PDF_BYTES:
        raise TransferError('Invalid signed PDF')
    for offset in range(0,len(pdf_bytes),CHUNK_BYTES):
        yield base64.b64encode(pdf_bytes[offset:offset+CHUNK_BYTES]).decode('ascii')
