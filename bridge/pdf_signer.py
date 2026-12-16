"""Native-only PKCS#11 PDF signing. PIN never crosses the browser boundary."""
import io

MAX_PDF = 10*1024*1024
class SigningError(RuntimeError): pass

def sign_with_pkcs11(pdf_bytes, *, library_path, token_label=None, key_label, cert_label, pin):
    if not isinstance(pdf_bytes, bytes) or not pdf_bytes.startswith(b'%PDF-') or len(pdf_bytes)>MAX_PDF:
        raise SigningError('Invalid PDF or PDF too large')
    if not all(isinstance(v,str) and v for v in (library_path,key_label,cert_label,pin)):
        raise SigningError('Native token configuration and PIN required')
    try:
        import pkcs11
        from pyhanko.sign import signers
        from pyhanko.sign.pkcs11 import PKCS11Signer
        from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
        lib=pkcs11.lib(library_path)
        token=lib.get_token(token_label=token_label) if token_label else lib.get_token()
        with token.open(user_pin=pin,rw=False) as session:
            signer=PKCS11Signer(pkcs11_session=session,cert_label=cert_label,key_label=key_label)
            output=io.BytesIO()
            writer=IncrementalPdfFileWriter(io.BytesIO(pdf_bytes))
            signers.sign_pdf(writer,signers.PdfSignatureMetadata(field_name='DupatixDSC'),signer=signer,output=output)
            result=output.getvalue()
            if not result.startswith(b'%PDF-'):
                raise SigningError('Signing output is not a PDF')
            return result
    except SigningError:raise
    except Exception as exc:
        raise SigningError('PKCS#11 signing failed; inspect local diagnostics') from exc
