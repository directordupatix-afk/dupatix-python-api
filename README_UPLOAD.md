# DUPATIX USB DSC Phase 8: native consent UI foundation

Upload the three **new** files to your existing repository `desktop_bridge/`:
- `native_ui.py`
- `pin_prompt.py`
- `native_workflow.py`

Upload `tests/test_native_workflow.py` to existing `tests/`.

The included `desktop_bridge/approval.py` is a test fixture copy of the Phase 7 approval implementation. **Do not replace your existing approval.py** with it. The real Phase 7 file remains in your repository.

This package provides a Tkinter desktop pairing display, per-document approval dialog, local masked PIN prompt, and a native-only coordinator that can call the previously uploaded `bridge/pdf_signer.py` function when explicitly wired. It does **not** add a browser API, native installer, certificate selector UI, USB token detection, secure pairing transport, or PDF download workflow.

The unit tests use a **mock signer**. They do not produce a real cryptographic PDF signature. PIN is handled in local process memory; Python cannot guarantee immediate zeroization of immutable strings. For production, consider token middleware PIN dialogs or native secure buffers.

Do not deploy this desktop code to Cloudflare or a public server. A desktop GUI requires a local interactive OS session; cloud execution cannot show a user approval dialog.

Run `python -m unittest discover -s tests -p test_native_workflow.py -v` in a development environment. This package was tested against the Phase 7 approval contract.
