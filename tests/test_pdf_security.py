import hashlib
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from dsc.pdf_security import PdfValidationError, validate_pdf_bytes

class PdfSecurityTests(unittest.TestCase):
    def test_valid(self):
        data = b"%PDF-1.7\nexample"
        digest = hashlib.sha256(data).hexdigest()
        self.assertEqual(validate_pdf_bytes(data, digest)["sha256"], digest)
    def test_invalid_header(self):
        with self.assertRaises(PdfValidationError): validate_pdf_bytes(b"not pdf")
    def test_mismatch(self):
        with self.assertRaises(PdfValidationError): validate_pdf_bytes(b"%PDF-1.7", "0"*64)
    def test_too_large(self):
        with self.assertRaises(PdfValidationError): validate_pdf_bytes(b"%PDF-" + b"x" * (10*1024*1024))
if __name__ == "__main__": unittest.main()
