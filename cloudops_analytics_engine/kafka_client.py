import os
from collections.abc import Iterable

from confluent_kafka import Producer

from .observability import inject_kafka_trace_headers

TELEMETRY_TOPIC = "cloudops.telemetry.v1"
DLQ_TOPIC = "cloudops.telemetry.dlq"


def bootstrap_servers() -> str:

    value = os.getenv("CLOUDOPS_KAFKA_BOOTSTRAP_SERVERS")

    if not value:
        raise RuntimeError("Kafka bootstrap servers are not configured")

    return value


def publish_messages(
    topic: str,
    messages: Iterable[tuple[str, str]],
) -> int:

    producer = Producer(
        {
            "bootstrap.servers": bootstrap_servers(),
            "enable.idempotence": True,
            "acks": "all",
            "delivery.timeout.ms": 10000,
        }
    )

    errors = []
    delivered = 0

    def on_delivery(error, message):

        nonlocal delivered

        if error is not None:
            errors.append(str(error))

        else:
            delivered += 1

    headers = inject_kafka_trace_headers()

    for key, value in messages:
        producer.produce(
            topic,
            key=key,
            value=value,
            headers=headers,
            on_delivery=on_delivery,
        )

        producer.poll(0)

    remaining = producer.flush(15)

    if remaining or errors:
        raise RuntimeError("One or more Kafka messages were not confirmed")

    return delivered
