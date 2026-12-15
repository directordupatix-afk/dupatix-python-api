import asyncio
import json
import re
import time
from js import AbortController, Object, fetch as js_fetch
from pyodide.ffi import to_js
from common.responses import (
    DEFAULT_MODEL, GEMINI_TIMEOUT_SECONDS, GEMINI_OUTPUT_TOKENS,
    MAX_REQUEST_SIZE, MAX_MESSAGE_LENGTH, LANGUAGES, error_response,
    json_response, read_json,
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
    return {"systemInstruction":{"parts":[{"text":build_system_context(language)}]},"contents":[{"role":"user","parts":[{"text":message}]}],"generationConfig":{"maxOutputTokens":GEMINI_OUTPUT_TOKENS,"temperature":0.5}}

async def handle_chat(worker, request, origin):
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
        api_key = getattr(worker.env, "GEMINI_API_KEY", None)
        if not api_key:
            print("chat: missing Gemini API secret")
            return error_response("AI_NOT_CONFIGURED", "AI service is not configured", 503, origin)
        model = get_gemini_model(worker.env)
        if not model:
            return error_response("AI_MODEL_CONFIG_ERROR", "AI model configuration is invalid", 503, origin)
        gemini_url = "https://generativelanguage.googleapis.com/" + f"v1beta/models/{model}:generateContent"
        controller = AbortController.new()
        options = to_js({"method":"POST","headers":{"Content-Type":"application/json","x-goog-api-key":str(api_key)},"body":json.dumps(build_gemini_payload(message,language))},dict_converter=Object.fromEntries)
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
        elapsed_ms = round((time.monotonic()-started)*1000)
        print(f"chat: model={model} upstream_status={upstream.status} elapsed_ms={elapsed_ms}")
        if not upstream.ok:
            if upstream.status == 400:
                return error_response("AI_BAD_REQUEST", "Gemini rejected the request.", 502, origin)
            if upstream.status in (401,403):
                return error_response("AI_AUTH_ERROR", "Gemini API authorization failed.", 502, origin)
            if upstream.status == 404:
                return error_response("AI_MODEL_UNAVAILABLE", "The configured Gemini model is unavailable.", 502, origin)
            if upstream.status == 429:
                return error_response("AI_QUOTA_LIMIT", "Gemini API quota has been reached. Please try again later.", 503, origin, retryable=True)
            if upstream.status in (500,502,503,504):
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
            reply = "\n".join(part.get("text", "") for part in parts if isinstance(part,dict) and not part.get("thought",False) and isinstance(part.get("text"),str)).strip()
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
        return json_response({"success":True,"reply":reply,"language":language},origin=origin)
    except Exception as exc:
        print(f"chat: unexpected backend failure type={type(exc).__name__}")
        return error_response("AI_UNAVAILABLE", "The backend could not process this request. Please try again.", 503, origin, retryable=True)
