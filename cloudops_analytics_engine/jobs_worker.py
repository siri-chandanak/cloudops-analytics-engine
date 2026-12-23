import logging
import time

from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode
from sqlalchemy import text

from cloudops_analytics_engine.db import get_session_factory
from cloudops_analytics_engine.jobs import (
    claim_job,
    complete_job,
    fail_job,
)
from cloudops_analytics_engine.observability import (
    JOB_RESULTS,
    start_worker_observability,
)
from cloudops_analytics_engine.repository import get_summary

logger = logging.getLogger(__name__)


def main() -> None:

    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s: %(message)s",
    )

    # Initialize Prometheus and OpenTelemetry
    start_worker_observability("cloudops-jobs-worker")

    tracer = trace.get_tracer(__name__)

    # Initialize database session factory
    factory = get_session_factory()

    logger.info("Analytics job worker started")

    try:
        while True:
            # Claim the next available analytics job
            with factory.begin() as session:
                claim = claim_job(session)

            if claim is None:
                time.sleep(1)
                continue

            logger.info(
                "Processing job %s, attempt %d",
                claim.id,
                claim.attempts,
            )

            # Start OpenTelemetry job trace
            with tracer.start_as_current_span("analytics.job") as span:
                span.set_attribute(
                    "cloudops.job.id",
                    str(claim.id),
                )

                span.set_attribute(
                    "cloudops.job.attempt",
                    claim.attempts,
                )

                if claim.service is not None:
                    span.set_attribute(
                        "cloudops.job.service",
                        claim.service,
                    )

                try:
                    # Execute analytics computation
                    with factory.begin() as session:
                        session.execute(text("SET LOCAL statement_timeout = '60s'"))

                        result = get_summary(
                            session,
                            claim.service,
                        )

                    # Persist the completed job result
                    with factory.begin() as session:
                        completed = complete_job(
                            session,
                            claim,
                            result,
                        )

                    if completed:
                        # Record successfully completed job
                        JOB_RESULTS.labels(outcome="completed").inc()

                        span.set_attribute(
                            "cloudops.job.outcome",
                            "completed",
                        )

                        span.set_status(Status(StatusCode.OK))

                        logger.info(
                            "Job %s completed",
                            claim.id,
                        )

                    else:
                        span.set_attribute(
                            "cloudops.job.outcome",
                            "lease_expired",
                        )

                        logger.warning(
                            "Job %s lease expired",
                            claim.id,
                        )

                except Exception as exc:
                    logger.exception(
                        "Analytics job %s failed",
                        claim.id,
                    )

                    # Record exception in OpenTelemetry
                    span.record_exception(exc)

                    span.set_status(
                        Status(
                            StatusCode.ERROR,
                            "Analytics job execution failed",
                        )
                    )

                    span.set_attribute(
                        "cloudops.job.outcome",
                        "failed_attempt",
                    )

                    # Persist failure and apply existing retry policy
                    with factory.begin() as session:
                        failure_recorded = fail_job(
                            session,
                            claim,
                        )

                    if failure_recorded:
                        # Record successfully persisted failed attempt
                        JOB_RESULTS.labels(outcome="failed_attempt").inc()

                    else:
                        logger.warning(
                            "Could not record failure for job %s: "
                            "job lease may have expired",
                            claim.id,
                        )

    except KeyboardInterrupt:
        logger.info("Analytics job worker stopped")


if __name__ == "__main__":
    main()
