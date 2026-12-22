from cloudops_analytics_engine.metrics import Metrics
from cloudops_analytics_engine.analytics import AnalyticsResult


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

def generate_advanced_report(result: AnalyticsResult) -> str:

    lines = [
        "",
        "Advanced Analytics",
        "------------------",
        "",
        "Latency percentiles:",
    ]

    for name, value in result.latency_percentiles.items():

        formatted = (
            f"{value:.2f} ms"
            if value is not None
            else "N/A"
        )

        lines.append(f"{name}: {formatted}")

    lines.extend([
        "",
        "Service summary:",
        result.service_summary.to_string(index=False),
        "",
        "Error frequency:",
        result.error_frequency.to_string(index=False),
        "",
        "Minute-level summary:",
        result.minute_summary.to_string(index=False),
    ])

    return "\n".join(lines)