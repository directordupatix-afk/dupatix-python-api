"""Local-only USB DSC desktop bridge prototype. Signing remains disabled.
No browser-origin signing or token PIN handling is enabled.
"""
import os
import secrets
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

ORIGIN = "https://www.dupatix.com"
MAX_BODY = 10 * 1024 * 1024
app = FastAPI(title="DUPATIX local DSC bridge", docs_url=None, redoc_url=None, openapi_url=None)

@app.middleware("http")
async def local_only(request: Request, call_next):
    client = request.client.host if request.client else ""
    if client not in ("127.0.0.1", "::1", "testclient"):
        return JSONResponse({"error":"LOOPBACK_ONLY"},status_code=403)
    host = request.headers.get("host", "").split(":")[0].strip("[]").lower()
    if host not in ("127.0.0.1", "localhost", "::1", "testserver"):
        return JSONResponse({"error":"INVALID_HOST"},status_code=403)
    if request.method != "GET":
        return JSONResponse({"error":"METHOD_NOT_ALLOWED"},status_code=405)
    origin = request.headers.get("origin")
    if origin is not None and origin != ORIGIN:
        return JSONResponse({"error":"ORIGIN_DENIED"},status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    # Deliberately do not add Access-Control-Allow-Origin until secure native pairing exists.
    return response

@app.get("/health")
async def health():
    return {"service":"dupatix-usb-dsc-local", "status":"online", "paired":False,
            "certificateDiscoveryEnabled":False, "signingEnabled":False,
            "message":"Native pairing, approval and token integration are not configured"}

@app.get("/capabilities")
async def capabilities():
    return {"platforms":["windows","macos","linux"], "usb":False,
            "certificates":[], "signing":False, "verification":False}
