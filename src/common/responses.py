import json
import re
from workers import Response

DEFAULT_MODEL = "gemini-3.8-flash"
GEMINI_TIMEOUT_SECONDS = 25
GEMINI_OUTPUT_TOKENS = 1024
ALLOWED_ORIGIN = "https://www.dupatix.com"
MAX_MESSAGE_LENGTH = 2000
MAX_REQUEST_SIZE = 8192
HRMS_SESSION_SECONDS = 900
HRMS_MAX_REQUEST_SIZE = 4096
LANGUAGES = {"en":"English","te":"Telugu","kn":"Kannada","hi":"Hindi","bn":"Bengali","es":"Spanish","zh":"Simplified Chinese","zh-CN":"Simplified Chinese"}

def cors_headers(origin, hrms=False):
    headers = {"Cache-Control":"no-store","Vary":"Origin","X-Content-Type-Options":"nosniff"}
    if origin == ALLOWED_ORIGIN:
        headers.update({"Access-Control-Allow-Origin":origin,"Access-Control-Allow-Methods":"GET, POST, OPTIONS" if hrms else "POST, OPTIONS","Access-Control-Allow-Headers":"Content-Type, Authorization" if hrms else "Content-Type"})
    return headers

def json_response(payload, status=200, origin="", hrms=False):
    return Response.json(payload, status=status, headers=cors_headers(origin, hrms))

def error_response(code, message, status, origin, hrms=False, **extra):
    return json_response({"success":False,"error":{"code":code,"message":message,**extra}}, status=status, origin=origin, hrms=hrms)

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
