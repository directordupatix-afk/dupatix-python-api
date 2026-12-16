"""Safe diagnostics. Does not launch an HTTP server or load token middleware."""
import json
from .config import get_configuration

def main():
    print(json.dumps(get_configuration(), indent=2))

if __name__ == "__main__":
    main()
