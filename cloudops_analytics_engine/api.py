from dataclasses import asdict

from confluent_kafka import KafkaException
from fastapi import FastAPI, HTTPException, Query, Response
from sqlalchemy.exc import SQLAlchemyError

from cloudops_analytics_engine.analytics import AdvancedAnalytics
from cloudops_analytics_engine.cache import cached_summary
from cloudops_analytics_engine.db import get_session_factory
from cloudops_analytics_engine.kafka_client import (
    TELEMETRY_TOPIC,
    publish_messages,
)
from cloudops_analytics_engine.metrics import MetricsCollector
from cloudops_analytics_engine.repository import (
    get_revision,
    insert_events,
)
from cloudops_analytics_engine.schemas import AnalyticsRequest, TelemetryBatch

app = FastAPI(
    title="CloudOps Analytics Engine",
    version="3.0.0-dev",
    description="Cloud telemetry ingestion and analytics API",
)


@app.get("/health/live")
def liveness() -> dict:

    return {"status": "ok"}


@app.post("/v1/analytics")
def analyze_telemetry(payload: AnalyticsRequest) -> dict:

    records = [item.to_record() for item in payload.records]

    metrics = MetricsCollector().collect(records)

    analytics = AdvancedAnalytics().analyze(records)

    return {
        "metrics": asdict(metrics),
        "latency_percentiles": analytics.latency_percentiles,
        "service_summary": (analytics.service_summary.to_dict(orient="records")),
        "error_frequency": (analytics.error_frequency.to_dict(orient="records")),
    }


@app.get("/health/ready")
def readiness() -> dict:

    try:
        factory = get_session_factory()

        with factory() as session:
            get_revision(session)

    except (SQLAlchemyError, RuntimeError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Database is not ready",
        ) from exc

    return {"status": "ready"}


@app.post("/v1/telemetry")
def ingest_telemetry(payload: TelemetryBatch) -> dict:

    try:
        factory = get_session_factory()

        with factory.begin() as session:
            inserted = insert_events(
                session,
                payload.records,
            )

    except (SQLAlchemyError, RuntimeError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Telemetry storage unavailable",
        ) from exc

    return {
        "received": len(payload.records),
        "inserted": inserted,
        "duplicates": len(payload.records) - inserted,
    }


@app.get("/v1/telemetry/summary")
def telemetry_summary(
    response: Response,
    service: str | None = Query(
        default=None,
        min_length=1,
        max_length=100,
    ),
) -> dict:

    try:
        summary, cache_status = cached_summary(service)

        response.headers["X-Cache"] = cache_status

        return summary

    except (SQLAlchemyError, RuntimeError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Telemetry storage unavailable",
        ) from exc


@app.post("/v1/telemetry/publish", status_code=202)
def publish_telemetry(payload: TelemetryBatch) -> dict:

    messages = (
        (
            event.service,
            event.model_dump_json(),
        )
        for event in payload.records
    )

    try:
        published = publish_messages(
            TELEMETRY_TOPIC,
            messages,
        )

    except (
        KafkaException,
        BufferError,
        RuntimeError,
    ) as exc:
        raise HTTPException(
            status_code=503,
            detail="Kafka publication was not fully confirmed",
        ) from exc

    return {
        "published": published,
        "status": "accepted",
    }
