"""Ejecuta los escenarios sobre los puertos locales del laboratorio."""

import argparse
from datetime import datetime
import getpass
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def call(port, path, expected, *, body=None, bearer=None, method="GET"):
    headers = {}
    if bearer is not None:
        headers["Authorization"] = f"Bearer {bearer}"
    if body is not None:
        headers["Content-Type"] = "application/json"
    request = Request(
        f"http://127.0.0.1:{port}{path}",
        data=json.dumps(body).encode() if body is not None else None,
        headers=headers,
        method=method,
    )
    try:
        response = urlopen(request, timeout=4)
    except HTTPError as error:
        response = error
    except URLError as error:
        raise SystemExit(f"No se pudo conectar al laboratorio en el puerto {port}: {error.reason}")
    with response:
        status = response.code
        data = response.read()
    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    print(f"{stamp} {method} {path} HTTP {status}")
    if status != expected:
        raise SystemExit(f"Se esperaba HTTP {expected}. Verifica el servicio y la configuración.")
    return json.loads(data)


def authenticate(port, role):
    result = call(
        port, "/auth/login", 200, method="POST",
        body={"username": role, "password": getpass.getpass(f"Contraseña de {role}: ")},
    )
    return result["access_token"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=("normal", "seguridad", "operativo"))
    parser.add_argument("--identity-port", type=int, default=8081)
    parser.add_argument("--api-port", type=int, default=8082)
    args = parser.parse_args()
    if args.scenario == "normal":
        token = authenticate(args.identity_port, "cliente")
        call(args.identity_port, "/auth/verify", 200, bearer=token)
        call(args.api_port, "/api/pagos", 200, bearer=token)
    elif args.scenario == "seguridad":
        for _ in range(15):
            call(args.api_port, "/api/pagos", 401, bearer="token-de-prueba-invalido")
    else:
        token = authenticate(args.identity_port, "admin")
        for _ in range(8):
            call(args.api_port, "/api/error", 500, bearer=token, method="POST")
    print(f"Escenario {args.scenario} verificado.")


if __name__ == "__main__":
    main()
