import json
from urllib.parse import urlparse

from workers import WorkerEntrypoint, Response
from js import fetch as js_fetch, Object
from pyodide.ffi import to_js

# Use a Gemini model that is enabled for your Google AI project.
# Update this identifier if your project does not support it.
MODEL = "gemini-3.8-flash"
GEMINI_URL = (
    "https://generativelanguage.googleapis.com/"
    f"v1beta/models/{MODEL}:generateContent"
)
ALLOWED_ORIGIN = "https://www.dupatix.com"
LANGUAGES = {
    "en": "English",
    "te": "Telugu",
    "kn": "Kannada",
    "hi": "Hindi",
    "bn": "Bengali",
    "es": "Spanish",
    "zh": "Simplified Chinese",
    "zh-CN": "Simplified Chinese",
}


def cors_headers(origin):
    headers = {
        "Content-Type": "application/json",
        "Cache-Control": "no-store",
        "Vary": "Origin",
    }
    if origin == ALLOWED_ORIGIN:
        headers["Access-Control-Allow-Origin"] = origin
        headers["Access-Control-Allow-Methods"] = "POST, OPTIONS"
        headers["Access-Control-Allow-Headers"] = "Content-Type"
    return headers


def json_response(data, status=200, origin=""):
    return Response.json(data, status=status, headers=cors_headers(origin))


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        path = urlparse(request.url).path
        method = request.method
        origin = request.headers.get("Origin") or ""

        if method == "OPTIONS":
            if path == "/api/chat" and origin == ALLOWED_ORIGIN:
                return Response("", status=204, headers=cors_headers(origin))
            return json_response({
                "success": False,
                "error": {"code": "FORBIDDEN", "message": "Origin not allowed"}
            }, 403, origin)

        if path == "/api/health" and method == "GET":
            return json_response({
                "success": True,
                "status": "online",
                "service": "dupatix-python-api",
                "version": "2.2.0"
            }, origin=origin)

        if path != "/api/chat":
            return json_response({
                "success": False,
                "error": {"code": "NOT_FOUND", "message": "Endpoint not found"}
            }, 404, origin)

        if method != "POST":
            return json_response({
                "success": False,
                "error": {"code": "METHOD_NOT_ALLOWED", "message": "Use POST"}
            }, 405, origin)

        # CORS is a browser policy, not authentication or bot protection.
        if origin and origin != ALLOWED_ORIGIN:
            return json_response({
                "success": False,
                "error": {"code": "FORBIDDEN", "message": "Origin not allowed"}
            }, 403, origin)

        try:
            content_type = request.headers.get("Content-Type") or ""
            if "application/json" not in content_type.lower():
                return json_response({
                    "success": False,
                    "error": {"code": "INVALID_CONTENT_TYPE", "message": "JSON is required"}
                }, 415, origin)

            # Reject oversized payloads before parsing when size is provided.
            content_length = request.headers.get("Content-Length")
            if content_length and int(content_length) > 8192:
                return json_response({
                    "success": False,
                    "error": {"code": "PAYLOAD_TOO_LARGE", "message": "Request too large"}
                }, 413, origin)

            body = await request.json()
            if not isinstance(body, dict):
                raise ValueError("Invalid request")

            message = body.get("message", "")
            language = body.get("language", "en")
            if not isinstance(message, str):
                raise ValueError("Invalid message")
            message = message.strip()
            if not message or len(message) > 2000:
                return json_response({
                    "success": False,
                    "error": {
                        "code": "INVALID_MESSAGE",
                        "message": "Message must contain 1-2000 characters"
                    }
                }, 400, origin)
            if not isinstance(language, str) or language not in LANGUAGES:
                language = "en"

            # Enforce the Cloudflare rate-limiter binding before Gemini usage.
            # The limit is approximate and scoped per Cloudflare location.
            visitor_ip = request.headers.get("CF-Connecting-IP") or "unknown"
            limiter = self.env.GEMINI_RATE_LIMITER
            limit_options = to_js(
                {"key": f"gemini:{visitor_ip}"},
                dict_converter=Object.fromEntries,
            )
            limit_result = await limiter.limit(limit_options)
            if not limit_result.success:
                return json_response({
                    "success": False,
                    "error": {
                        "code": "RATE_LIMITED",
                        "message": "You have reached the temporary AI request limit. Please try again in approximately one minute. Meanwhile, you can explore our quick questions for instant answers.",
                        "retryable": True,
                        "retry_after_seconds": 60
                    }
                }, 429, origin)

            api_key = getattr(self.env, "GEMINI_API_KEY", None)
            if not api_key:
                return json_response({
                    "success": False,
                    "error": {
                        "code": "AI_NOT_CONFIGURED",
                        "message": "AI service is not configured"
                    }
                }, 503, origin)

            prompt = f"""You are Dupatix AI Assistant.
Company: Dupatix Technologies Private Limited.
Website: www.dupatix.com
Business areas:
- Enterprise IT consulting
- IT staffing
- Technology recruitment
- Cloud solutions
- SAP consulting
- Dupatix Academy
- Generative AI
- Retrieval-Augmented Generation (RAG)
- Enterprise AI solutions
Respond in {LANGUAGES[language]}.
Instructions:
1. Use professional corporate language.
2. Keep responses concise and helpful.
3. Do not invent company achievements or partnerships.
4. Do not claim access to private company records.
5. Do not disclose confidential information.
6. For business enquiries, direct users to the contact page.
7. If information is unavailable, say so clearly.
User question:
{message}
"""
            payload = {
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"maxOutputTokens": 600, "temperature": 0.5},
            }
            options = to_js({
                "method": "POST",
                "headers": {
                    "Content-Type": "application/json",
                    "x-goog-api-key": str(api_key),
                },
                "body": json.dumps(payload),
            }, dict_converter=Object.fromEntries)
            upstream = await js_fetch(GEMINI_URL, options)
            if not upstream.ok:
                return json_response({
                    "success": False,
                    "error": {
                        "code": "AI_UPSTREAM_ERROR",
                        "message": "AI service is temporarily unavailable"
                    }
                }, 502, origin)

            result = await upstream.json()
            result = result.to_py() if hasattr(result, "to_py") else result
            candidates = result.get("candidates", [])
            if not candidates:
                raise ValueError("No AI response")
            parts = candidates[0].get("content", {}).get("parts", [])
            reply = "\n".join(
                part.get("text", "") for part in parts if isinstance(part, dict)
            ).strip()
            if not reply:
                raise ValueError("Empty AI response")
            return json_response({
                "success": True,
                "reply": reply,
                "language": language
            }, origin=origin)
        except Exception:
            return json_response({
                "success": False,
                "error": {
                    "code": "AI_UNAVAILABLE",
                    "message": "Unable to process your request"
                }
            }, 503, origin)
