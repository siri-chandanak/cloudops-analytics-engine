import base64
import json
import logging

from confluent_kafka import Consumer, KafkaException
from pydantic import ValidationError

from cloudops_analytics_engine.db import get_session_factory
from cloudops_analytics_engine.kafka_client import (
    DLQ_TOPIC,
    TELEMETRY_TOPIC,
    bootstrap_servers,
    publish_messages,
)
from cloudops_analytics_engine.repository import insert_events
from cloudops_analytics_engine.schemas import TelemetryEvent

logger = logging.getLogger(__name__)


def send_to_dlq(message, error: ValidationError) -> None:

    raw = message.value() or b""

    payload = {
        "source_topic": message.topic(),
        "partition": message.partition(),
        "offset": message.offset(),
        "error_count": error.error_count(),
        "payload_base64": base64.b64encode(raw[:4096]).decode("ascii"),
        "truncated": len(raw) > 4096,
    }

    publish_messages(
        DLQ_TOPIC,
        [
            (
                f"{message.partition()}:{message.offset()}",
                json.dumps(payload),
            )
        ],
    )


def main() -> None:

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s: %(message)s",
    )

    consumer = Consumer(
        {
            "bootstrap.servers": bootstrap_servers(),
            "group.id": "cloudops-db-ingestor-v1",
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
            "enable.auto.offset.store": False,
        }
    )

    factory = get_session_factory()

    consumer.subscribe([TELEMETRY_TOPIC])

    logger.info("Telemetry consumer started")

    try:
        while True:
            message = consumer.poll(1.0)

            if message is None:
                continue

            if message.error():
                raise KafkaException(message.error())

            try:
                event = TelemetryEvent.model_validate_json(message.value() or b"")

            except ValidationError as exc:
                send_to_dlq(message, exc)

                logger.warning("Invalid event sent to dead-letter topic")

            else:
                with factory.begin() as session:
                    inserted = insert_events(
                        session,
                        [event],
                    )

                logger.debug(
                    "Inserted records: %d",
                    inserted,
                )

            offsets = consumer.commit(
                message=message,
                asynchronous=False,
            )

            if offsets is None or any(
                partition.error is not None for partition in offsets
            ):
                raise RuntimeError("Kafka offset commit failed")

    except KeyboardInterrupt:
        logger.info("Consumer stopped")

    finally:
        consumer.close()


if __name__ == "__main__":
    main()
