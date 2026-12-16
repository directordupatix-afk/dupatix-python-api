"""Cross-platform local bridge configuration, no token operations yet."""
import os
import platform
from pathlib import Path

SUPPORTED = {"Windows", "Darwin", "Linux"}

class BridgeConfigError(ValueError):
    pass

def detect_platform():
    name = platform.system()
    if name not in SUPPORTED:
        raise BridgeConfigError("Unsupported operating system")
    return {"Windows": "windows", "Darwin": "macos", "Linux": "linux"}[name]

def validate_pkcs11_library(path):
    if not isinstance(path, str) or not path.strip():
        raise BridgeConfigError("PKCS#11 library path is required")
    file = Path(path).expanduser()
    if not file.is_file():
        raise BridgeConfigError("PKCS#11 library does not exist")
    if file.suffix.lower() not in (".dll", ".so", ".dylib") and ".so." not in file.name:
        raise BridgeConfigError("Unexpected PKCS#11 library extension")
    return str(file.resolve())

def get_configuration():
    os_name = detect_platform()
    path = os.environ.get("DUPATIX_PKCS11_LIBRARY", "")
    return {"platform": os_name, "libraryConfigured": bool(path),
            "libraryPath": validate_pkcs11_library(path) if path else None,
            "signingAvailable": False}
