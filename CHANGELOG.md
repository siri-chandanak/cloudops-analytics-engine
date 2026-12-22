# Changelog

## [1.0.0]

### Added

- Multi-format telemetry ingestion
- REST API collection with retries and timeouts
- Record normalization and validation
- Generator-based streaming
- Service-level metrics and error analysis
- Latency percentile calculations
- Pandas analytics and Matplotlib visualizations
- Configurable CLI and environment settings
- Synthetic telemetry generator
- Automated tests and GitHub Actions CI

### Known Limitations

- JSON arrays and API responses are loaded into memory.
- Advanced analytics require in-memory Pandas processing.
- API authentication and pagination are not implemented.