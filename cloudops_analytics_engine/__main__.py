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

for service, status_code, latency_ms in events:
    total_latency += latency_ms

    if status_code >= 400:
        error_count += 1

    if status_code >= 500:
        server_error_count += 1

average_latency = total_latency / total_requests
error_rate = (error_count / total_requests) * 100
server_error_rate = (server_error_count / total_requests) * 100

print("CloudOps Analytics Report")
print("-------------------------")
print(f"Total requests: {total_requests}")
print(f"Error responses: {error_count}")
print(f"Server errors: {server_error_count}")
print(f"Average latency: {average_latency:.2f} ms")
print(f"Error rate: {error_rate:.2f}%")
print(f"Server error rate: {server_error_rate:.2f}%")