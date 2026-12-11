import os
from datetime import datetime, timedelta, timezone

import jwt
from flask import jsonify, request


ISSUER = "servicio-identidad"
AUDIENCE = "api-transacciones"
ALGORITHM = "HS256"


class Tokens:
    def __init__(self):
        self.secret = os.environ["JWT_SECRET"]
        self.ttl = int(os.getenv("JWT_TTL_SECONDS", "900"))
        if len(self.secret.encode()) < 32 or self.ttl <= 0:
            raise ValueError("Configura un JWT_SECRET de al menos 32 bytes y una duración positiva.")

    def emitir(self, usuario, rol):
        ahora = datetime.now(timezone.utc)
        return jwt.encode(
            {
                "sub": usuario,
                "rol": rol,
                "iss": ISSUER,
                "aud": AUDIENCE,
                "iat": ahora,
                "exp": ahora + timedelta(seconds=self.ttl),
            },
            self.secret,
            algorithm=ALGORITHM,
        )

    def validar_peticion(self):
        partes = request.headers.get("Authorization", "").split()
        if len(partes) != 2 or partes[0].lower() != "bearer":
            raise jwt.InvalidTokenError("Falta el encabezado Bearer.")
        return jwt.decode(
            partes[1],
            self.secret,
            algorithms=[ALGORITHM],
            issuer=ISSUER,
            audience=AUDIENCE,
            options={"require": ["sub", "rol", "iss", "aud", "iat", "exp"]},
        )


def token_rechazado():
    return (
        jsonify(error="Se requiere un token válido y vigente."),
        401,
        {"WWW-Authenticate": "Bearer"},
    )
