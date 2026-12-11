import os
from functools import wraps

from flask import Flask, g, jsonify
from jwt import InvalidTokenError

from comun.metricas import instrumentar
from comun.tokens import Tokens, token_rechazado


def create_app():
    app = Flask(__name__)
    tokens = Tokens()
    simular_error = os.getenv("SIMULAR_ERROR", "0") == "1"

    def requiere_rol(*roles):
        def decorar(funcion):
            @wraps(funcion)
            def verificar_token(*args, **kwargs):
                try:
                    g.identidad = tokens.validar_peticion()
                except InvalidTokenError:
                    return token_rechazado()
                if g.identidad["rol"] not in roles:
                    return jsonify(error="El rol no tiene acceso a este recurso."), 403
                return funcion(*args, **kwargs)

            return verificar_token

        return decorar

    @app.get("/api/pagos")
    @requiere_rol("cliente", "admin")
    def pagos():
        return jsonify(
            usuario=g.identidad["sub"],
            pagos=[{"id": "PAGO-DEMO-001", "monto": "25.00", "moneda": "USD", "estado": "aprobado"}],
        )

    @app.post("/api/error")
    @requiere_rol("admin")
    def error_simulado():
        if not simular_error:
            return jsonify(error="La simulación está deshabilitada."), 404
        return jsonify(error="Fallo operativo simulado."), 500

    @app.get("/health")
    def salud():
        return jsonify(estado="ok")

    instrumentar(app, ("/api/pagos", "/api/error"))
    return app
