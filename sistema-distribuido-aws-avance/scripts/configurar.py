import os
from pathlib import Path
from secrets import token_urlsafe


RAIZ = Path(__file__).resolve().parents[1]


def main():
    variables = {
        "JWT_SECRET": token_urlsafe(48),
        "ADMIN_PASSWORD": token_urlsafe(16),
        "CLIENTE_PASSWORD": token_urlsafe(16),
        "GRAFANA_ADMIN_PASSWORD": token_urlsafe(16),
    }
    lineas = (RAIZ / ".env.example").read_text(encoding="utf-8").splitlines()
    destino = RAIZ / ".env"
    try:
        descriptor = os.open(destino, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        print(".env ya existe. Se conservaron sus valores.")
        return

    with os.fdopen(descriptor, "w", encoding="utf-8") as archivo:
        for linea in lineas:
            nombre = linea.partition("=")[0]
            archivo.write(f"{nombre}={variables[nombre]}\n" if nombre in variables else f"{linea}\n")
    print("Se creó .env con credenciales locales. Guárdalo fuera del repositorio.")


if __name__ == "__main__":
    main()
