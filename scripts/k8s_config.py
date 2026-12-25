import base64
import json
import os
import subprocess

COMPOSE_FILES = [
    "compose.yaml",
    "compose.redis.yaml",
    "compose.jobs.yaml",
    "compose.observability.yaml",
    "compose.security.yaml",
]

SERVICES = [
    "postgres",
    "kafka",
    "redis",
    "rate-limit-redis",
    "jaeger",
    "migrate",
    "api",
    "worker",
    "jobs-worker",
]


def load_compose_config() -> dict:
    command = [
        "docker",
        "compose",
        "--env-file",
        ".env",
    ]

    for file in COMPOSE_FILES:
        command.extend(["-f", file])

    command.extend(["config", "--format", "json"])

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True,
    )

    return json.loads(result.stdout)


def encode_value(value: str) -> str:
    return base64.b64encode(value.encode("utf-8")).decode("ascii")


def create_secret(
    service: str,
    environment: dict,
    context: str,
) -> None:
    secret = {
        "apiVersion": "v1",
        "kind": "Secret",
        "metadata": {
            "name": f"{service}-env",
            "namespace": "cloudops",
        },
        "type": "Opaque",
        "data": {
            key: encode_value(str(value))
            for key, value in environment.items()
            if value is not None
        },
    }

    subprocess.run(
        [
            "kubectl",
            "--context",
            context,
            "apply",
            "--server-side",
            "-f",
            "-",
        ],
        input=json.dumps(secret),
        text=True,
        check=True,
    )


def main() -> None:
    context = os.environ.get("KUBE_CONTEXT")

    if not context:
        raise SystemExit("Set KUBE_CONTEXT before running this script")

    config = load_compose_config()
    services = config["services"]

    for service in SERVICES:
        if service not in services:
            raise RuntimeError(f"Missing Compose service: {service}")

        environment = services[service].get("environment", {})

        create_secret(
            service,
            environment,
            context,
        )

    print("Kubernetes configuration created successfully")


if __name__ == "__main__":
    main()
