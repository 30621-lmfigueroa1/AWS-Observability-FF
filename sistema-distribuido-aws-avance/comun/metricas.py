from time import perf_counter

from flask import Response, g, request
from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, Counter, Histogram, generate_latest


def instrumentar(app, rutas):
    registro = CollectorRegistry()
    peticiones = Counter(
        "http_requests_total",
        "Respuestas HTTP por ruta y codigo de estado.",
        ["route", "status"],
        registry=registro,
    )
    duracion = Histogram(
        "http_request_duration_seconds",
        "Duracion de las peticiones HTTP en segundos.",
        ["route"],
        buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2, 5),
        registry=registro,
    )
    for ruta in rutas:
        duracion.labels(ruta)
        for estado in ("200", "401", "403", "500"):
            peticiones.labels(ruta, estado)

    @app.before_request
    def iniciar_medicion():
        if request.url_rule and request.url_rule.rule in rutas:
            g.inicio_peticion = perf_counter()

    @app.after_request
    def registrar_peticion(respuesta):
        if hasattr(g, "inicio_peticion"):
            ruta = request.url_rule.rule
            peticiones.labels(ruta, str(respuesta.status_code)).inc()
            duracion.labels(ruta).observe(perf_counter() - g.inicio_peticion)
        return respuesta

    @app.get("/metrics")
    def metricas():
        return Response(generate_latest(registro), content_type=CONTENT_TYPE_LATEST)
