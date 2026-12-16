# DUPATIX USB DSC Phase 7: pairing and consent primitives

Upload `desktop_bridge/app.py`, `desktop_bridge/run.py`, `desktop_bridge/pairing.py`, `desktop_bridge/approval.py` into existing `desktop_bridge/`. The first two replace prior files. Upload `tests/test_phase7.py` into `tests/`. The included `requirements-desktop.txt` matches the existing dependency file and does not need replacing.

**This is NOT a functioning browser-to-USB signing integration.** The pairing manager and document-bound approval manager are tested internal primitives only. Native UI approval is not wired, and no browser-accessible pairing or signing endpoints exist. `/health` continues to report signing disabled. Never expose an approval route to an unpaired browser client.

Remaining: signed native installer and trusted native approval UI; browser/localhost transport design (TLS and Private Network Access); secure challenge and CSRF protection; token/PIN native UI; PDF signing and verification runtime tests with SoftHSM2; cross-platform packaging; provider integration and auditing. Do not deploy to Cloudflare or public cloud. Do not expose localhost service on 0.0.0.0.

Run tests: `python -m unittest discover -s tests -p test_phase7.py -v`.
