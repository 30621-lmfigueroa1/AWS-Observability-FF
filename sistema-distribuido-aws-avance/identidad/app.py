import hmac
import os

from flask import Flask, jsonify, request
from jwt import InvalidTokenError

from comun.metricas import instrumentar
from comun.tokens import Tokens, token_rechazado


def create_app():
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 4096
    tokens = Tokens()
    usuarios = {
        "admin": os.environ["ADMIN_PASSWORD"],
        "cliente": os.environ["CLIENTE_PASSWORD"],
    }
    if not all(usuarios.values()):
        raise ValueError("Configura las contraseñas de los dos usuarios de demostración.")

    @app.post("/auth/login")
    def login():
        datos = request.get_json(silent=True)
        if not isinstance(datos, dict):
            return jsonify(error="Envía un objeto JSON con usuario y password."), 400
        usuario = datos.get("usuario")
        password = datos.get("password")
        if not isinstance(usuario, str) or not isinstance(password, str):
            return jsonify(error="Usuario y password deben ser textos."), 400

        esperado = usuarios.get(usuario, usuarios["cliente"])
        coincide = hmac.compare_digest(password.encode("utf-8", "surrogatepass"), esperado.encode())
        if not coincide or usuario not in usuarios:
            return jsonify(error="Credenciales incorrectas."), 401

        respuesta = jsonify(
            access_token=tokens.emitir(usuario, usuario),
            token_type="Bearer",
            expires_in=tokens.ttl,
        )
        respuesta.headers["Cache-Control"] = "no-store"
        return respuesta

    @app.get("/auth/verify")
    def verificar():
        try:
            claims = tokens.validar_peticion()
        except InvalidTokenError:
            return token_rechazado()
        return jsonify(usuario=claims["sub"], rol=claims["rol"], exp=claims["exp"])

    @app.get("/health")
    def salud():
        return jsonify(estado="ok")

    instrumentar(app, ("/auth/login", "/auth/verify"))
    return app
