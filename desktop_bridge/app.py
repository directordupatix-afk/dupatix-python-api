"""Fail-closed local bridge API for future native desktop pairing.

Native UI approval is deliberately NOT exposed as a browser-accessible route.
"""
from fastapi import FastAPI, Header, Request
from fastapi.responses import JSONResponse
from .pairing import PairingManager
from .approval import ApprovalManager

ORIGIN = 'https://www.dupatix.com'
app = FastAPI(title='DUPATIX local DSC bridge', docs_url=None, redoc_url=None, openapi_url=None)
pairings = PairingManager()
approvals = ApprovalManager()

@app.middleware('http')
async def local_only(request: Request, call_next):
    client = request.client.host if request.client else ''
    if client not in ('127.0.0.1', '::1', 'testclient'):
        return JSONResponse({'error':'LOOPBACK_ONLY'},status_code=403)
    host = request.headers.get('host', '').split(':')[0].strip('[]').lower()
    if host not in ('127.0.0.1', 'localhost', '::1', 'testserver'):
        return JSONResponse({'error':'INVALID_HOST'},status_code=403)
    origin = request.headers.get('origin')
    if origin is not None and origin != ORIGIN:
        return JSONResponse({'error':'ORIGIN_DENIED'},status_code=403)
    if request.method != 'GET':
        return JSONResponse({'error':'METHOD_NOT_ALLOWED'},status_code=405)
    response = await call_next(request)
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    # No CORS authorization: pairing protocol is not connected to the browser yet.
    return response

@app.get('/health')
async def health():
    return {'status':'online','paired':False,'signingEnabled':False,
            'message':'Native pairing and user consent are not connected to browser API'}

@app.get('/capabilities')
async def capabilities():
    return {'platforms':['windows','macos','linux'],'usb':False,'signing':False,'certificates':[]}
