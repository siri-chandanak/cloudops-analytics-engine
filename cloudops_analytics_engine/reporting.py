from cloudops_analytics_engine.metrics import Metrics


class ReportGenerator:

    def generate(self, metrics: Metrics) -> str:

        lines = [
            "CloudOps Analytics Report",
            "-------------------------",
            f"Total requests: {metrics.total_requests}",
            f"Error responses: {metrics.error_count}",
            f"Server errors: {metrics.server_error_count}",
            f"Average latency: {metrics.average_latency:.2f} ms",
            f"Error rate: {metrics.error_rate:.2f}%",
            f"Server error rate: {metrics.server_error_rate:.2f}%",
            f"Unique services: {len(metrics.service_counts)}",
            "",
            "Requests by service:",
        ]

        for service, count in sorted(
            metrics.service_counts.items()
        ):
            lines.append(f"{service}: {count}")

        lines.append("")
        lines.append("Errors by HTTP status:")

        for status, count in sorted(
            metrics.error_status_counts.items()
        ):
            lines.append(f"{status}: {count}")

        return "\n".join(lines)