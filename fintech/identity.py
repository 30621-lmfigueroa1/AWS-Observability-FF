import json
from pathlib import Path

from flask import Flask, request
from jwt import InvalidTokenError
from werkzeug.security import check_password_hash, generate_password_hash

from .metrics import register_metrics
from .tokens import ROLES, TTL_SECONDS, issue_token, verify_request


def create_identity(private_key_path, public_key_path, users_path):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 8192
    private_key = Path(private_key_path).read_bytes()
    public_key = Path(public_key_path).read_bytes()
    users = json.loads(Path(users_path).read_text(encoding="utf-8"))
    if not users or any(user["role"] not in ROLES for user in users.values()):
        raise ValueError("Configure usuarios con roles admin o cliente.")
    dummy_hash = generate_password_hash("placeholder-para-usuario-inexistente")
    register_metrics(app, "identidad", {"/auth/login", "/auth/verify"})

    @app.post("/auth/login")
    def login():
        credentials = request.get_json(silent=True)
        if not isinstance(credentials, dict):
            return {"error": "Se requiere un objeto JSON"}, 400
        username = credentials.get("username")
        password = credentials.get("password")
        if not isinstance(username, str) or not isinstance(password, str):
            return {"error": "Se requieren username y password"}, 400
        if len(username) > 128 or len(password) > 512:
            return {"error": "Credenciales inválidas"}, 401
        user = users.get(username)
        valid_password = check_password_hash(user["password_hash"] if user else dummy_hash, password)
        if not user or not valid_password:
            return {"error": "Credenciales inválidas"}, 401
        return {
            "access_token": issue_token(username, user["role"], private_key),
            "token_type": "Bearer",
            "expires_in": TTL_SECONDS,
        }, 200, {"Cache-Control": "no-store"}

    @app.get("/auth/verify")
    def verify():
        try:
            claims = verify_request(public_key)
        except InvalidTokenError:
            return {"error": "Token inválido o vencido"}, 401
        return {name: claims[name] for name in ("sub", "role", "exp")}, 200, {"Cache-Control": "no-store"}

    return app
