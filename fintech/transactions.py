from pathlib import Path

from flask import Flask
from jwt import InvalidTokenError

from .metrics import register_metrics
from .tokens import verify_request


def create_transactions(public_key_path, incidents_enabled=False):
    app = Flask(__name__)
    public_key = Path(public_key_path).read_bytes()
    register_metrics(app, "transacciones", {"/api/pagos", "/api/error"})

    @app.get("/api/pagos")
    def payments():
        try:
            claims = verify_request(public_key)
        except InvalidTokenError:
            return {"error": "Token inválido o vencido"}, 401
        return {
            "usuario": claims["sub"],
            "pagos": [{"id": "demo-001", "importe_centavos": 1299, "moneda": "USD"}],
        }, 200, {"Cache-Control": "no-store"}

    @app.post("/api/error")
    def demo_error():
        try:
            claims = verify_request(public_key)
        except InvalidTokenError:
            return {"error": "Token inválido o vencido"}, 401
        if claims["role"] != "admin":
            return {"error": "Se requiere el rol admin"}, 403
        if not incidents_enabled:
            return {"error": "Simulación desactivada"}, 404
        return {"error": "Fallo controlado del laboratorio"}, 500

    return app
