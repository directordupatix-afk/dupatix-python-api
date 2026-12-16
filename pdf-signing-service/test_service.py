import asyncio
import hashlib
import os
import unittest
from fastapi import HTTPException
from service import authorize, checked_pdf

class Upload:
    def __init__(self, data): self.data = data
    async def read(self, n):
        block, self.data = self.data[:n], self.data[n:]
        return block

class Tests(unittest.TestCase):
    def test_missing_auth(self):
        with self.assertRaises(HTTPException): authorize("")
    def test_bad_header(self):
        with self.assertRaises(HTTPException): asyncio.run(checked_pdf(Upload(b"not a pdf")))
    def test_valid_header(self):
        self.assertEqual(asyncio.run(checked_pdf(Upload(b"%PDF-1.7\n"))), b"%PDF-1.7\n")
    def test_size_limit(self):
        with self.assertRaises(HTTPException): asyncio.run(checked_pdf(Upload(b"%PDF-" + b"x" * (10*1024*1024))))
if __name__ == "__main__": unittest.main()
