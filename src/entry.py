"""Dupatix Cloudflare Python Worker: Gemini chat with bounded upstream latency.""" 

import asyncio
import json
import time
from urllib.parse import urlparse

from js import AbortController, Object, fetch as js_fetch
from pyodide.ffi import to_js
from workers import Response, WorkerEntrypoint

# Set GEMINI_MODEL as a non-secret Worker variable after verifying model availability.
DEFAULT_MODEL = "gemini-3.8-flash"
GEMINI_TIMEOUT_SECONDS = 25
ALLOWED_ORIGIN = "https://www.dupatix.com"
LANGUAGES = {
    "en": "English", "te": "Telugu", "kn": "Kannada",
    "hi": "Hindi", "bn": "Bengali", "es": "Spanish",
    "zh": "Simplified Chinese", "zh-CN": "Simplified Chinese",
}


def cors_headers(origin):
    headers = {"Cache-Control": "no-store", "Vary": "Origin"}
    if origin == ALLOWED_ORIGIN:
        headers.update({
            "Access-Control-Allow-Origin": origin,
            "Access-Control-Allow-Methods": "POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type",
        })
    return headers


def json_response(payload, status=200, origin=""):
    return Response.json(payload, status=status, headers=cors_headers(origin))


def error_response(code, message, status, origin, **extra):
    return json_response({
        "success": False,
        "error": {"code": code, "message": message, **extra},
    }, status, origin)


def as_python(value):
    return value.to_py() if hasattr(value, "to_py") else value


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        path = urlparse(request.url).path
        method = request.method
        origin = request.headers.get("Origin") or ""

        if method == "OPTIONS":
            if path == "/api/chat" and origin == ALLOWED_ORIGIN:
                # 204 must have no body, including no empty-string body.
                return Response(None, status=204, headers=cors_headers(origin))
            return error_response("FORBIDDEN", "Origin not allowed", 403, origin)

        if path == "/api/health" and method == "GET":
            return json_response({
                "success": True, "status": "online",
                "service": "dupatix-python-api", "version": "2.4.0",
            }, origin=origin)

        if path != "/api/chat":
            return error_response("NOT_FOUND", "Endpoint not found", 404, origin)
        if method != "POST":
            return error_response("METHOD_NOT_ALLOWED", "Use POST", 405, origin)
        if origin and origin != ALLOWED_ORIGIN:
            return error_response("FORBIDDEN", "Origin not allowed", 403, origin)

        try:
            content_type = request.headers.get("Content-Type") or ""
            if "application/json" not in content_type.lower():
                return error_response("INVALID_CONTENT_TYPE", "JSON is required", 415, origin)

            length = request.headers.get("Content-Length")
            if length:
                try:
                    if int(length) > 8192:
                        return error_response("PAYLOAD_TOO_LARGE", "Request too large", 413, origin)
                except ValueError:
                    return error_response("INVALID_REQUEST", "Invalid content length", 400, origin)

            try:
                body = as_python(await request.json())
            except Exception:
                return error_response("INVALID_JSON", "Invalid JSON request", 400, origin)
            if not isinstance(body, dict):
                return error_response("INVALID_REQUEST", "Expected a JSON object", 400, origin)

            message = body.get("message", "")
            language = body.get("language", "en")
            if not isinstance(message, str) or not 1 <= len(message.strip()) <= 2000:
                return error_response(
                    "INVALID_MESSAGE", "Message must contain 1-2000 characters", 400, origin
                )
            message = message.strip()
            if not isinstance(language, str) or language not in LANGUAGES:
                language = "en"

            api_key = getattr(self.env, "GEMINI_API_KEY", None)
            if not api_key:
                print("chat: missing Gemini secret")
                return error_response("AI_NOT_CONFIGURED", "AI service is not configured", 503, origin)

            model = getattr(self.env, "GEMINI_MODEL", None) or DEFAULT_MODEL
            url = (
                "https://generativelanguage.googleapis.com/"
                f"v1beta/models/{model}:generateContent"
            )
            system_context = (
                "You are Dupatix AI Assistant for Dupatix Technologies Private Limited "
                "(www.dupatix.com). Business areas: enterprise IT consulting, IT staffing, "
                "technology recruitment, cloud solutions, SAP consulting, Dupatix Academy, "
                "generative AI, retrieval-augmented generation (RAG), and enterprise AI. "
                f"Respond in {LANGUAGES[language]}. Be concise, professional, and helpful. "
                "Do not invent company achievements, partnerships, or access to private records. "
                "Do not disclose confidential information. Direct business enquiries to the contact page. "
                "If information is unavailable, say so clearly."
            )
            payload = {
                "systemInstruction": {"parts": [{"text": system_context}]},
                "contents": [{"role": "user", "parts": [{"text": message}]}],
                "generationConfig": {"maxOutputTokens": 1024, "temperature": 0.5},
            }
            controller = AbortController.new()
            options = to_js({
                "method": "POST",
                "headers": {
                    "Content-Type": "application/json",
                    "x-goog-api-key": str(api_key),
                },
                "body": json.dumps(payload),
            }, dict_converter=Object.fromEntries)
            options.signal = controller.signal
            started = time.monotonic()
            try:
                upstream = await asyncio.wait_for(
                    js_fetch(url, options), timeout=GEMINI_TIMEOUT_SECONDS
                )
            except asyncio.TimeoutError:
                controller.abort()
                print(f"chat: upstream timeout after {GEMINI_TIMEOUT_SECONDS}s")
                return error_response(
                    "AI_TIMEOUT", f"The Gemini request timed out after {GEMINI_TIMEOUT_SECONDS} seconds. Please try again.",
                    504, origin, retryable=True,
                )
            except Exception as exc:
                # Log only exception type, never request text, headers, or secrets.
                print(f"chat: upstream transport failure type={type(exc).__name__}")
                return error_response("AI_UPSTREAM_ERROR", "AI service is temporarily unavailable", 502, origin)

            elapsed_ms = round((time.monotonic() - started) * 1000)
            print(f"chat: upstream_status={upstream.status} elapsed_ms={elapsed_ms}")
            if not upstream.ok:
                if upstream.status == 400:
                    return error_response("AI_BAD_REQUEST", "Gemini rejected the request. Please check the selected model and API configuration.", 502, origin)
                if upstream.status in (401, 403):
                    return error_response("AI_AUTH_ERROR", "Gemini API authorization failed. Please check the backend API key permissions.", 502, origin)
                if upstream.status == 429:
                    return error_response(
                        "AI_QUOTA_LIMIT", "Google Gemini quota has been reached. Please try again after the quota resets.",
                        503, origin,
                    )
                if upstream.status == 404:
                    return error_response(
                        "AI_MODEL_UNAVAILABLE", "The configured Gemini model was not found or is unavailable for this API.", 502, origin,
                    )
                return error_response(
                    "AI_UPSTREAM_ERROR", f"Gemini returned HTTP {upstream.status}. Please check backend logs.", 502, origin
                )

            try:
                result = as_python(await asyncio.wait_for(upstream.json(), timeout=3))
                candidates = result.get("candidates", [])
                finish_reason = candidates[0].get("finishReason", "") if candidates else ""

if finish_reason == "MAX_TOKENS":
    print("chat: Gemini response reached output token limit")
    return error_response(
        "AI_RESPONSE_TRUNCATED",
        "The AI response was incomplete. Please try a shorter question.",
        502,
        origin,
        retryable=True,
    )
                parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
                reply = "\n".join(
                    part.get("text", "") for part in parts if isinstance(part, dict)
                ).strip()
            except (asyncio.TimeoutError, Exception) as exc:
                print(f"chat: response parsing failure type={type(exc).__name__}")
                return error_response("AI_INVALID_RESPONSE", "Gemini returned a response that could not be processed.", 502, origin)
            if not reply:
                print("chat: empty Gemini response")
                return error_response("AI_EMPTY_RESPONSE", "Gemini returned no answer for this question.", 502, origin)
            return json_response({"success": True, "reply": reply, "language": language}, origin=origin)

        except Exception as exc:
            # Unexpected failures are logged by type only, not confidential content.
            print(f"chat: unexpected failure type={type(exc).__name__}")
            return error_response("AI_UNAVAILABLE", "The backend could not process this request. Please check Cloudflare logs.", 503, origin)
