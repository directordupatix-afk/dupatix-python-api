"""Authenticated DSC endpoints delegated by hrms.routes."""
from common.responses import HRMS_MAX_REQUEST_SIZE, error_response, json_response, read_json
from dsc.providers import provider_status
from dsc.validation import validate_sign_metadata


def failure(code, message, status, origin):
    return error_response(code, message, status, origin, hrms=True)


async def handle_dsc(request, path, method, origin):
    if path == "/api/hrms/dsc/status":
        if method != "GET":
            return failure("METHOD_NOT_ALLOWED", "Use GET", 405, origin)
        return json_response({
            "configured": False,
            "certificates": [],
            "message": "Digital certificate signing is not configured yet.",
            "providers": {"usb": provider_status("usb"), "cloud": provider_status("cloud")},
        }, origin=origin, hrms=True)

    if path not in ("/api/hrms/dsc/sign", "/api/hrms/dsc/verify"):
        return failure("NOT_FOUND", "DSC endpoint not found", 404, origin)
    if method != "POST":
        return failure("METHOD_NOT_ALLOWED", "Use POST", 405, origin)
    body, problem = await read_json(request, HRMS_MAX_REQUEST_SIZE)
    if problem:
        return failure(*problem, origin)
    if path == "/api/hrms/dsc/sign":
        problem = validate_sign_metadata(body)
        if problem:
            return failure(*problem, origin)
        return failure("DSC_NOT_CONFIGURED", "The selected DSC signing provider is not configured.", 503, origin)
    return failure("DSC_NOT_CONFIGURED", "Cryptographic PDF verification is not configured.", 503, origin)
