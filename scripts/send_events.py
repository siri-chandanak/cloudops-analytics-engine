import argparse
import json
import os
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import requests


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--mode",
        choices=["direct", "kafka"],
        default="direct",
    )

    parser.add_argument(
        "--batch-id",
        default="demo-1",
    )

    args = parser.parse_args()

    path = Path(__file__).resolve().parents[1] / "data" / "raw" / "sample.json"

    payload = json.loads(path.read_text(encoding="utf-8"))

    records = []

    for index, record in enumerate(payload[:2]):
        records.append(
            {
                **record,
                "event_id": str(
                    uuid5(
                        NAMESPACE_URL,
                        f"cloudops:{args.batch_id}:{index}",
                    )
                ),
            }
        )

    endpoint = "/v1/telemetry/publish" if args.mode == "kafka" else "/v1/telemetry"

    api_key = os.getenv("CLOUDOPS_CLIENT_API_KEY")

    if not api_key:
        raise SystemExit("Set CLOUDOPS_CLIENT_API_KEY before sending telemetry")

    response = requests.post(
        f"http://127.0.0.1:8080{endpoint}",
        json={"records": records},
        headers={
            "X-API-Key": api_key,
        },
        timeout=30,
    )

    response.raise_for_status()

    print(
        json.dumps(
            response.json(),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
