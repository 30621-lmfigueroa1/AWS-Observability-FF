"""Genera secretos locales para Docker Compose."""

import argparse
import getpass
import json
import os
from pathlib import Path
from secrets import token_urlsafe

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from werkzeug.security import generate_password_hash

ROOT = Path(__file__).resolve().parents[1]


def ask_password(label):
    password = getpass.getpass(f"Contraseña para {label} (12 caracteres o más): ")
    if not 12 <= len(password) <= 512:
        raise SystemExit("La contraseña debe tener entre 12 y 512 caracteres.")
    if password != getpass.getpass("Repite la contraseña: "):
        raise SystemExit("Las contraseñas no coinciden.")
    return password


def write_private(path, content):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags, 0o600), "wb") as output:
        output.write(content)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--generate",
        action="store_true",
        help="Genera contraseñas aleatorias en .secrets/demo-passwords.json.",
    )
    args = parser.parse_args()
    folder = ROOT / ".secrets"
    env = ROOT / ".env"
    uid = os.getuid() if hasattr(os, "getuid") else 10001
    gid = os.getgid() if hasattr(os, "getgid") else 10001
    if uid == 0:
        raise SystemExit("Ejecuta este script como usuario sin privilegios.")
    if env.exists() or folder.exists():
        raise SystemExit("Ya hay configuración local. Conserva tus secretos existentes.")

    passwords = {
        user: token_urlsafe(24) if args.generate else ask_password(user)
        for user in ("cliente", "admin")
    }
    users = {
        user: {"role": user, "password_hash": generate_password_hash(password)}
        for user, password in passwords.items()
    }
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    folder.mkdir(mode=0o700)
    write_private(
        folder / "jwt-private.pem",
        private_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ),
    )
    write_private(
        folder / "jwt-public.pem",
        private_key.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        ),
    )
    write_private(folder / "users.json", json.dumps(users, indent=2).encode("utf-8"))
    if args.generate:
        write_private(
            folder / "demo-passwords.json", json.dumps(passwords, indent=2).encode("utf-8")
        )
    write_private(
        env,
        (
            f"APP_UID={uid}\n"
            f"APP_GID={gid}\n"
            f"GRAFANA_ADMIN_PASSWORD={token_urlsafe(24)}\n"
            "ENABLE_INCIDENTS=0\n"
            "TELEGRAM_BOT_TOKEN=\n"
            "TELEGRAM_CHAT_ID=\n"
        ).encode("utf-8"),
    )
    print("Configuración creada. La contraseña de Grafana está en el archivo local .env.")


if __name__ == "__main__":
    main()
