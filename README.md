# CloudOps Analytics Engine

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-REST_API-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?logo=postgresql&logoColor=white)
![Kafka](https://img.shields.io/badge/Apache_Kafka-Streaming-231F20?logo=apachekafka&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Containers-2496ED?logo=docker&logoColor=white)
![Kubernetes](https://img.shields.io/badge/Kubernetes-Kind-326CE5?logo=kubernetes&logoColor=white)
![Status](https://img.shields.io/badge/Status-Portfolio_project-blue)

A production-oriented cloud application telemetry and analytics platform built with Python. CloudOps Analytics Engine started as a command-line log analysis tool and evolved into a containerized backend that supports REST API ingestion, asynchronous event processing, persistent storage, caching, background analytics jobs, and application observability.

The project demonstrates how application request telemetry can be collected, validated, processed, analyzed, and exposed through an API or analytical reports.

**Project status:** Development concluded at Step 26.7 of the extended roadmap. The core application and local Kubernetes deployment were implemented. Kubernetes monitoring was partially deployed but not fully validated. This is a portfolio and learning project, not a certified production-ready service.

## Table of contents

- [Features](#features)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [Repository overview](#repository-overview)
- [Getting started](#getting-started)
- [Running the CLI](#running-the-cli)
- [Running with Docker Compose](#running-with-docker-compose)
- [API reference and examples](#api-reference-and-examples)
- [Event streaming and background processing](#event-streaming-and-background-processing)
- [Observability](#observability)
- [Kubernetes deployment](#kubernetes-deployment)
- [Testing and code quality](#testing-and-code-quality)
- [Security](#security)
- [Validation and known limitations](#validation-and-known-limitations)
- [Troubleshooting](#troubleshooting)
- [Future enhancements](#future-enhancements)

## Features

### Telemetry processing and analytics

- CSV, JSON, and text log ingestion with format-specific parsing.
- Input validation and error handling for missing files, unsupported formats, and malformed records.
- Request volume, error frequency, HTTP status code analysis, and service-level aggregations.
- Average request latency and P50, P95, and P99 latency percentiles.
- Pandas-based analysis, Matplotlib visualizations, and summary reports.
- Synthetic telemetry and generator-based processing for large-file workflows.
- Reusable Python modules, object-oriented design, type hints, logging, and configurable CLI options.

### Backend and distributed processing

- FastAPI REST endpoints for direct telemetry ingestion and analytics.
- PostgreSQL persistence using SQLAlchemy and Alembic migrations.
- Kafka-based asynchronous telemetry ingestion, consumer groups, manual offset commits, and dead-letter queue (DLQ) handling.
- Idempotent database ingestion to reduce duplicate event processing during retries.
- Redis-backed summary caching and separate Redis-backed rate limiting.
- Durable background analytics jobs with database-backed job state and worker processing.
- Scoped API-key authentication and authorization.

### Operations and reliability

- Docker images and a multi-service Docker Compose deployment.
- Prometheus application metrics, Grafana visualization, and OpenTelemetry tracing with Jaeger.
- Locust-based load-testing workflow.
- Local Kubernetes deployment with Kind, Deployments, StatefulSets, Services, Jobs, ConfigMaps, Secrets, and persistent volumes.
- Health endpoints, replica scaling, persistent storage recovery, and deployment rollback exercises.
- Initial Helm-based Kubernetes monitoring installation (partial; see limitations).

## Architecture

```mermaid
flowchart LR
    subgraph Clients["Clients"]
        FILE["CSV / JSON / text logs"]
        CLIENT["API clients"]
        CLI["Python CLI"]
        FILE --> CLI
    end

    subgraph Application["CloudOps application"]
        CLI --> ANALYSIS["Pandas analytics"]
        ANALYSIS --> REPORTS["Reports / charts"]

        CLIENT --> API["FastAPI"]
        API --> SECURITY["API-key scopes / rate limits"]
        SECURITY --> DIRECT["Direct ingestion"]
        SECURITY --> PUBLISH["Async ingestion"]
        SECURITY --> SUMMARY["Summary queries"]
        SECURITY --> JOBS["Submit / query jobs"]
    end

    subgraph Processing["Storage and workers"]
        DIRECT --> DB[("PostgreSQL")]
        PUBLISH --> KAFKA["Kafka telemetry topic"]
        KAFKA --> WORKER["Kafka consumer"]
        WORKER --> DB
        WORKER --> DLQ["Dead-letter topic"]
        SUMMARY --> CACHE[("Redis summary cache")]
        SUMMARY --> DB
        JOBS --> DB
        DB --> JOBWORKER["Analytics job worker"]
        JOBWORKER --> DB
        SECURITY --> RATELIMIT[("Rate-limit Redis")]
    end

    subgraph Observability["Application observability"]
        API -. metrics .-> PROM["Prometheus"]
        WORKER -. metrics .-> PROM
        JOBWORKER -. metrics .-> PROM
        PROM --> GRAF["Grafana"]
        API -. traces .-> JAEGER["Jaeger"]
        WORKER -. traces .-> JAEGER
    end
```

### Data flow

1. A CLI user supplies a log file, or an API client sends validated telemetry.
2. Direct ingestion writes events to PostgreSQL; asynchronous ingestion publishes them to Kafka.
3. Kafka consumers validate messages, persist valid events, and route invalid input to a dead-letter topic.
4. Analytics requests aggregate stored events and may reuse cached summaries in Redis.
5. Background analytics requests create durable jobs that workers process independently of the HTTP request.
6. Metrics and traces provide visibility into API performance, processing outcomes, cache behavior, and job execution.

The Docker Compose stack is the primary local demonstration environment. The Kind deployment demonstrates Kubernetes concepts and recovery behavior.

## Technology stack

| Area | Technologies |
| --- | --- |
| Language | Python 3.13 |
| CLI and file handling | Python standard library, pathlib, CSV, JSON |
| Analytics and visualization | Pandas, NumPy, Matplotlib |
| HTTP API and validation | FastAPI, Pydantic, Uvicorn, Requests |
| Database and migrations | PostgreSQL, SQLAlchemy, Psycopg, Alembic |
| Messaging | Apache Kafka, confluent-kafka |
| Caching and rate limiting | Redis |
| Metrics and dashboards | Prometheus, Grafana |
| Distributed tracing | OpenTelemetry, Jaeger |
| Testing and linting | Pytest, pytest-cov, Ruff |
| Performance testing | Locust |
| Containerization | Docker, Docker Compose |
| Orchestration | Kubernetes, Kind, Helm (monitoring chart) |
| Version control and packaging | Git, GitHub, pyproject.toml, pip, virtual environments |

## Repository overview

Key components and configuration files introduced during the project include:

| Path | Purpose |
| --- | --- |
| `cloudops_analytics_engine` (importable Python package) | CLI, parsers, models, metrics, analytics, API, persistence, workers, security and observability |
| `tests/` | Unit and API tests |
| `scripts/` | Synthetic/demo telemetry, API-key generation and Kubernetes configuration helpers |
| `data/`, `output/` | Local input data and generated reports/charts, as applicable |
| `migrations/`, `alembic.ini` | Database schema migrations |
| `Dockerfile`, `.dockerignore` | Application image build configuration |
| `compose.yaml` | Base stack, including API, PostgreSQL, Kafka, and ingestion worker |
| `compose.redis.yaml` | Redis caching configuration |
| `compose.jobs.yaml` | Background jobs worker configuration |
| `compose.observability.yaml` | Prometheus, Grafana, and Jaeger configuration |
| `compose.security.yaml` | API-key configuration and rate-limit Redis |
| `compose.loadtest.yaml` | Local load-test overrides |
| `observability/` | Monitoring and dashboard configuration |
| `k8s/` | Local Kubernetes application and infrastructure manifests |
| `k8s/monitoring/` | Initial Helm monitoring configuration |
| `requirements.txt`, `requirements-dev.txt`, `pyproject.toml` | Dependencies and project/tooling configuration |
| `.gitignore` | Local environment, secrets, caches and generated artifacts exclusion rules |

The importable package may be located under a source directory depending on the repository layout. Generated datasets and reports may be intentionally excluded from version control.

## Getting started

### Prerequisites

- Python 3.13 and pip
- Git
- Docker Desktop or Docker Engine with the Compose plugin (for the service stack)
- kubectl, Kind, and Helm (only for the Kubernetes demonstration)

Use one deployment mode at a time on memory-constrained laptops. For the complete service and monitoring stack, plan for roughly 8 GiB or more of Docker memory if the host has enough physical RAM. Actual requirements depend on the workload. A CLI-only run does not require Docker or Kubernetes.

### Clone and install

```bash
git clone https://github.com/siri-chandanak/cloudops-analytics-engine.git
cd cloudops-analytics-engine

python -m venv .venv
```

Activate the environment:

```bash
# Windows Git Bash
source .venv/Scripts/activate

# Linux / macOS (alternative)
# source .venv/bin/activate
```

Install dependencies and the local package:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
python -m pip install -e .
```

Verify installation:

```bash
python -m cloudops_analytics_engine --help
python -m pytest -v
```

## Running the CLI

The CLI works independently of the distributed service stack.

List supported arguments and options:

```bash
python -m cloudops_analytics_engine --help
```

Process a telemetry file:

```bash
python -m cloudops_analytics_engine path/to/telemetry.csv
```

Replace the example path with an existing file. Use the options shown by `--help` to configure filtering and report generation.

Example CSV data:

```csv
timestamp,service,method,endpoint,status_code,latency_ms
2026-12-21T10:00:00Z,api-gateway,GET,/health,200,120
2026-12-21T10:01:00Z,orders,POST,/orders,500,950
2026-12-21T10:02:00Z,orders,GET,/orders,200,180
2026-12-21T10:03:00Z,payments,POST,/payments,503,750
```

Example outcomes include service-level request and error counts, average latency, latency percentiles, error frequency charts, request-volume charts, and latency trends. Exact report filenames and output options depend on the CLI configuration.

To test error handling:

```bash
python -m cloudops_analytics_engine data/raw/missing.csv
python -m cloudops_analytics_engine data/raw/sample.xml
```

The program should report the missing file or unsupported file format without an unhandled traceback.

## Running with Docker Compose

### Configure local credentials

Use the application's local environment configuration and keep credentials out of Git. If an environment template is included, copy it to a new `.env` without overwriting any existing configuration.

Generate API keys with the project helper:

```bash
python scripts/generate_api_keys.py
```

Follow the script's output to populate `CLOUDOPS_API_KEYS_JSON` in the local `.env` file. Keep the original writer and analyst keys securely; the SHA-256 hashes in the configuration are not usable as API credentials.

If credentials are reset, update the configured hashes and recreate the API container before using the newly generated keys.

### Start the stack

Run the following in Git Bash or a compatible Bash shell:

```bash
dc() {
  docker compose --env-file .env \
    -f compose.yaml \
    -f compose.redis.yaml \
    -f compose.jobs.yaml \
    -f compose.observability.yaml \
    -f compose.security.yaml "$@"
}

dc config --services
dc up -d --build
dc ps -a
```

The Kafka and database initialization jobs are expected to exit successfully after completing their work. Persistent services and workers should remain running.

Check the API:

```bash
curl -i http://127.0.0.1:8080/health/live
curl -i http://127.0.0.1:8080/health/ready
```

Inspect application logs:

```bash
dc logs --tail=100 api worker jobs-worker
```

Stop the stack when finished:

```bash
dc down
```

Do not add `-v` unless you intend to delete the Compose-managed persistent volumes.

## API reference and examples

When the Docker Compose API is available, the default local base URL is:

```text
http://127.0.0.1:8080
```

For the local Kubernetes port-forward example below, substitute port `18080`.

| Method | Endpoint | Purpose | Access |
| --- | --- | --- | --- |
| GET | `/health/live` | Process liveness | Health check |
| GET | `/health/ready` | Database readiness | Health check |
| GET | `/metrics` | Prometheus metrics | Monitoring |
| POST | `/v1/analytics` | Analyze supplied telemetry records | Analytics |
| POST | `/v1/telemetry` | Persist telemetry directly | Ingest |
| POST | `/v1/telemetry/publish` | Publish telemetry asynchronously | Ingest |
| GET | `/v1/telemetry/summary` | Retrieve aggregated stored telemetry | Analytics |
| POST | `/v1/jobs/summary` | Submit a background summary job | Analytics |
| GET | `/v1/jobs/{job_id}` | Retrieve job status and available result | Analytics |

The route descriptions reflect the implemented project workflow. Consult the running API's OpenAPI schema for exact model fields, required values, response codes and security requirements.

If enabled, FastAPI interactive documentation is available at:

- Swagger UI: `http://127.0.0.1:8080/docs`
- OpenAPI schema: `http://127.0.0.1:8080/openapi.json`

### Authenticate locally

Read the original keys into shell variables without echoing them:

```bash
read -rs -p "Writer API key: " WRITER_KEY
echo
read -rs -p "Analyst API key: " ANALYST_KEY
echo

BASE_URL=http://127.0.0.1:8080
```

Do not paste hashes from `.env` in place of plaintext keys.

### Retrieve a telemetry summary

```bash
curl -i \
  -H "X-API-Key: $ANALYST_KEY" \
  "$BASE_URL/v1/telemetry/summary"
```

Filter by service:

```bash
curl -i --get \
  -H "X-API-Key: $ANALYST_KEY" \
  --data-urlencode "service=orders" \
  "$BASE_URL/v1/telemetry/summary"
```

Example summary structure (illustrative values, not benchmark results):

```json
{
  "total_requests": 14,
  "error_count": 7,
  "server_error_count": 7,
  "average_latency": 535.0,
  "error_rate": 50.0,
  "server_error_rate": 50.0,
  "latency_percentiles": {
    "P50": 535.0,
    "P95": 950.0,
    "P99": 950.0
  }
}
```

Latency values are in milliseconds; error rates are percentages. A cache-aware summary response may include an `X-Cache` header.

### Ingest telemetry

Build a JSON file named `telemetry-batch.json` using the `TelemetryBatch` schema exposed by the running API. The batch contains a `records` array of valid telemetry events; check the schema for any required identifiers and timestamp format.

Send that batch directly to the database:

```bash
curl -i -X POST \
  -H "X-API-Key: $WRITER_KEY" \
  -H "Content-Type: application/json" \
  --data-binary @telemetry-batch.json \
  "$BASE_URL/v1/telemetry"
```

Alternatively, publish a batch asynchronously through Kafka:

```bash
curl -i -X POST \
  -H "X-API-Key: $WRITER_KEY" \
  -H "Content-Type: application/json" \
  --data-binary @telemetry-batch.json \
  "$BASE_URL/v1/telemetry/publish"
```

A successful asynchronous publish does not guarantee that the consumer has already stored the event.

### Submit a background analytics job

```bash
curl -i -X POST \
  -H "X-API-Key: $ANALYST_KEY" \
  -H "Content-Type: application/json" \
  -d '{"service":"orders"}' \
  "$BASE_URL/v1/jobs/summary"
```

Use the returned job identifier to check its status:

```bash
JOB_ID="replace-with-returned-job-id"

curl -i \
  -H "X-API-Key: $ANALYST_KEY" \
  "$BASE_URL/v1/jobs/$JOB_ID"
```

Polling is asynchronous; a queued job may not have a result immediately.

## Event streaming and background processing

The Kafka workflow uses:

| Resource | Name |
| --- | --- |
| Telemetry topic | `cloudops.telemetry.v1` |
| Dead-letter topic | `cloudops.telemetry.dlq` |
| Consumer group | `cloudops-db-ingestor-v1` |
| Local broker address inside the deployment | `kafka:9092` |

Valid Kafka events are inserted into PostgreSQL before the consumer commits the corresponding offset. Invalid events are routed to the dead-letter topic before offset acknowledgement. Event identifiers and database-level deduplication are important because a message may be delivered again after a failure.

This is designed around **at-least-once delivery with idempotent persistence**, not a claim of distributed exactly-once processing.

Inspect the consumer group in Docker Compose (Git Bash):

```bash
MSYS_NO_PATHCONV=1 dc exec kafka \
  /opt/kafka/bin/kafka-consumer-groups.sh \
  --bootstrap-server kafka:9092 \
  --group cloudops-db-ingestor-v1 \
  --describe
```

Inspect stored events:

```bash
dc exec postgres psql -U cloudops -d cloudops \
  -c "SELECT service, COUNT(*) FROM telemetry_events GROUP BY service;"
```

The separate analytics jobs worker claims queued jobs from the database, executes summaries, and writes results or failure state independently of API request handling.

## Observability

### Local Docker Compose services

| Service | Local address |
| --- | --- |
| FastAPI | http://127.0.0.1:8080 |
| Prometheus | http://127.0.0.1:9090 |
| Grafana | http://127.0.0.1:3000 |
| Jaeger | http://127.0.0.1:16686 |

Use the mapped ports defined in the Compose configuration if they differ.

### Application metrics

Check the application metrics endpoint:

```bash
curl -s "$BASE_URL/metrics" | grep cloudops_
```

The application exposes metric families for:

- HTTP requests and request duration.
- Inserted, duplicate, and dead-letter telemetry outcomes.
- Kafka publications.
- Cache lookups.
- Background job execution outcomes.

Example PromQL queries (run these in Prometheus or Grafana):

```promql
sum(rate(cloudops_http_requests_total[5m]))
```

```promql
histogram_quantile(
  0.95,
  sum by (le) (rate(cloudops_http_request_duration_seconds_bucket[5m]))
)
```

```promql
sum by (source, outcome) (rate(cloudops_telemetry_events_total[5m]))
```

```promql
sum by (outcome) (rate(cloudops_cache_lookups_total[5m]))
```

Generate API and worker traffic before interpreting rates and latency distributions. Histograms report duration in seconds. Counters belong to individual runtime processes and may reset when a process restarts. Scrape the relevant replicas to aggregate application-wide metrics.

Use Jaeger to explore instrumented operations and trace spans. Metrics and traces complement application logs: metrics show trends, traces show individual execution paths, and logs provide event details.

## Kubernetes deployment

The application was also deployed to a local Kind cluster in the `cloudops` namespace. The Kubernetes implementation uses:

- Namespaced configuration and Secrets.
- StatefulSets and persistent volumes for PostgreSQL and Kafka.
- Initialization Jobs for database migrations and Kafka topic creation.
- Deployments for the API, ingestion workers, and background jobs worker.
- ClusterIP Services for internal communication.

### Deployment outline

These steps are intended for local development. Inspect the manifests and secret-generation helper before deploying to a new cluster.

```bash
# Create a cluster only if one does not already exist.
if ! kind get clusters | grep -qx cloudops; then
  kind create cluster --name cloudops
fi

# Build and import the image tag used by the application manifests.
docker build -t cloudops-engine:25 .
kind load docker-image cloudops-engine:25 --name cloudops

export KUBE_CONTEXT=kind-cloudops

kc() {
  kubectl --context "$KUBE_CONTEXT" -n cloudops "$@"
}

kubectl --context "$KUBE_CONTEXT" apply -f k8s/00-namespace.yaml
kc apply -f k8s/01-configmap.yaml
```

Before applying infrastructure and applications, provision all required Secrets using the local Kubernetes configuration workflow in `scripts/k8s_config.py`. Inspect the helper for its inputs and the target Kubernetes context, use development-only credentials, and do not commit the generated secrets. Verify that the image references in the manifests match the loaded image tag.

```bash
kc get secrets
kc apply -f k8s/02-infrastructure.yaml
kc get pods
kc get pvc
```

Wait for the database and broker to be ready according to their manifests, then run the initialization Jobs:

```bash
kc apply -f k8s/03-init-jobs.yaml
kc wait --for=condition=complete job/migrate --timeout=300s
kc wait --for=condition=complete job/kafka-init --timeout=300s

kc apply -f k8s/04-applications.yaml
kc rollout status deployment/api --timeout=300s
kc rollout status deployment/worker --timeout=300s
kc get pods
```

In a separate terminal, with the same context and helper defined:

```bash
kc port-forward svc/api 18080:8080
```

Verify the API:

```bash
curl -i http://127.0.0.1:18080/health/ready
curl -s http://127.0.0.1:18080/metrics | grep cloudops_
```

### Kubernetes monitoring status

Step 26 introduced initial configuration for the `kube-prometheus-stack` Helm chart in the `monitoring` namespace. Prometheus was observed ready during deployment, but Grafana initialization and other monitoring workloads did not consistently stabilize.

The monitoring namespace may contain a partial Helm release. Inspect it before attempting an upgrade:

```bash
helm list --all -n monitoring --kube-context "$KUBE_CONTEXT"
kubectl --context "$KUBE_CONTEXT" -n monitoring get pods
kubectl --context "$KUBE_CONTEXT" -n monitoring get pvc
```

The remaining Kubernetes monitoring work (application target discovery, dashboard provisioning, alert rules and end-to-end validation) is not part of the completed deliverable. Docker Compose remains the recommended path for application observability demonstrations.

## Testing and code quality

Run the unit and API tests:

```bash
python -m pytest -v
```

Generate coverage:

```bash
python -m pytest --cov=cloudops_analytics_engine --cov-report=term-missing
```

Run linting and formatting checks:

```bash
python -m ruff check .
python -m ruff format --check .
```

A previously recorded test run reported **35 passed tests and one warning**. This was not a fresh run of the final repository revision, so run the commands above to obtain the current status.

### Load testing

The project introduced a Locust test workflow. Use the included test file and user classes if present in the repository, and export the original API keys:

```bash
export CLOUDOPS_LOADTEST_WRITER_KEY="$WRITER_KEY"
export CLOUDOPS_LOADTEST_ANALYST_KEY="$ANALYST_KEY"

python -m locust -f loadtests/locustfile.py \
  --host http://127.0.0.1:8080 \
  --web-host 127.0.0.1 \
  --web-port 8089
```

Open `http://127.0.0.1:8089` and begin with a small test. The load-test Compose overrides are for isolated local testing and should not be used as a security baseline. Record request count, throughput, latency percentiles, failure rate, rate-limit responses and Kafka lag before making performance claims.

## Security

- API credentials are sent through the `X-API-Key` header.
- Configured API-key digests are SHA-256 hashes; protect the original randomly generated keys.
- Separate ingest and analytics scopes limit access to endpoints.
- Redis-backed rate limiting helps control request volume.
- Database credentials, API keys, and Kubernetes Secret manifests must not be committed with real values.
- Bind local development endpoints to loopback where possible.
- Rotate credentials immediately if they are accidentally exposed.
- Use only synthetic or authorized telemetry and avoid logging secrets or sensitive payloads.

Expected authentication behavior:

| Scenario | Expected behavior |
| --- | --- |
| Missing or invalid API key | HTTP 401 |
| Valid writer key used against an analytics-only endpoint | HTTP 403 |
| Rate limit exceeded | HTTP 429 |
| Valid key with the required scope | Request proceeds to normal endpoint processing |

This local demonstration does not replace production TLS, managed secrets, least-privilege database accounts, network policies, or a full security review.

## Validation and known limitations

| Area | Observed result or current status |
| --- | --- |
| Missing files and unsupported formats | Error handling demonstrated |
| HTTP telemetry/API responses | Successful responses demonstrated |
| Python tests | Earlier run: 35 passed; final run not independently verified |
| Kafka consumption | Consumer offsets and database ingestion demonstrated |
| API authorization | Missing/invalid key returned 401; wrong scope returned 403 |
| Deployment scaling | API and Kafka worker replica-scaling exercises performed |
| PostgreSQL persistent storage | 141 telemetry rows observed after PostgreSQL pod recreation |
| Kubernetes rollout rollback | Rollback from an unavailable image tag completed; API readiness returned HTTP 200 |
| Application metrics | `/metrics` returned CloudOps metric families |
| Docker Compose observability | Monitoring/tracing components introduced and exercised |
| Locust benchmark | Workflow introduced; final performance benchmark not verified |
| Original 10,000-record completion test | Target not independently verified in final project validation |
| Kubernetes monitoring | Partial deployment; full stability and alerts/dashboard validation incomplete |

The local Kubernetes monitoring deployment encountered TLS handshake timeouts, container restarts, and resource contention while two Kind control-plane containers shared approximately 3.68 GiB of Docker memory. That observation supports resource pressure as a likely contributing factor; it does not establish a definitive root cause.

Other limitations:

- The local Kubernetes environment uses single-node development infrastructure, not a high-availability production topology.
- The project has not undergone a full production security, disaster recovery, or sustained performance assessment.
- A successful readiness check does not prove every dependent service or asynchronous workflow is healthy.
- The Kafka and database workflows should be tested under failure and retry scenarios before production use.

## Troubleshooting

| Issue | Suggested action |
| --- | --- |
| API returns HTTP 401 | Confirm the original plaintext API key matches the configured hash; recreate the API after rotation. |
| API returns HTTP 403 | Check the key's scope against the requested endpoint. |
| Compose reports a missing variable | Configure the required values in the local `.env` file. |
| Kafka ingestion is delayed | Check broker health, worker logs, consumer-group lag and database ingestion. |
| API connection refused | Verify service health, published ports or the Kubernetes port-forward. |
| Kubernetes `ImagePullBackOff` | Build and import the image into the correct Kind cluster, and verify its tag and pull policy. |
| Kubernetes TLS handshake timeout | Check Docker CPU/memory and active Kind clusters, then verify control-plane readiness. |
| Grafana or Prometheus not ready | Inspect monitoring pod events, logs, persistent volumes and available resources. |

Useful diagnostics:

```bash
docker stats --no-stream
kind get clusters
kc get pods
kc get events --sort-by=.lastTimestamp
```

Avoid deleting the cluster or persistent volumes just to troubleshoot a transient startup or connectivity problem.

## Future enhancements

The project is intentionally closed at Step 26.7. Potential follow-up work:

- Complete Kubernetes monitoring, ServiceMonitors/PodMonitors, dashboard provisioning and alert validation.
- Package the application itself as a Helm chart.
- Add Kubernetes HPA and load-driven scaling tests.
- Implement automated CI/CD and GitOps deployment.
- Run and document reproducible 10,000+ record ingestion and performance benchmarks.
- Add end-to-end integration tests, Kafka lag and database/Redis exporter metrics, and automated backup/restore drills.
- Introduce production TLS, external secret management, network policies and stricter workload isolation.
- Expand infrastructure documentation, release versioning and disaster recovery procedures.

## Learning outcomes

This project demonstrates practical skills in Python engineering, telemetry analysis, API design, event-driven processing, database persistence, caching, security, testing, containerization, Kubernetes operations, and observability.

## Author

GitHub: [siri-chandanak](https://github.com/siri-chandanak)

Repository: [cloudops-analytics-engine](https://github.com/siri-chandanak/cloudops-analytics-engine)
