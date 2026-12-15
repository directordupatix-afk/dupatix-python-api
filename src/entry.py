"""DUPATIX Cloudflare Python Worker: Gemini chat 2.5.1 + HRMS admin auth.

HRMS v1 uses signed, 15-minute stateless sessions. No database is required.
Logout clears the browser token but cannot revoke a stolen token before expiry.
"""

import asyncio
import base64
import hashlib
import hmac
import json
import re
import time
from urllib.parse import urlparse

from js import AbortController, Object, fetch as js_fetch
from pyodide.ffi import to_js
from workers import Response, WorkerEntrypoint

DEFAULT_MODEL = "gemini-3.8-flash"
GEMINI_TIMEOUT_SECONDS = 25
GEMINI_OUTPUT_TOKENS = 1024
ALLOWED_ORIGIN = "https://www.dupatix.com"
MAX_MESSAGE_LENGTH = 2000
MAX_REQUEST_SIZE = 8192
HRMS_SESSION_SECONDS = 900
HRMS_MAX_REQUEST_SIZE = 4096

LANGUAGES = {
    "en": "English", "te": "Telugu", "kn": "Kannada", "hi": "Hindi",
    "bn": "Bengali", "es": "Spanish", "zh": "Simplified Chinese",
    "zh-CN": "Simplified Chinese",
}


def cors_headers(origin, hrms=False):
    headers = {"Cache-Control": "no-store", "Vary": "Origin", "X-Content-Type-Options": "nosniff"}
    if origin == ALLOWED_ORIGIN:
        headers.update({
            "Access-Control-Allow-Origin": origin,
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS" if hrms else "POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization" if hrms else "Content-Type",
        })
    return headers


def json_response(payload, status=200, origin="", hrms=False):
    return Response.json(payload, status=status, headers=cors_headers(origin, hrms))


def error_response(code, message, status, origin, hrms=False, **extra):
    return json_response(
        {"success": False, "error": {"code": code, "message": message, **extra}},
        status=status, origin=origin, hrms=hrms,
    )


def as_python(value):
    return value.to_py() if hasattr(value, "to_py") else value


def get_gemini_model(env):
    configured_model = getattr(env, "GEMINI_MODEL", None)
    if configured_model:
        model = str(configured_model).strip()
        if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", model):
            return model
        print("chat: invalid GEMINI_MODEL configuration")
        return None
    return DEFAULT_MODEL


def build_system_context(language):
    selected_language = LANGUAGES.get(language, "English")
    return (
        "You are the official DUPATIX AI Assistant "
        "for Dupatix Technologies Private Limited. "
        "Website: www.dupatix.com. "
        "Business areas include enterprise IT consulting, "
        "IT staffing, technology recruitment, "
        "cloud solutions, SAP consulting, "
        "Dupatix Academy, generative AI, "
        "retrieval-augmented generation, "
        "and enterprise AI solutions. "
        f"Respond in {selected_language}. "
        "Use professional, friendly corporate language. "
        "Keep answers concise, accurate, and helpful. "
        "For service-related questions, provide a short "
        "introduction followed by relevant information. "
        "Prefer complete sentences and short paragraphs. "
        "Avoid unnecessary long lists. "
        "For simple questions, respond in approximately "
        "50 to 100 words. "
        "For detailed questions, respond in approximately "
        "100 to 180 words when appropriate. "
        "Complete every response naturally. "
        "Do not invent company achievements, "
        "partnerships, certifications, pricing, "
        "or customer information. "
        "Do not claim access to private company records. "
        "Do not disclose confidential information. "
        "For business enquiries, direct users "
        "to the DUPATIX contact page. "
        "If information is unavailable, "
        "say so clearly. "
        "Use plain text where possible. "
        "Avoid Markdown bold markers and unnecessary "
        "special formatting."
    )


def build_gemini_payload(message, language):
    return {
        "systemInstruction": {"parts": [{"text": build_system_context(language)}]},
        "contents": [{"role": "user", "parts": [{"text": message}]}],
        "generationConfig": {"maxOutputTokens": GEMINI_OUTPUT_TOKENS, "temperature": 0.5},
    }


def admin_config(env):
    email = str(getattr(env, "HRMS_ADMIN_EMAIL", "") or "").strip().lower()
    password = str(getattr(env, "HRMS_ADMIN_PASSWORD", "") or "")
    secret = str(getattr(env, "HRMS_SESSION_SECRET", "") or "")
    ready = bool(email and password and len(secret.encode("utf-8")) >= 32)
    return email, password, secret, ready


def b64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def unb64url(value):
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def sign_token(email, secret):
    expiry = int(time.time()) + HRMS_SESSION_SECONDS
    payload = {"sub": email, "role": "admin", "exp": expiry, "iat": int(time.time())}
    encoded = b64url(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode())
    signature = b64url(hmac.new(secret.encode(), encoded.encode(), hashlib.sha256).digest())
    return encoded + "." + signature, expiry


def verify_token(token, email, secret):
    if not token or len(token) > 2048:
        return None
    try:
        encoded, signature = token.split(".")
        if not encoded or not signature:
            return None
        expected = b64url(hmac.new(secret.encode(), encoded.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(signature, expected):
            return None
        payload = json.loads(unb64url(encoded))
        now = int(time.time())
        if (payload.get("sub") != email or payload.get("role") != "admin"
                or type(payload.get("exp")) is not int
                or type(payload.get("iat")) is not int
                or not now < payload["exp"] <= now + HRMS_SESSION_SECONDS
                or payload["iat"] > now + 30):
            return None
        return payload
    except (ValueError, TypeError, KeyError, UnicodeError):
        return None


def iso_utc(timestamp):
    from datetime import datetime, timezone
    return datetime.fromtimestamp(timestamp, timezone.utc).isoformat().replace("+00:00", "Z")


def admin_user(email):
    return {"id": "dupatix-hrms-admin", "email": email, "name": "DUPATIX Administrator", "role": "admin"}


async def read_json(request, limit):
    content_type = request.headers.get("Content-Type") or ""
    if "application/json" not in content_type.lower():
        return None, ("INVALID_CONTENT_TYPE", "JSON is required", 415)
    length = request.headers.get("Content-Length")
    if length:
        try:
            size = int(length)
            if size < 0:
                return None, ("INVALID_REQUEST", "Invalid content length", 400)
            if size > limit:
                return None, ("PAYLOAD_TOO_LARGE", "Request too large", 413)
        except ValueError:
            return None, ("INVALID_REQUEST", "Invalid content length", 400)
    try:
        raw = await request.text()
        if len(raw.encode("utf-8")) > limit:
            return None, ("PAYLOAD_TOO_LARGE", "Request too large", 413)
        body = json.loads(raw)
    except (ValueError, TypeError):
        return None, ("INVALID_JSON", "Invalid JSON request", 400)
    if not isinstance(body, dict):
        return None, ("INVALID_REQUEST", "Expected a JSON object", 400)
    return body, None


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        path = urlparse(request.url).path
        method = request.method
        origin = request.headers.get("Origin") or ""
        hrms = path.startswith("/api/hrms/")

        if method == "OPTIONS":
            if (path == "/api/chat" or hrms) and origin == ALLOWED_ORIGIN:
                return Response(None, status=204, headers=cors_headers(origin, hrms))
            return error_response("FORBIDDEN", "Origin not allowed", 403, origin, hrms=hrms)

        if path == "/api/health" and method == "GET":
            return json_response({
                "success": True, "status": "online", "service": "dupatix-python-api",
                "version": "2.5.1-hrms1",
            }, origin=origin)

        if hrms:
            if origin and origin != ALLOWED_ORIGIN:
                return error_response("FORBIDDEN", "Origin not allowed", 403, origin, hrms=True)
            return await self.handle_hrms(request, path, method, origin)

        if path != "/api/chat":
            return error_response("NOT_FOUND", "Endpoint not found", 404, origin)
        if method != "POST":
            return error_response("METHOD_NOT_ALLOWED", "Use POST", 405, origin)
        if origin and origin != ALLOWED_ORIGIN:
            return error_response("FORBIDDEN", "Origin not allowed", 403, origin)
        return await self.handle_chat(request, origin)

    async def handle_hrms(self, request, path, method, origin):
        def ok(data, status=200):
            return json_response(data, status=status, origin=origin, hrms=True)

        def err(code, message, status):
            return error_response(code, message, status, origin, hrms=True)

        email, password, secret, ready = admin_config(self.env)
        if path == "/api/hrms/auth/status" and method == "GET":
            return ok({"configuredViaEnv": ready, "setupRequired": False, "provider": "cloudflare-worker"})
        if path == "/api/hrms/auth/setup":
            return err("SETUP_DISABLED", "Administrator setup is disabled in production", 403)
        if not ready:
            return err("HRMS_NOT_CONFIGURED", "HRMS authentication is not configured", 503)

        if path == "/api/hrms/auth/login" and method == "POST":
            body, problem = await read_json(request, HRMS_MAX_REQUEST_SIZE)
            if problem:
                return err(*problem)
            supplied_email = body.get("email")
            supplied_password = body.get("password")
            if (not isinstance(supplied_email, str) or not isinstance(supplied_password, str)
                    or len(supplied_email) > 254 or len(supplied_password) > 1024):
                return err("INVALID_CREDENTIALS", "Invalid email or password", 401)
            valid_email = hmac.compare_digest(supplied_email.strip().lower(), email)
            valid_password = hmac.compare_digest(supplied_password, password)
            if not (valid_email and valid_password):
                return err("INVALID_CREDENTIALS", "Invalid email or password", 401)
            token, expiry = sign_token(email, secret)
            return ok({"session": {"token": token, "expiresAt": iso_utc(expiry), "user": admin_user(email)}})

        expected_methods = {
            "/api/hrms/auth/session": "GET",
            "/api/hrms/auth/logout": "POST",
            "/api/hrms/activity": "GET",
            "/api/hrms/esign/record": "POST",
            "/api/hrms/dsc/status": "GET",
            "/api/hrms/dsc/sign": "POST",
            "/api/hrms/dsc/verify": "POST",
        }
        if path not in expected_methods:
            return err("NOT_FOUND", "Endpoint not found", 404)
        if method != expected_methods[path]:
            return err("METHOD_NOT_ALLOWED", "Method not allowed", 405)
        auth = request.headers.get("Authorization") or ""
        token = auth[7:].strip() if auth.startswith("Bearer ") else ""
        payload = verify_token(token, email, secret)
        if payload is None:
            return err("UNAUTHORIZED", "Admin session is missing or expired", 401)

        if path == "/api/hrms/auth/session":
            return ok({"authenticated": True, "user": admin_user(email), "expiresAt": iso_utc(payload["exp"])})
        if path == "/api/hrms/auth/logout":
            # Stateless sessions cannot be revoked without a shared store.
            return ok({"success": True})
        if path == "/api/hrms/activity":
            return ok({"activities": []})
        if path == "/api/hrms/esign/record":
            return err("STORAGE_NOT_CONFIGURED", "Persistent activity history is not configured", 503)
        if path == "/api/hrms/dsc/status":
            return ok({"configured": False, "certificates": [], "message": "Digital certificate signing is not configured yet."})
        if path in ("/api/hrms/dsc/sign", "/api/hrms/dsc/verify"):
            return err("DSC_NOT_CONFIGURED", "Digital certificate signing is not configured yet", 503)
        return err("NOT_FOUND", "Endpoint not found", 404)

    async def handle_chat(self, request, origin):
        try:
            body, problem = await read_json(request, MAX_REQUEST_SIZE)
            if problem:
                return error_response(problem[0], problem[1], problem[2], origin)
            message = body.get("message", "")
            language = body.get("language", "en")
            if not isinstance(message, str):
                return error_response("INVALID_MESSAGE", "Message must be text", 400, origin)
            message = message.strip()
            if not (1 <= len(message) <= MAX_MESSAGE_LENGTH):
                return error_response("INVALID_MESSAGE", "Message must contain 1-2000 characters", 400, origin)
            if not isinstance(language, str) or language not in LANGUAGES:
                language = "en"

            api_key = getattr(self.env, "GEMINI_API_KEY", None)
            if not api_key:
                print("chat: missing Gemini API secret")
                return error_response("AI_NOT_CONFIGURED", "AI service is not configured", 503, origin)
            model = get_gemini_model(self.env)
            if not model:
                return error_response("AI_MODEL_CONFIG_ERROR", "AI model configuration is invalid", 503, origin)

            gemini_url = "https://generativelanguage.googleapis.com/" + f"v1beta/models/{model}:generateContent"
            controller = AbortController.new()
            options = to_js({
                "method": "POST",
                "headers": {"Content-Type": "application/json", "x-goog-api-key": str(api_key)},
                "body": json.dumps(build_gemini_payload(message, language)),
            }, dict_converter=Object.fromEntries)
            options.signal = controller.signal
            started = time.monotonic()
            try:
                upstream = await asyncio.wait_for(js_fetch(gemini_url, options), timeout=GEMINI_TIMEOUT_SECONDS)
            except asyncio.TimeoutError:
                controller.abort()
                print(f"chat: Gemini request timeout after {GEMINI_TIMEOUT_SECONDS}s")
                return error_response("AI_TIMEOUT", f"The Gemini request timed out after {GEMINI_TIMEOUT_SECONDS} seconds. Please try again.", 504, origin, retryable=True)
            except Exception as exc:
                print(f"chat: Gemini transport failure type={type(exc).__name__}")
                return error_response("AI_UPSTREAM_ERROR", "AI service is temporarily unavailable", 502, origin, retryable=True)

            elapsed_ms = round((time.monotonic() - started) * 1000)
            print(f"chat: model={model} upstream_status={upstream.status} elapsed_ms={elapsed_ms}")
            if not upstream.ok:
                if upstream.status == 400:
                    return error_response("AI_BAD_REQUEST", "Gemini rejected the request.", 502, origin)
                if upstream.status in (401, 403):
                    return error_response("AI_AUTH_ERROR", "Gemini API authorization failed.", 502, origin)
                if upstream.status == 404:
                    return error_response("AI_MODEL_UNAVAILABLE", "The configured Gemini model is unavailable.", 502, origin)
                if upstream.status == 429:
                    return error_response("AI_QUOTA_LIMIT", "Gemini API quota has been reached. Please try again later.", 503, origin, retryable=True)
                if upstream.status in (500, 502, 503, 504):
                    return error_response("AI_UPSTREAM_ERROR", "Gemini is temporarily unavailable. Please try again shortly.", 503, origin, retryable=True)
                return error_response("AI_UPSTREAM_ERROR", "Gemini returned an unexpected error.", 502, origin)

            try:
                result = as_python(await asyncio.wait_for(upstream.json(), timeout=3))
                if not isinstance(result, dict):
                    raise ValueError("Invalid response structure")
                candidates = result.get("candidates", [])
                if not candidates:
                    raise ValueError("No candidates")
                candidate = candidates[0]
                finish_reason = candidate.get("finishReason", "")
                parts = candidate.get("content", {}).get("parts", [])
                reply = "\n".join(part.get("text", "") for part in parts if isinstance(part, dict) and not part.get("thought", False) and isinstance(part.get("text"), str)).strip()
            except Exception as exc:
                print(f"chat: Gemini response parsing failure type={type(exc).__name__}")
                return error_response("AI_INVALID_RESPONSE", "Gemini returned an invalid response.", 502, origin, retryable=True)
            print(f"chat: finish_reason={finish_reason}")
            if finish_reason == "MAX_TOKENS":
                print("chat: Gemini reached output token limit")
                return error_response("AI_RESPONSE_TRUNCATED", "The AI response was incomplete. Please try a shorter question.", 502, origin, retryable=True)
            if finish_reason not in ("STOP", ""):
                print("chat: Gemini did not finish normally")
                return error_response("AI_INCOMPLETE_RESPONSE", "Gemini could not complete this response. Please try again.", 502, origin, retryable=True)
            if not reply:
                print("chat: empty Gemini response")
                return error_response("AI_EMPTY_RESPONSE", "Gemini returned no answer for this question.", 502, origin, retryable=True)
            return json_response({"success": True, "reply": reply, "language": language}, origin=origin)
        except Exception as exc:
            print(f"chat: unexpected backend failure type={type(exc).__name__}")
            return error_response("AI_UNAVAILABLE", "The backend could not process this request. Please try again.", 503, origin, retryable=True)
