"""
DUPATIX Cloudflare Python Worker
Gemini AI Chatbot Backend

Version: 2.5.0

Features:
- Gemini API integration
- Configurable Gemini model
- 25-second upstream timeout
- Improved response completeness
- Output truncation detection
- Multilingual responses
- CORS protection
- Request validation
- Optional Cloudflare rate limiting
- Secure error handling
"""

import asyncio
import json
import re
import time

from urllib.parse import urlparse

from js import AbortController, Object, fetch as js_fetch
from pyodide.ffi import to_js
from workers import Response, WorkerEntrypoint


# ============================================================
# CONFIGURATION
# ============================================================

DEFAULT_MODEL = "gemini-3.8-flash"

GEMINI_TIMEOUT_SECONDS = 25
GEMINI_OUTPUT_TOKENS = 1024

ALLOWED_ORIGIN = "https://www.dupatix.com"

MAX_MESSAGE_LENGTH = 2000
MAX_REQUEST_SIZE = 8192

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


# ============================================================
# RESPONSE HELPERS
# ============================================================

def cors_headers(origin):

    headers = {
        "Cache-Control": "no-store",
        "Vary": "Origin",
    }

    if origin == ALLOWED_ORIGIN:

        headers.update({
            "Access-Control-Allow-Origin": origin,
            "Access-Control-Allow-Methods": "POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type",
        })

    return headers


def json_response(payload, status=200, origin=""):

    return Response.json(
        payload,
        status=status,
        headers=cors_headers(origin),
    )


def error_response(
    code,
    message,
    status,
    origin,
    **extra
):

    return json_response(
        {
            "success": False,
            "error": {
                "code": code,
                "message": message,
                **extra,
            },
        },
        status=status,
        origin=origin,
    )


def as_python(value):

    if hasattr(value, "to_py"):
        return value.to_py()

    return value


# ============================================================
# GEMINI CONFIGURATION
# ============================================================

def get_gemini_model(env):

    configured_model = getattr(
        env,
        "GEMINI_MODEL",
        None,
    )

    if configured_model:

        model = str(configured_model).strip()

        if re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}",
            model,
        ):
            return model

        print("chat: invalid GEMINI_MODEL configuration")
        return None

    return DEFAULT_MODEL


def build_system_context(language):

    selected_language = LANGUAGES.get(
        language,
        "English",
    )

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
        "systemInstruction": {
            "parts": [
                {
                    "text": build_system_context(language)
                }
            ]
        },

        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": message
                    }
                ],
            }
        ],

        "generationConfig": {
            "maxOutputTokens": GEMINI_OUTPUT_TOKENS,
            "temperature": 0.5,
        },
    }


# ============================================================
# CLOUDFLARE WORKER
# ============================================================

class Default(WorkerEntrypoint):

    async def fetch(self, request):

        path = urlparse(request.url).path

        method = request.method

        origin = request.headers.get("Origin") or ""

        # ----------------------------------------------------
        # CORS PREFLIGHT
        # ----------------------------------------------------

        if method == "OPTIONS":

            if (
                path == "/api/chat"
                and origin == ALLOWED_ORIGIN
            ):

                return Response(
                    None,
                    status=204,
                    headers=cors_headers(origin),
                )

            return error_response(
                "FORBIDDEN",
                "Origin not allowed",
                403,
                origin,
            )

        # ----------------------------------------------------
        # HEALTH ENDPOINT
        # ----------------------------------------------------

        if path == "/api/health" and method == "GET":

            return json_response(
                {
                    "success": True,
                    "status": "online",
                    "service": "dupatix-python-api",
                    "version": "2.5.0",
                },
                origin=origin,
            )

        # ----------------------------------------------------
        # ROUTE VALIDATION
        # ----------------------------------------------------

        if path != "/api/chat":

            return error_response(
                "NOT_FOUND",
                "Endpoint not found",
                404,
                origin,
            )

        if method != "POST":

            return error_response(
                "METHOD_NOT_ALLOWED",
                "Use POST",
                405,
                origin,
            )

        # ----------------------------------------------------
        # ORIGIN VALIDATION
        # ----------------------------------------------------

        if origin and origin != ALLOWED_ORIGIN:

            return error_response(
                "FORBIDDEN",
                "Origin not allowed",
                403,
                origin,
            )

        # ----------------------------------------------------
        # MAIN CHAT PROCESSING
        # ----------------------------------------------------

        try:

            content_type = (
                request.headers.get("Content-Type") or ""
            )

            if "application/json" not in content_type.lower():

                return error_response(
                    "INVALID_CONTENT_TYPE",
                    "JSON is required",
                    415,
                    origin,
                )

            # ------------------------------------------------
            # REQUEST SIZE VALIDATION
            # ------------------------------------------------

            length = request.headers.get("Content-Length")

            if length:

                try:

                    content_length = int(length)

                    if content_length < 0:

                        return error_response(
                            "INVALID_REQUEST",
                            "Invalid content length",
                            400,
                            origin,
                        )

                    if content_length > MAX_REQUEST_SIZE:

                        return error_response(
                            "PAYLOAD_TOO_LARGE",
                            "Request too large",
                            413,
                            origin,
                        )

                except ValueError:

                    return error_response(
                        "INVALID_REQUEST",
                        "Invalid content length",
                        400,
                        origin,
                    )

            # ------------------------------------------------
            # JSON PARSING
            # ------------------------------------------------

            try:

                raw_body = await request.text()

                if len(raw_body.encode("utf-8")) > MAX_REQUEST_SIZE:

                    return error_response(
                        "PAYLOAD_TOO_LARGE",
                        "Request too large",
                        413,
                        origin,
                    )

                body = json.loads(raw_body)

            except (ValueError, TypeError):

                return error_response(
                    "INVALID_JSON",
                    "Invalid JSON request",
                    400,
                    origin,
                )

            if not isinstance(body, dict):

                return error_response(
                    "INVALID_REQUEST",
                    "Expected a JSON object",
                    400,
                    origin,
                )

            # ------------------------------------------------
            # MESSAGE VALIDATION
            # ------------------------------------------------

            message = body.get("message", "")

            language = body.get("language", "en")

            if not isinstance(message, str):

                return error_response(
                    "INVALID_MESSAGE",
                    "Message must be text",
                    400,
                    origin,
                )

            message = message.strip()

            if not (
                1 <= len(message) <= MAX_MESSAGE_LENGTH
            ):

                return error_response(
                    "INVALID_MESSAGE",
                    "Message must contain 1-2000 characters",
                    400,
                    origin,
                )

            if (
                not isinstance(language, str)
                or language not in LANGUAGES
            ):

                language = "en"

            # ------------------------------------------------
            # RATE LIMITER
            # ------------------------------------------------

            limiter = getattr(
                self.env,
                "GEMINI_RATE_LIMITER",
                None,
            )

            if limiter is not None:

                visitor_ip = (
                    request.headers.get("CF-Connecting-IP")
                    or "unknown"
                )

                limit_options = to_js(
                    {
                        "key": f"gemini:{visitor_ip}"
                    },
                    dict_converter=Object.fromEntries,
                )

                try:

                    limit_result = await limiter.limit(
                        limit_options
                    )

                    if not limit_result.success:

                        return error_response(
                            "RATE_LIMITED",
                            (
                                "You have reached the temporary "
                                "AI request limit. Please try "
                                "again in approximately one minute."
                            ),
                            429,
                            origin,
                            retryable=True,
                            retry_after_seconds=60,
                        )

                except Exception as exc:

                    print(
                        "chat: rate limiter failure "
                        f"type={type(exc).__name__}"
                    )

                    return error_response(
                        "RATE_LIMITER_UNAVAILABLE",
                        "Chat service is temporarily unavailable",
                        503,
                        origin,
                        retryable=True,
                    )

            # ------------------------------------------------
            # GEMINI API KEY
            # ------------------------------------------------

            api_key = getattr(
                self.env,
                "GEMINI_API_KEY",
                None,
            )

            if not api_key:

                print("chat: missing Gemini API secret")

                return error_response(
                    "AI_NOT_CONFIGURED",
                    "AI service is not configured",
                    503,
                    origin,
                )

            # ------------------------------------------------
            # GEMINI MODEL
            # ------------------------------------------------

            model = get_gemini_model(self.env)

            if not model:

                return error_response(
                    "AI_MODEL_CONFIG_ERROR",
                    "AI model configuration is invalid",
                    503,
                    origin,
                )

            gemini_url = (
                "https://generativelanguage.googleapis.com/"
                f"v1beta/models/{model}:generateContent"
            )

            # ------------------------------------------------
            # GEMINI PAYLOAD
            # ------------------------------------------------

            payload = build_gemini_payload(
                message,
                language,
            )

            controller = AbortController.new()

            options = to_js(
                {
                    "method": "POST",

                    "headers": {
                        "Content-Type": "application/json",
                        "x-goog-api-key": str(api_key),
                    },

                    "body": json.dumps(payload),
                },
                dict_converter=Object.fromEntries,
            )

            options.signal = controller.signal

            started = time.monotonic()

            # ------------------------------------------------
            # GEMINI REQUEST
            # ------------------------------------------------

            try:

                upstream = await asyncio.wait_for(
                    js_fetch(gemini_url, options),
                    timeout=GEMINI_TIMEOUT_SECONDS,
                )

            except asyncio.TimeoutError:

                controller.abort()

                print(
                    "chat: Gemini request timeout "
                    f"after {GEMINI_TIMEOUT_SECONDS}s"
                )

                return error_response(
                    "AI_TIMEOUT",
                    (
                        "The Gemini request timed out after "
                        f"{GEMINI_TIMEOUT_SECONDS} seconds. "
                        "Please try again."
                    ),
                    504,
                    origin,
                    retryable=True,
                )

            except Exception as exc:

                print(
                    "chat: Gemini transport failure "
                    f"type={type(exc).__name__}"
                )

                return error_response(
                    "AI_UPSTREAM_ERROR",
                    "AI service is temporarily unavailable",
                    502,
                    origin,
                    retryable=True,
                )

            elapsed_ms = round(
                (time.monotonic() - started) * 1000
            )

            print(
                f"chat: model={model} "
                f"upstream_status={upstream.status} "
                f"elapsed_ms={elapsed_ms}"
            )

            # ------------------------------------------------
            # GEMINI HTTP ERRORS
            # ------------------------------------------------

            if not upstream.ok:

                if upstream.status == 400:

                    return error_response(
                        "AI_BAD_REQUEST",
                        "Gemini rejected the request.",
                        502,
                        origin,
                    )

                if upstream.status in (401, 403):

                    return error_response(
                        "AI_AUTH_ERROR",
                        "Gemini API authorization failed.",
                        502,
                        origin,
                    )

                if upstream.status == 404:

                    return error_response(
                        "AI_MODEL_UNAVAILABLE",
                        "The configured Gemini model is unavailable.",
                        502,
                        origin,
                    )

                if upstream.status == 429:

                    return error_response(
                        "AI_QUOTA_LIMIT",
                        (
                            "Gemini API quota has been reached. "
                            "Please try again later."
                        ),
                        503,
                        origin,
                        retryable=True,
                    )

                if upstream.status in (500, 502, 503, 504):

                    return error_response(
                        "AI_UPSTREAM_ERROR",
                        (
                            "Gemini is temporarily unavailable. "
                            "Please try again shortly."
                        ),
                        503,
                        origin,
                        retryable=True,
                    )

                return error_response(
                    "AI_UPSTREAM_ERROR",
                    "Gemini returned an unexpected error.",
                    502,
                    origin,
                )

            # ------------------------------------------------
            # PARSE GEMINI RESPONSE
            # ------------------------------------------------

            try:

                result = as_python(
                    await asyncio.wait_for(
                        upstream.json(),
                        timeout=3,
                    )
                )

                if not isinstance(result, dict):
                    raise ValueError("Invalid response structure")

                candidates = result.get("candidates", [])

                if not candidates:
                    raise ValueError("No candidates")

                candidate = candidates[0]

                finish_reason = candidate.get(
                    "finishReason",
                    "",
                )

                content = candidate.get(
                    "content",
                    {},
                )

                parts = content.get(
                    "parts",
                    [],
                )

                reply = "\n".join(
                    part.get("text", "")
                    for part in parts
                    if isinstance(part, dict)
                    and not part.get("thought", False)
                    and isinstance(part.get("text"), str)
                ).strip()

            except Exception as exc:

                print(
                    "chat: Gemini response parsing failure "
                    f"type={type(exc).__name__}"
                )

                return error_response(
                    "AI_INVALID_RESPONSE",
                    "Gemini returned an invalid response.",
                    502,
                    origin,
                    retryable=True,
                )

            # ------------------------------------------------
            # RESPONSE COMPLETENESS CHECK
            # ------------------------------------------------

            print(
                f"chat: finish_reason={finish_reason}"
            )

            if finish_reason == "MAX_TOKENS":

                print(
                    "chat: Gemini reached output token limit"
                )

                return error_response(
                    "AI_RESPONSE_TRUNCATED",
                    (
                        "The AI response was incomplete. "
                        "Please try a shorter question."
                    ),
                    502,
                    origin,
                    retryable=True,
                )

            if finish_reason not in ("STOP", ""):

                print(
                    "chat: Gemini did not finish normally"
                )

                return error_response(
                    "AI_INCOMPLETE_RESPONSE",
                    (
                        "Gemini could not complete this response. "
                        "Please try again."
                    ),
                    502,
                    origin,
                    retryable=True,
                )

            # ------------------------------------------------
            # EMPTY RESPONSE CHECK
            # ------------------------------------------------

            if not reply:

                print("chat: empty Gemini response")

                return error_response(
                    "AI_EMPTY_RESPONSE",
                    (
                        "Gemini returned no answer "
                        "for this question."
                    ),
                    502,
                    origin,
                    retryable=True,
                )

            # ------------------------------------------------
            # SUCCESS RESPONSE
            # ------------------------------------------------

            return json_response(
                {
                    "success": True,
                    "reply": reply,
                    "language": language,
                },
                origin=origin,
            )

        # ----------------------------------------------------
        # UNEXPECTED BACKEND ERRORS
        # ----------------------------------------------------

        except Exception as exc:

            print(
                "chat: unexpected backend failure "
                f"type={type(exc).__name__}"
            )

            return error_response(
                "AI_UNAVAILABLE",
                (
                    "The backend could not process "
                    "this request. Please try again."
                ),
                503,
                origin,
                retryable=True,
            )
