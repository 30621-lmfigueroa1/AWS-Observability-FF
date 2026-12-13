from time import perf_counter

from flask import Response, g, request
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Histogram,
    generate_latest,
)

OBSERVED_STATUSES = (200, 401, 403, 500)


def register_metrics(app, service, routes):
    registry = CollectorRegistry()
    requests = Counter(
        "fintech_http_requests_total",
        "Respuestas HTTP del servicio por ruta y estado.",
        ("service", "route", "status"),
        registry=registry,
    )
    duration = Histogram(
        "fintech_http_request_duration_seconds",
        "Duración de las solicitudes HTTP en segundos.",
        ("service", "route"),
        registry=registry,
    )

    for route in routes:
        duration.labels(service, route)
        for status in OBSERVED_STATUSES:
            requests.labels(service, route, str(status))

    @app.before_request
    def start_timer():
        g.request_started = perf_counter()

    @app.after_request
    def record_response(response):
        if request.url_rule and request.url_rule.rule in routes:
            route = request.url_rule.rule
            requests.labels(service, route, str(response.status_code)).inc()
            duration.labels(service, route).observe(perf_counter() - g.request_started)
        return response

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(registry), content_type=CONTENT_TYPE_LATEST)

    @app.get("/health")
    def health():
        return {"service": service, "status": "ok"}
