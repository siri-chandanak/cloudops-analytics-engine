events = [
    ("api-gateway", 200, 120),
    ("orders-service", 201, 80),
    ("orders-service", 500, 950),
    ("payments-service", 503, 410),
    ("api-gateway", 404, 240),
]

total_requests = len(events)
total_latency = 0
error_count = 0
server_error_count = 0

service_counts = {}
error_status_counts = {}
unique_services = set()
unique_error_statuses = set()

for service, status_code, latency_ms in events:

    total_latency += latency_ms

    unique_services.add(service)

    service_counts[service] = (
        service_counts.get(service, 0) + 1
    )

    if 400 <= status_code <= 599:
        error_count += 1

        unique_error_statuses.add(status_code)

        error_status_counts[status_code] = (
            error_status_counts.get(status_code, 0) + 1
        )

    if 500 <= status_code <= 599:
        server_error_count += 1

average_latency = (
    total_latency / total_requests
    if total_requests else 0
)

error_rate = (
    error_count / total_requests * 100
    if total_requests else 0
)

server_error_rate = (
    server_error_count / total_requests * 100
    if total_requests else 0
)

print("CloudOps Analytics Report")
print("-------------------------")
print(f"Total requests: {total_requests}")
print(f"Average latency: {average_latency:.2f} ms")
print(f"Error rate: {error_rate:.2f}%")
print(f"Server error rate: {server_error_rate:.2f}%")
print(f"Unique services: {len(unique_services)}")

print("\nRequests by service:")

for service, count in service_counts.items():
    print(f"{service}: {count}")

print("\nErrors by HTTP status:")

for status_code, count in error_status_counts.items():
    print(f"{status_code}: {count}")

print("\nUnique error statuses:")
print(sorted(unique_error_statuses))