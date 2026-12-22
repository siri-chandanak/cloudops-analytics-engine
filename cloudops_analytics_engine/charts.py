from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from matplotlib.figure import Figure

from cloudops_analytics_engine.analytics import AnalyticsResult

class ChartGenerator:

    def save_chart(
        self,
        figure: Figure,
        path: Path,
    ) -> Path:

        try:

            figure.tight_layout()

            figure.savefig(
                path,
                dpi=150,
                bbox_inches="tight",
            )

        finally:

            plt.close(figure)

        return path

    def error_frequency_chart(
        self,
        result: AnalyticsResult,
        output_dir: Path,
    ) -> Path:

        figure, ax = plt.subplots(figsize=(10, 6))

        data = result.error_frequency.head(15)

        if data.empty:

            ax.text(
                0.5,
                0.5,
                "No errors recorded",
                ha="center",
                va="center",
                transform=ax.transAxes,
            )

        else:

            ax.barh(
                data["error_label"],
                data["count"],
                color="#dc2626",
            )

            ax.invert_yaxis()

        ax.set_title("Top 15 Application Errors")
        ax.set_xlabel("Number of Errors")
        ax.set_ylabel("Error Code")

        ax.grid(axis="x", alpha=0.2)

        return self.save_chart(
            figure,
            output_dir / "error_frequency.png",
        )

    def request_volume_chart(
        self,
        result: AnalyticsResult,
        output_dir: Path,
    ) -> Path:

        figure, ax = plt.subplots(figsize=(12, 6))

        data = result.minute_summary

        if data.empty:

            ax.text(
                0.5,
                0.5,
                "No request data",
                ha="center",
                va="center",
                transform=ax.transAxes,
            )

        else:

            ax.plot(
                data["minute"],
                data["requests"],
                color="#2563eb",
                marker="o",
                linewidth=2,
            )

            ax.xaxis.set_major_formatter(
                mdates.DateFormatter("%m-%d %H:%M")
            )

            figure.autofmt_xdate()

        ax.set_title("Request Volume Over Time")
        ax.set_xlabel("Time (UTC)")
        ax.set_ylabel("Requests per Minute")

        ax.grid(alpha=0.2)

        return self.save_chart(
            figure,
            output_dir / "request_volume.png",
        )

    def latency_trends_chart(
        self,
        result: AnalyticsResult,
        output_dir: Path,
    ) -> Path:

        figure, ax = plt.subplots(figsize=(12, 6))

        data = result.minute_summary

        if data.empty:

            ax.text(
                0.5,
                0.5,
                "No latency data",
                ha="center",
                va="center",
                transform=ax.transAxes,
            )

        else:

            ax.plot(
                data["minute"],
                data["average_latency_ms"],
                label="Average latency",
                color="#2563eb",
                marker="o",
            )

            ax.plot(
                data["minute"],
                data["p95_latency_ms"],
                label="P95 latency",
                color="#ea580c",
                marker="s",
            )

            ax.xaxis.set_major_formatter(
                mdates.DateFormatter("%m-%d %H:%M")
            )

            ax.legend()

            figure.autofmt_xdate()

        ax.set_title("Request Latency Over Time")
        ax.set_xlabel("Time (UTC)")
        ax.set_ylabel("Latency (ms)")

        ax.grid(alpha=0.2)

        return self.save_chart(
            figure,
            output_dir / "latency_trends.png",
        )

    def generate(
        self,
        result: AnalyticsResult,
        output_dir: Path,
    ) -> list[Path]:

        output_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        return [
            self.error_frequency_chart(result, output_dir),
            self.request_volume_chart(result, output_dir),
            self.latency_trends_chart(result, output_dir),
        ]