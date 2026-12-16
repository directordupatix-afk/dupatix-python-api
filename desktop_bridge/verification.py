"""Offline cryptographic PDF signature inspection; trust policy must be configured separately."""
import io

def inspect_signatures(pdf_bytes):
    if not isinstance(pdf_bytes, bytes) or not pdf_bytes.startswith(b'%PDF-') or len(pdf_bytes) > 10*1024*1024:
        raise ValueError('Invalid PDF')
    from pyhanko.pdf_utils.reader import PdfFileReader
    from pyhanko.sign.validation import validate_pdf_signature
    from pyhanko_certvalidator import ValidationContext
    reader = PdfFileReader(io.BytesIO(pdf_bytes))
    output = []
    for signature in reader.embedded_signatures:
        status = validate_pdf_signature(signature, signer_validation_context=ValidationContext(allow_fetching=False))
        output.append({'field': signature.field_name, 'intact': bool(status.intact),
                       'cryptographicallyValid': bool(status.valid),
                       'trusted': bool(status.trusted)})
    return {'signatures': output, 'count': len(output),
            'warning': 'Offline trust evaluation only; revocation and production trust policy not established.'}
