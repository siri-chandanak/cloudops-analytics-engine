Event = tuple[str, int, float]


def calculate_metrics(
    events: list[Event],
) -> dict[str, int | float]:

    total_requests = len(events)
    total_latency = 0.0
    error_count = 0
    server_error_count = 0

    for _, status_code, latency_ms in events:

        total_latency += latency_ms

        if 400 <= status_code <= 599:
            error_count += 1

        if 500 <= status_code <= 599:
            server_error_count += 1

    return {
        "total_requests": total_requests,
        "error_count": error_count,
        "server_error_count": server_error_count,
        "average_latency": (
            total_latency / total_requests
            if total_requests else 0.0
        ),
        "error_rate": (
            error_count / total_requests * 100
            if total_requests else 0.0
        ),
        "server_error_rate": (
            server_error_count / total_requests * 100
            if total_requests else 0.0
        ),
    }


def count_requests_by_service(
    events: list[Event],
) -> dict[str, int]:

    counts: dict[str, int] = {}

    for service, _, _ in events:
        counts[service] = counts.get(service, 0) + 1

    return counts


def count_error_statuses(
    events: list[Event],
) -> dict[int, int]:

    counts: dict[int, int] = {}

    for _, status_code, _ in events:

        if 400 <= status_code <= 599:
            counts[status_code] = (
                counts.get(status_code, 0) + 1
            )

    return counts