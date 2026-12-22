from dataclasses import asdict

from fastapi import FastAPI

from cloudops_analytics_engine.analytics import AdvancedAnalytics
from cloudops_analytics_engine.metrics import MetricsCollector
from cloudops_analytics_engine.schemas import AnalyticsRequest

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
