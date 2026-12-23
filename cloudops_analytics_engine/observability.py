import os
from collections.abc import Iterable
from time import perf_counter

from fastapi import FastAPI, Request, Response
from opentelemetry import trace
from opentelemetry.context import Context
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
    OTLPSpanExporter,
)
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace.propagation.tracecontext import (
    TraceContextTextMapPropagator,
)
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Histogram,
    generate_latest,
    start_http_server,
)

# --------------------------------------------------
# HTTP metrics
# --------------------------------------------------

HTTP_REQUESTS = Counter(
    "cloudops_http_requests_total",
    "Total HTTP requests",
    ["method", "route", "status"],
)

HTTP_DURATION = Histogram(
    "cloudops_http_request_duration_seconds",
    "HTTP request processing duration in seconds",
    ["method", "route"],
    buckets=(
        0.005,
        0.01,
        0.025,
        0.05,
        0.1,
        0.25,
        0.5,
        1.0,
        2.5,
        5.0,
        10.0,
        30.0,
    ),
)


# --------------------------------------------------
# Telemetry ingestion metrics
# --------------------------------------------------

TELEMETRY_EVENTS = Counter(
    "cloudops_telemetry_events_total",
    "Total telemetry event processing outcomes",
    ["source", "outcome"],
)

KAFKA_PUBLISHED = Counter(
    "cloudops_kafka_published_total",
    "Number of telemetry messages published to Kafka",
)


# --------------------------------------------------
# Redis cache metrics
# --------------------------------------------------

CACHE_LOOKUPS = Counter(
    "cloudops_cache_lookups_total",
    "Telemetry summary cache lookup outcomes",
    ["outcome"],
)


# --------------------------------------------------
# Background jobs metrics
# --------------------------------------------------

JOB_RESULTS = Counter(
    "cloudops_job_results_total",
    "Analytics job execution outcomes",
    ["outcome"],
)


# --------------------------------------------------
# Initialize common metric labels
# --------------------------------------------------

for source in ("direct", "kafka"):
    for outcome in ("inserted", "duplicate"):
        TELEMETRY_EVENTS.labels(
            source=source,
            outcome=outcome,
        )

TELEMETRY_EVENTS.labels(
    source="kafka",
    outcome="dlq",
)

for outcome in ("hit", "miss", "bypass", "other"):
    CACHE_LOOKUPS.labels(outcome=outcome)

for outcome in ("completed", "failed_attempt"):
    JOB_RESULTS.labels(outcome=outcome)


# --------------------------------------------------
# Tracing configuration
# --------------------------------------------------

_tracing_configured = False


def configure_tracing(service_name: str) -> bool:
    global _tracing_configured

    endpoint = os.getenv("CLOUDOPS_OTEL_ENDPOINT")

    if not endpoint:
        return False

    if _tracing_configured:
        return True

    resource = Resource.create(
        {
            "service.name": service_name,
            "service.namespace": "cloudops",
            "deployment.environment.name": os.getenv(
                "CLOUDOPS_ENVIRONMENT",
                "development",
            ),
        }
    )

    provider = TracerProvider(resource=resource)

    exporter = OTLPSpanExporter(
        endpoint=endpoint,
        insecure=True,
        timeout=5,
    )

    processor = BatchSpanProcessor(exporter)

    provider.add_span_processor(processor)

    trace.set_tracer_provider(provider)

    _tracing_configured = True

    return True


# --------------------------------------------------
# FastAPI instrumentation
# --------------------------------------------------


def configure_api(app: FastAPI) -> None:
    if getattr(
        app.state,
        "cloudops_observability_configured",
        False,
    ):
        return

    app.state.cloudops_observability_configured = True

    @app.middleware("http")
    async def record_http_metrics(
        request: Request,
        call_next,
    ):
        excluded_paths = {
            "/metrics",
            "/health/live",
            "/health/ready",
        }

        if request.url.path in excluded_paths:
            return await call_next(request)

        started = perf_counter()

        status = 500

        try:
            response = await call_next(request)
            status = response.status_code

            return response

        finally:
            duration = perf_counter() - started

            route = getattr(
                request.scope.get("route"),
                "path",
                "unmatched",
            )

            method = request.method

            if method not in {
                "GET",
                "POST",
                "PUT",
                "PATCH",
                "DELETE",
                "OPTIONS",
                "HEAD",
            }:
                method = "OTHER"

            HTTP_REQUESTS.labels(
                method=method,
                route=route,
                status=str(status),
            ).inc()

            HTTP_DURATION.labels(
                method=method,
                route=route,
            ).observe(duration)

    @app.get("/metrics", include_in_schema=False)
    def metrics() -> Response:
        return Response(
            content=generate_latest(),
            headers={
                "Content-Type": CONTENT_TYPE_LATEST,
            },
        )

    if configure_tracing("cloudops-api"):
        FastAPIInstrumentor.instrument_app(
            app,
            excluded_urls="metrics,health/live,health/ready",
        )


# --------------------------------------------------
# Worker instrumentation
# --------------------------------------------------


def start_worker_observability(
    service_name: str,
) -> None:
    configure_tracing(service_name)

    port = os.getenv("CLOUDOPS_METRICS_PORT")

    if port:
        start_http_server(
            int(port),
            addr="0.0.0.0",
        )


# --------------------------------------------------
# Metric helper functions
# --------------------------------------------------


def record_ingestion(
    source: str,
    received: int,
    inserted: int,
) -> None:
    duplicates = received - inserted

    TELEMETRY_EVENTS.labels(
        source=source,
        outcome="inserted",
    ).inc(inserted)

    TELEMETRY_EVENTS.labels(
        source=source,
        outcome="duplicate",
    ).inc(duplicates)


def record_cache_lookup(status: str) -> None:
    outcome = status.strip().lower()

    if outcome not in {"hit", "miss", "bypass"}:
        outcome = "other"

    CACHE_LOOKUPS.labels(
        outcome=outcome,
    ).inc()


def record_dlq() -> None:
    TELEMETRY_EVENTS.labels(
        source="kafka",
        outcome="dlq",
    ).inc()


# --------------------------------------------------
# Kafka trace propagation
# --------------------------------------------------


def inject_kafka_trace_headers() -> list[tuple[str, bytes]]:
    carrier: dict[str, str] = {}

    TraceContextTextMapPropagator().inject(carrier)

    return [(key, value.encode("utf-8")) for key, value in carrier.items()]


def extract_kafka_trace_context(
    headers: Iterable[tuple[str, bytes | str | None]] | None,
) -> Context:
    carrier: dict[str, str] = {}

    for key, value in headers or []:
        if key not in {"traceparent", "tracestate"}:
            continue

        if value is None:
            continue

        if isinstance(value, bytes):
            carrier[key] = value.decode(
                "utf-8",
                errors="replace",
            )
        else:
            carrier[key] = value

    return TraceContextTextMapPropagator().extract(
        carrier=carrier,
    )
