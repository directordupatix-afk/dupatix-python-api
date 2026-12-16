"""Localhost diagnostics. Browser signing stays disabled until trusted pairing is wired."""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
app=FastAPI(title='DUPATIX Windows DSC Connector',docs_url=None,redoc_url=None,openapi_url=None)
ORIGIN='https://www.dupatix.com'
@app.middleware('http')
async def guard(request:Request,call_next):
    client=request.client.host if request.client else ''
    host=request.headers.get('host','').split(':')[0].strip('[]').lower()
    if client not in ('127.0.0.1','::1','testclient') or host not in ('localhost','127.0.0.1','::1','testserver'):
        return JSONResponse({'error':'LOCAL_ONLY'},status_code=403)
    if request.headers.get('origin') not in (None,ORIGIN):
        return JSONResponse({'error':'ORIGIN_DENIED'},status_code=403)
    if request.method!='GET':
        return JSONResponse({'error':'METHOD_DISABLED'},status_code=405)
    response=await call_next(request)
    response.headers['Cache-Control']='no-store'
    response.headers['X-Content-Type-Options']='nosniff'
    return response
@app.get('/health')
async def health():
    return {'status':'online','paired':False,'signingEnabled':False,'message':'Native pairing and browser authorization not connected'}
@app.get('/capabilities')
async def capabilities():
    return {'platform':'windows','usb':False,'certificates':[],'signing':False}
