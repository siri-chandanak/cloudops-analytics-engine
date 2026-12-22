
# CloudOps Analytics Engine

A Python-based command-line application for collecting,
processing, validating, and analyzing cloud application telemetry.

The engine converts raw application logs into operational
metrics, latency statistics, visualizations, and reports.

## Features

- CSV, JSON, JSONL, and plain-text log ingestion
- REST API integration with timeouts and retries
- Record validation and corrupt input handling
- Generator-based streaming for CSV, JSONL, and text logs
- HTTP error rates and service-level metrics
- P50, P95, and P99 latency calculations
- Request volume and latency trend analysis
- Matplotlib chart generation
- Configurable command-line filters
- Environment-based configuration and Python logging
- Reproducible synthetic telemetry generation
- Automated tests, Ruff, and GitHub Actions CI

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| Pandas | Advanced data analytics |
| Matplotlib | Chart generation |
| Requests | REST API integration |
| Pytest | Automated testing |
| Ruff | Linting and formatting |
| GitHub Actions | Continuous integration |
| Setuptools | Python packaging |

## Architecture

```mermaid
flowchart TD
    A[CSV / JSON / JSONL / Text] --> C[Parser Layer]
    B[Monitoring REST API] --> C
    C --> D[Normalization and Validation]
    D --> E[LogRecord Model]
    D --> F[Rejected Records]
    E --> G[Streaming Filters]
    G --> H[Metrics Collector]
    G --> I[Advanced Pandas Analytics]
    H --> J[Report Generator]
    I --> J
    I --> K[Chart Generator]
    J --> L[CLI and Text Reports]
    K --> M[PNG Charts]
```

## Installation

Requires Python 3.11 or later.

Clone the repository and create a virtual environment:

```bash
git clone https://github.com/YOUR_USERNAME/cloudops-analytics-engine.git
cd cloudops-analytics-engine
python -m venv .venv
```

Activate the environment on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Windows Git Bash:

```bash
source .venv/Scripts/activate
```

Linux or macOS:

```bash
source .venv/bin/activate
```

Install the application:

```bash
python -m pip install -e .
```

Install development dependencies:

```bash
python -m pip install -e ".[dev]"
```

## Quick Start

```bash
cloudops-analytics-engine --help
```

Analyze CSV telemetry:

```bash
cloudops-analytics-engine data/raw/sample.csv
```

Advanced analytics:

```bash
cloudops-analytics-engine data/raw/sample.csv --analytics
```

Generate reports and charts:

```bash
cloudops-analytics-engine data/raw/sample.csv --charts --save-report
```

## Filtering

Filter by service:

```bash
cloudops-analytics-engine data/raw/sample.csv --service orders-service
```

Analyze error responses:

```bash
cloudops-analytics-engine data/raw/sample.csv --errors-only
```

Analyze high-latency requests:

```bash
cloudops-analytics-engine data/raw/sample.csv --min-latency 500
```

## REST API Integration

Start the mock monitoring API:

```bash
python scripts/mock_monitoring_api.py
```

In a second terminal:

```bash
cloudops-analytics-engine http://127.0.0.1:8000/telemetry --analytics
```

## Configuration

Copy `.env.example` to `.env` to customize application settings.

| Environment variable | Default |
|---|---|
| CLOUDOPS_LOG_LEVEL | INFO |
| CLOUDOPS_OUTPUT_DIR | output |
| CLOUDOPS_API_CONNECT_TIMEOUT | 3 |
| CLOUDOPS_API_READ_TIMEOUT | 10 |
| CLOUDOPS_API_RETRIES | 2 |

## Synthetic Telemetry

Generate 10,000 valid and 100 invalid records:

```bash
python scripts/generate_telemetry.py --records 10000 --corrupt-records 100 --seed 42
```

Analyze the generated dataset:

```bash
cloudops-analytics-engine data/generated/telemetry.csv --charts --save-report
```

## Sample Outputs

### Error Frequency

![Error Frequency](output/charts/error_frequency.png)

### Request Volume

![Request Volume](output/charts/request_volume.png)

### Latency Trends

![Latency Trends](output/charts/latency_trends.png)

View the [sample analytics report](output/reports/summary.txt).

## Testing and Quality Checks

```bash
python -m pytest -v
```

```bash
python -m pytest --cov --cov-report=term-missing
```

```bash
ruff check .
ruff format --check .
```

GitHub Actions runs automated checks on Windows and Ubuntu
with Python 3.11 and 3.13.

## Design Trade-offs

- Basic analytics stream CSV, JSONL, and text records.
- JSON arrays and REST API responses are loaded into memory.
- Advanced Pandas analytics retain filtered records in memory
  to calculate exact percentiles and grouped statistics.
- Invalid records are rejected and counted.
- Unrecoverable source errors terminate processing safely.
- API pagination and authentication are not implemented.

## Future Improvements

- Docker containerization
- FastAPI endpoints
- PostgreSQL telemetry storage
- Prometheus and Grafana integration
- Kubernetes deployment
- ML-based anomaly detection
