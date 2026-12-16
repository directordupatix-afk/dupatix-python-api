"""Fail-closed provider capability descriptors. No credentials or keys are handled."""

def provider_status(method):
    if method == "usb":
        return {"method": "usb", "configured": False, "available": False,
                "message": "USB PKCS#11 signing bridge is not connected."}
    if method == "cloud":
        return {"method": "cloud", "configured": False, "available": False,
                "message": "Cloud DSC signing provider is not configured."}
    raise ValueError("Unsupported DSC method")
