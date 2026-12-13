from datetime import datetime, timedelta, timezone

import jwt
from flask import request

ISSUER = "index-zero-identity"
AUDIENCE = "index-zero-transactions"
TTL_SECONDS = 600
ROLES = {"admin", "cliente"}


def issue_token(username, role, private_key):
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": username,
            "role": role,
            "iss": ISSUER,
            "aud": AUDIENCE,
            "iat": now,
            "exp": now + timedelta(seconds=TTL_SECONDS),
        },
        private_key,
        algorithm="RS256",
    )


def verify_request(public_key):
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token or len(token) > 4096:
        raise jwt.InvalidTokenError("Bearer ausente o inválido")
    claims = jwt.decode(
        token,
        public_key,
        algorithms=["RS256"],
        issuer=ISSUER,
        audience=AUDIENCE,
        options={"require": ["sub", "role", "iss", "aud", "iat", "exp"]},
    )
    role = claims["role"]
    if not isinstance(role, str) or role not in ROLES:
        raise jwt.InvalidTokenError("Rol inválido")
    return claims
