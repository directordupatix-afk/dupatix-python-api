import hmac
from common.responses import HRMS_MAX_REQUEST_SIZE, error_response, json_response, read_json
from hrms.auth import admin_config, admin_user, iso_utc, sign_token, verify_token

async def handle_hrms(worker, request, path, method, origin):
    def ok(data, status=200):
        return json_response(data,status=status,origin=origin,hrms=True)
    def err(code,message,status):
        return error_response(code,message,status,origin,hrms=True)

    email,password,secret,ready = admin_config(worker.env)
    if path == "/api/hrms/auth/status" and method == "GET":
        return ok({"configuredViaEnv":ready,"setupRequired":False,"provider":"cloudflare-worker"})
    if path == "/api/hrms/auth/setup":
        return err("SETUP_DISABLED","Administrator setup is disabled in production",403)
    if not ready:
        return err("HRMS_NOT_CONFIGURED","HRMS authentication is not configured",503)
    if path == "/api/hrms/auth/login" and method == "POST":
        body,problem = await read_json(request,HRMS_MAX_REQUEST_SIZE)
        if problem:
            return err(*problem)
        supplied_email = body.get("email")
        supplied_password = body.get("password")
        if (not isinstance(supplied_email,str) or not isinstance(supplied_password,str)
            or len(supplied_email)>254 or len(supplied_password)>1024):
            return err("INVALID_CREDENTIALS","Invalid email or password",401)
        valid_email = hmac.compare_digest(supplied_email.strip().lower(),email)
        valid_password = hmac.compare_digest(supplied_password,password)
        if not (valid_email and valid_password):
            return err("INVALID_CREDENTIALS","Invalid email or password",401)
        token,expiry = sign_token(email,secret)
        return ok({"session":{"token":token,"expiresAt":iso_utc(expiry),"user":admin_user(email)}})
    expected_methods = {
        "/api/hrms/auth/session":"GET", "/api/hrms/auth/logout":"POST",
        "/api/hrms/activity":"GET", "/api/hrms/esign/record":"POST",
        "/api/hrms/dsc/status":"GET", "/api/hrms/dsc/sign":"POST",
        "/api/hrms/dsc/verify":"POST",
    }
    if path not in expected_methods:
        return err("NOT_FOUND","Endpoint not found",404)
    if method != expected_methods[path]:
        return err("METHOD_NOT_ALLOWED","Method not allowed",405)
    auth = request.headers.get("Authorization") or ""
    token = auth[7:].strip() if auth.startswith("Bearer ") else ""
    payload = verify_token(token,email,secret)
    if payload is None:
        return err("UNAUTHORIZED","Admin session is missing or expired",401)
    if path == "/api/hrms/auth/session":
        return ok({"authenticated":True,"user":admin_user(email),"expiresAt":iso_utc(payload["exp"])})
    if path == "/api/hrms/auth/logout":
        return ok({"success":True})
    if path == "/api/hrms/activity":
        return ok({"activities":[]})
    if path == "/api/hrms/esign/record":
        return err("STORAGE_NOT_CONFIGURED","Persistent activity history is not configured",503)
    if path == "/api/hrms/dsc/status":
        return ok({"configured":False,"certificates":[],"message":"Digital certificate signing is not configured yet."})
    if path in ("/api/hrms/dsc/sign","/api/hrms/dsc/verify"):
        return err("DSC_NOT_CONFIGURED","Digital certificate signing is not configured yet",503)
    return err("NOT_FOUND","Endpoint not found",404)
