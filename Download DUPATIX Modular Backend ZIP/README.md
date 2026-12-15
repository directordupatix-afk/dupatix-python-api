# DUPATIX modular Python Worker

This is a code-organization-only split of the provided working `src/entry.py`.

- `src/entry.py`: WorkerEntrypoint, URL routing
- `src/common/responses.py`: constants, CORS, JSON responses, validation
- `src/chatbot/gemini.py`: existing Gemini prompt and chat logic
- `src/hrms/auth.py`: administrator credentials, HMAC sessions
- `src/hrms/routes.py`: existing protected HRMS endpoints

## Install in GitHub
1. Extract ZIP on your computer.
2. Open the **backend** `dupatix-python-api` repository.
3. Upload the entire extracted `src` folder's contents, preserving paths, in **one commit**. Replace `src/entry.py` at the same time as adding new files.
4. Keep `wrangler.toml` unchanged (`main = "src/entry.py"`). No new secrets, D1 database, or packages are required.
5. After Cloudflare deployment, check `/api/health`, chatbot, HRMS login, eSign and DSC status.
6. If deployment fails, revert that commit to the previously working version.

## Limitations
- Python syntax validation is completed, but Cloudflare runtime deployment is not tested here.
- The existing 15-minute stateless tokens are not revocable before expiry; logout clears frontend state only.
- Login rate limiting should be enforced separately at Cloudflare edge.
- eSign activity persistence is still unavailable (503), and DSC remains disabled.
- Client-side multi-page eSign is untouched by this backend refactor.
