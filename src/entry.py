"""DUPATIX Cloudflare Python Worker: Gemini chat 2.5.1 + HRMS admin auth.

Modular organization only. Existing endpoints and session behavior preserved.
"""
from urllib.parse import urlparse
from workers import Response, WorkerEntrypoint
from common.responses import ALLOWED_ORIGIN, cors_headers, error_response, json_response
from chatbot.gemini import handle_chat
from hrms.routes import handle_hrms

class Default(WorkerEntrypoint):
    async def fetch(self, request):
        path = urlparse(request.url).path
        method = request.method
        origin = request.headers.get("Origin") or ""
        hrms = path.startswith("/api/hrms/")
        if method == "OPTIONS":
            if (path == "/api/chat" or hrms) and origin == ALLOWED_ORIGIN:
                return Response(None,status=204,headers=cors_headers(origin,hrms))
            return error_response("FORBIDDEN","Origin not allowed",403,origin,hrms=hrms)
        if path == "/api/health" and method == "GET":
            return json_response({"success":True,"status":"online","service":"dupatix-python-api","version":"2.5.1-hrms1"},origin=origin)
        if hrms:
            if origin and origin != ALLOWED_ORIGIN:
                return error_response("FORBIDDEN","Origin not allowed",403,origin,hrms=True)
            return await handle_hrms(self,request,path,method,origin)
        if path != "/api/chat":
            return error_response("NOT_FOUND","Endpoint not found",404,origin)
        if method != "POST":
            return error_response("METHOD_NOT_ALLOWED","Use POST",405,origin)
        if origin and origin != ALLOWED_ORIGIN:
            return error_response("FORBIDDEN","Origin not allowed",403,origin)
        return await handle_chat(self,request,origin)
