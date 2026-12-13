import argparse
import os
from pathlib import Path

from waitress import serve

from .identity import create_identity
from .transactions import create_transactions


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("service", choices=("identity", "transactions"))
    parser.add_argument("--secrets", type=Path, default=Path("/run/secrets"))
    parser.add_argument("--listen", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    public = args.secrets / "jwt-public.pem"
    if args.service == "identity":
        app = create_identity(
            args.secrets / "jwt-private.pem", public, args.secrets / "users.json"
        )
    else:
        app = create_transactions(public, os.environ.get("ENABLE_INCIDENTS") == "1")
    serve(app, host=args.listen, port=args.port, max_request_body_size=8192)


if __name__ == "__main__":
    main()
