import logging
import os
from datetime import UTC, datetime
from time import perf_counter
from urllib.parse import urlsplit
from uuid import uuid4

from gevent import sleep
from locust import HttpUser, between, tag, task
from locust.exception import StopUser

from cloudops_analytics_engine.schemas import TelemetryEvent


logger = logging.getLogger(__name__)

BATCH_SIZE = int(
    os.getenv("CLOUDOPS_LOADTEST_BATCH_SIZE", "10")
)

SERVICE = "loadtest-api-gateway"

JOB_TIMEOUT_SECONDS = 60


# --------------------------------------------------
# Validate benchmark configuration
# --------------------------------------------------

if not 1 <= BATCH_SIZE <= 100:
    raise ValueError(
        "Load-test batch size must be between 1 and 100"
    )


# --------------------------------------------------
# Generate synthetic telemetry
# --------------------------------------------------

def make_batch() -> dict:

    records = []

    for index in range(BATCH_SIZE):

        records.append(
            {
                "event_id": str(uuid4()),
                "timestamp": datetime.now(UTC).isoformat(),
                "service": SERVICE,
                "method": "GET",
                "endpoint": f"/api/resource/{index % 5}",
                "status_code": (
                    500 if index % 10 == 9 else 200
                ),
                "latency_ms": 40 + (index * 17) % 960,
            }
        )

    return {
        "records": records,
    }


# Validate one example against the real application schema.
# This fails early if your telemetry contract differs.

TelemetryEvent.model_validate(
    make_batch()["records"][0]
)


# --------------------------------------------------
# Validate HTTP response
# --------------------------------------------------

def checked_response(response, expected_status):

    if response.status_code != expected_status:

        response.failure(
            f"Expected HTTP {expected_status}, "
            f"received {response.status_code}"
        )

        return None

    try:
        body = response.json()

    except ValueError:

        response.failure("Response was not valid JSON")

        return None

    if not isinstance(body, dict):

        response.failure("Expected a JSON object")

        return None

    return body


# --------------------------------------------------
# Common authenticated virtual user
# --------------------------------------------------

class CloudOpsUser(HttpUser):

    abstract = True

    host = "http://127.0.0.1:8080"

    wait_time = between(0.5, 1.5)

    key_env = ""

    def on_start(self):

        # Prevent accidental load testing of external systems.
        hostname = urlsplit(self.host).hostname

        if hostname not in {
            "localhost",
            "127.0.0.1",
            "::1",
        }:
            logger.error(
                "Load testing is restricted to localhost"
            )

            raise StopUser()

        api_key = os.getenv(self.key_env)

        if not api_key:

            logger.error(
                "Required API key variable is missing: %s",
                self.key_env,
            )

            raise StopUser()

        self.client.headers.update(
            {
                "X-API-Key": api_key,
            }
        )


# --------------------------------------------------
# Writer virtual users
# --------------------------------------------------

class WriterUser(CloudOpsUser):

    weight = 1

    key_env = "CLOUDOPS_LOADTEST_WRITER_KEY"

    @tag("direct")
    @task(1)
    def direct_ingestion(self):

        payload = make_batch()

        with self.client.post(
            "/v1/telemetry",
            json=payload,
            name="/v1/telemetry",
            timeout=30,
            catch_response=True,
        ) as response:

            body = checked_response(response, 200)

            if body is None:
                return

            if body.get("inserted") != BATCH_SIZE:

                response.failure(
                    "Not all unique records were inserted"
                )

    @tag("kafka")
    @task(2)
    def kafka_ingestion(self):

        payload = make_batch()

        with self.client.post(
            "/v1/telemetry/publish",
            json=payload,
            name="/v1/telemetry/publish",
            timeout=30,
            catch_response=True,
        ) as response:

            body = checked_response(response, 202)

            if body is None:
                return

            if body.get("published") != BATCH_SIZE:

                response.failure(
                    "Not all messages were published"
                )


# --------------------------------------------------
# Analyst virtual users
# --------------------------------------------------

class AnalystUser(CloudOpsUser):

    weight = 1

    key_env = "CLOUDOPS_LOADTEST_ANALYST_KEY"

    @task
    def read_summary(self):

        with self.client.get(
            "/v1/telemetry/summary",
            params={
                "service": SERVICE,
            },
            name="/v1/telemetry/summary",
            timeout=30,
            catch_response=True,
        ) as response:

            body = checked_response(response, 200)

            if body is None:
                return

            if "total_requests" not in body:

                response.failure(
                    "Telemetry summary is incomplete"
                )


# --------------------------------------------------
# Background analytics job users
# --------------------------------------------------

class JobsUser(CloudOpsUser):

    key_env = "CLOUDOPS_LOADTEST_ANALYST_KEY"

    wait_time = between(5, 10)

    def record_job_result(
        self,
        started: float,
        error: str | None = None,
    ) -> None:

        self.environment.events.request.fire(
            request_type="JOB",
            name="Summary job end-to-end",
            response_time=(
                perf_counter() - started
            ) * 1000,
            response_length=0,
            response=None,
            context={},
            exception=(
                RuntimeError(error)
                if error is not None
                else None
            ),
        )

    @task
    def execute_summary_job(self):

        started = perf_counter()

        job_id = None

        # Submit the analytics job.
        with self.client.post(
            "/v1/jobs/summary",
            json={
                "service": SERVICE,
            },
            name="/v1/jobs/summary",
            timeout=15,
            catch_response=True,
        ) as response:

            body = checked_response(response, 202)

            if body is not None:

                job_id = body.get("job_id")

                if not job_id:

                    response.failure(
                        "Job ID missing from response"
                    )

        if not job_id:

            self.record_job_result(
                started,
                "Job submission failed",
            )

            return

        deadline = (
            started + JOB_TIMEOUT_SECONDS
        )

        # Poll until the job reaches a terminal state.
        while perf_counter() < deadline:

            sleep(1)

            with self.client.get(
                f"/v1/jobs/{job_id}",
                name="/v1/jobs/{job_id}",
                timeout=10,
                catch_response=True,
            ) as response:

                body = checked_response(response, 200)

                if body is None:

                    self.record_job_result(
                        started,
                        "Job status request failed",
                    )

                    return

                status = body.get("status")

                if status == "completed":

                    self.record_job_result(started)

                    return

                if status == "failed":

                    response.failure(
                        "Analytics job failed"
                    )

                    self.record_job_result(
                        started,
                        "Analytics job failed",
                    )

                    return

        self.record_job_result(
            started,
            "Analytics job completion timed out",
        )