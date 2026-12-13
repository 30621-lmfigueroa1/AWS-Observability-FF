"""Configura Telegram desde una sesión privada del host del laboratorio."""

import getpass
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]


def telegram_api(token, method, **params):
    url = f"https://api.telegram.org/bot{token}/{method}"
    if params:
        url += "?" + urlencode(params)
    try:
        with urlopen(url, timeout=10) as response:
            payload = json.load(response)
    except HTTPError as error:
        raise SystemExit(f"Telegram devolvió HTTP {error.code} para {method}.") from None
    except URLError:
        raise SystemExit(f"No fue posible conectar con Telegram para {method}.") from None
    if not payload.get("ok"):
        raise SystemExit(f"Telegram rechazó {method}.")
    return payload["result"]


def main():
    env_path = ROOT / ".env"
    if not env_path.is_file():
        raise SystemExit("Primero ejecuta scripts/init_lab.py.")
    token = getpass.getpass("Token del bot de Telegram: ").strip()
    if not re.fullmatch(r"[0-9]{5,20}:[A-Za-z0-9_-]{20,100}", token):
        raise SystemExit("El formato del token es inválido.")
    bot = telegram_api(token, "getMe")
    print(f"Bot confirmado @{bot['username']}")
    choice = input("Chat ID del grupo (Intro para buscarlo en mensajes recientes): ").strip()
    if not choice:
        updates = telegram_api(token, "getUpdates", limit=100)
        groups = {}
        for update in updates:
            message = update.get("message") or update.get("channel_post")
            if message and message["chat"]["type"] in {"group", "supergroup", "channel"}:
                chat = message["chat"]
                groups[str(chat["id"])] = chat["title"]
        if not groups:
            raise SystemExit("Envía primero un mensaje /start@nombre_del_bot en tu grupo.")
        for chat_id, title in groups.items():
            print(f"{chat_id}  {title}")
        choice = input("Chat ID del grupo del laboratorio: ").strip()
    if not re.fullmatch(r"-[0-9]{1,20}", choice):
        raise SystemExit("Usa el ID numérico negativo del grupo o canal.")
    chat = telegram_api(token, "getChat", chat_id=choice)
    if chat["type"] not in {"group", "supergroup", "channel"}:
        raise SystemExit("Selecciona un grupo o canal del laboratorio.")
    if input(f"Confirma el destino «{chat['title']}» escribiendo SI: ").strip().upper() != "SI":
        raise SystemExit("La configuración quedó pendiente.")

    settings = {
        "TELEGRAM_BOT_TOKEN": token,
        "TELEGRAM_CHAT_ID": choice,
    }
    original_stat = env_path.stat()
    keep = [line for line in env_path.read_text(encoding="utf-8").splitlines()
            if line.split("=", 1)[0] not in settings]
    with NamedTemporaryFile(dir=ROOT, mode="w", encoding="utf-8", delete=False) as handle:
        temporary = Path(handle.name)
        try:
            os.chmod(temporary, 0o600)
            if hasattr(os, "fchown"):
                os.fchown(handle.fileno(), original_stat.st_uid, original_stat.st_gid)
            for line in keep:
                print(line, file=handle)
            for name, value in settings.items():
                print(f"{name}={value}", file=handle)
        except BaseException:
            handle.close()
            temporary.unlink(missing_ok=True)
            raise
    os.replace(temporary, env_path)
    subprocess.run([
        "docker", "compose", "-f", "docker-compose.yml", "-f", "docker-compose.telegram.yml",
        "up", "-d", "--no-deps", "grafana",
    ], cwd=ROOT, check=True)
    print("Grafana se reinició con el destino de Telegram.")


if __name__ == "__main__":
    main()
