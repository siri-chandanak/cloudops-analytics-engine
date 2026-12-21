from cloudops_analytics_engine.metrics import (
    Event,
    calculate_metrics,
    count_requests_by_service,
    count_error_statuses,
)


def main() -> None:

    events: list[Event] = [
        ("api-gateway", 200, 120),
        ("orders-service", 201, 80),
        ("orders-service", 500, 950),
        ("payments-service", 503, 410),
        ("api-gateway", 404, 240),
    ]

    metrics = calculate_metrics(events)
    service_counts = count_requests_by_service(events)
    error_counts = count_error_statuses(events)

    print("CloudOps Analytics Report")
    print("-------------------------")
    print(f"Total requests: {metrics['total_requests']}")
    print(f"Average latency: {metrics['average_latency']:.2f} ms")
    print(f"Error rate: {metrics['error_rate']:.2f}%")
    print(f"Server error rate: {metrics['server_error_rate']:.2f}%")
    print(f"Unique services: {len(service_counts)}")

    print("\nRequests by service:")

    for service, count in service_counts.items():
        print(f"{service}: {count}")

    print("\nErrors by HTTP status:")

    for status_code, count in error_counts.items():
        print(f"{status_code}: {count}")


if __name__ == "__main__":
    main()