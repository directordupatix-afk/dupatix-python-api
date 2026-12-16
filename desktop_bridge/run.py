"""Start loopback-only development diagnostics; never bind 0.0.0.0."""
import uvicorn
from .app import app

def main():
    uvicorn.run(app, host="127.0.0.1", port=8765, access_log=False)

if __name__ == "__main__":
    main()
