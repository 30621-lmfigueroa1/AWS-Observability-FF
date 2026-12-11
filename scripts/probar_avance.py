import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


RAIZ = Path(__file__).resolve().parents[1]
IDENTIDAD = "http://127.0.0.1:8080"
TRANSACCIONES = "http://127.0.0.1:8081"


def verificar(mensaje, url, estado, *, metodo="GET", datos=None, token=None):
    encabezados = {}
    if datos is not None:
        encabezados["Content-Type"] = "application/json"
    if token is not None:
        encabezados["Authorization"] = f"Bearer {token}"
    cuerpo = json.dumps(datos).encode() if datos is not None else None
    solicitud = Request(url, data=cuerpo, headers=encabezados, method=metodo)
    try:
        respuesta = urlopen(solicitud, timeout=5)
    except HTTPError as error:
        respuesta = error
    with respuesta:
        if respuesta.status != estado:
            raise RuntimeError(f"{mensaje}: se esperaba HTTP {estado}, llegó HTTP {respuesta.status}.")
        contenido = respuesta.read()
    print(f"{estado}  {mensaje}")
    return contenido


def main():
    variables = {}
    for linea in (RAIZ / ".env").read_text(encoding="utf-8").splitlines():
        nombre, separador, valor = linea.strip().partition("=")
        if separador and not nombre.startswith("#"):
            variables[nombre] = valor

    tokens = {}
    for usuario in ("cliente", "admin"):
        respuesta = verificar(
            f"Inicio de sesión ({usuario})",
            f"{IDENTIDAD}/auth/login",
            200,
            metodo="POST",
            datos={"usuario": usuario, "password": variables[f"{usuario.upper()}_PASSWORD"]},
        )
        tokens[usuario] = json.loads(respuesta)["access_token"]

    verificar("Validación del JWT", f"{IDENTIDAD}/auth/verify", 200, token=tokens["cliente"])
    verificar("Consulta de pagos", f"{TRANSACCIONES}/api/pagos", 200, token=tokens["cliente"])
    verificar("Consulta sin token", f"{TRANSACCIONES}/api/pagos", 401)
    verificar(
        "Ruta de administración con rol cliente",
        f"{TRANSACCIONES}/api/error",
        403,
        metodo="POST",
        token=tokens["cliente"],
    )
    habilitada = variables.get("SIMULAR_ERROR", "1") == "1"
    verificar(
        "Fallo operativo controlado" if habilitada else "Simulación deshabilitada",
        f"{TRANSACCIONES}/api/error",
        500 if habilitada else 404,
        metodo="POST",
        token=tokens["admin"],
    )

    for nombre, url in (("Identidad", IDENTIDAD), ("Transacciones", TRANSACCIONES)):
        metricas = verificar(f"Métricas de {nombre}", f"{url}/metrics", 200)
        if b"http_requests_total{" not in metricas or b"http_request_duration_seconds_bucket{" not in metricas:
            raise RuntimeError(f"{nombre}: faltan los contadores HTTP o el histograma de latencia.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, URLError, RuntimeError, ValueError, KeyError) as error:
        raise SystemExit(f"Prueba incompleta: {error}") from None
