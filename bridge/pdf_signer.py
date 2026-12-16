"""Hardware-backed PDF signing adapter for an isolated native process.

The PIN must be collected by trusted native UI and passed in process memory only.
Never send the PIN to the website, Worker, logs or environment variables.
"""
import io

class SigningError(RuntimeError):
    pass

def sign_with_pkcs11(pdf_bytes, *, library_path, token_label, key_label, cert_label, pin):
    if not isinstance(pdf_bytes, bytes) or not pdf_bytes.startswith(b"%PDF-") or len(pdf_bytes) > 10 * 1024 * 1024:
        raise SigningError("Invalid PDF or PDF exceeds 10 MiB")
    if not all(isinstance(x, str) and x for x in (library_path, key_label, cert_label, pin)):
        raise SigningError("Token middleware, key, certificate and local authorization are required")
    try:
        from pyhanko.sign import signers
        from pyhanko.sign.pkcs11 import PKCS11Signer
        from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
        import pkcs11
        lib = pkcs11.lib(library_path)
        token = lib.get_token(token_label=token_label) if token_label else lib.get_token()
        with token.open(user_pin=pin, rw=False) as session:
            signer = PKCS11Signer(pkcs11_session=session, cert_label=cert_label, key_label=key_label)
            writer = IncrementalPdfFileWriter(io.BytesIO(pdf_bytes))
            output = io.BytesIO()
            signers.sign_pdf(writer, signers.PdfSignatureMetadata(field_name="DupatixDSC"), signer=signer, output=output)
            signed = output.getvalue()
            if not signed.startswith(b"%PDF-"):
                raise SigningError("Signing produced an invalid PDF")
            return signed
    except SigningError:
        raise
    except Exception as exc:
        raise SigningError("Hardware PDF signing failed; inspect local diagnostics") from exc
