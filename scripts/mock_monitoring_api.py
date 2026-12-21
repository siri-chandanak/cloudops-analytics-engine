import json

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


DATA_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "raw"
    / "sample.json"
)


class MonitoringHandler(BaseHTTPRequestHandler):

    def send_json(self, status: int, data: object) -> None:

        payload = json.dumps(data).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()

        self.wfile.write(payload)

    def do_GET(self) -> None:

        if self.path == "/telemetry":

            try:

                with DATA_PATH.open(encoding="utf-8") as file:
                    data = json.load(file)

                self.send_json(200, data)

            except (OSError, json.JSONDecodeError):

                self.send_json(
                    500,
                    {"error": "Unable to load telemetry"},
                )

        elif self.path == "/unavailable":

            self.send_json(
                503,
                {"error": "Monitoring service unavailable"},
            )

        else:

            self.send_json(404, {"error": "Endpoint not found"})


if __name__ == "__main__":

    server = ThreadingHTTPServer(
        ("127.0.0.1", 8000),
        MonitoringHandler,
    )

    print("Monitoring API: http://127.0.0.1:8000/telemetry")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()