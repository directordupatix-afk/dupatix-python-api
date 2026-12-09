from workers import WorkerEntrypoint, Response
from urllib.parse import urlparse


class Default(WorkerEntrypoint):

    async def fetch(self, request):

        path = urlparse(request.url).path
        method = request.method

        # Backend health endpoint
        if path == "/api/health" and method == "GET":
            return Response.json({
                "success": True,
                "status": "online",
                "service": "dupatix-python-api",
                "version": "1.0.0",
                "message": "Dupatix Python backend is running"
            })

        # Gemini AI endpoint
        # Will be implemented in the next stage
        if path == "/api/chat" and method == "POST":
            return Response.json({
                "success": False,
                "error": {
                    "code": "AI_NOT_CONFIGURED",
                    "message": "Gemini backend integration is pending."
                }
            }, status=503)

        # Unknown endpoints
        return Response.json({
            "success": False,
            "error": {
                "code": "NOT_FOUND",
                "message": "API endpoint not found"
            }
        }, status=404)
