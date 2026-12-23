import base64
import json
import logging

from confluent_kafka import Consumer, KafkaException
from opentelemetry import trace
from opentelemetry.trace import SpanKind
from pydantic import ValidationError

from cloudops_analytics_engine.db import get_session_factory
from cloudops_analytics_engine.kafka_client import (
    DLQ_TOPIC,
    TELEMETRY_TOPIC,
    bootstrap_servers,
    publish_messages,
)
from cloudops_analytics_engine.observability import (
    extract_kafka_trace_context,
    record_dlq,
    record_ingestion,
    start_worker_observability,
)
from cloudops_analytics_engine.repository import insert_events
from cloudops_analytics_engine.schemas import TelemetryEvent

logger = logging.getLogger(__name__)


def send_to_dlq(
    message,
    error: ValidationError,
) -> None:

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

    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s: %(message)s",
    )

    # Initialize Prometheus and OpenTelemetry
    start_worker_observability("cloudops-kafka-worker")

    tracer = trace.get_tracer(__name__)

    # Initialize database session factory
    factory = get_session_factory()

    # Configure Kafka consumer
    consumer = Consumer(
        {
            "bootstrap.servers": bootstrap_servers(),
            "group.id": "cloudops-db-ingestor-v1",
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
            "enable.auto.offset.store": False,
        }
    )

    try:
        consumer.subscribe([TELEMETRY_TOPIC])

        logger.info("Telemetry consumer started")

        while True:
            message = consumer.poll(1.0)

            if message is None:
                continue

            if message.error():
                raise KafkaException(message.error())

            # Extract distributed trace context
            context = extract_kafka_trace_context(message.headers())

            # Start Kafka consumer trace span
            with tracer.start_as_current_span(
                "kafka.consume",
                context=context,
                kind=SpanKind.CONSUMER,
            ) as span:
                span.set_attribute(
                    "messaging.system",
                    "kafka",
                )

                span.set_attribute(
                    "messaging.destination.name",
                    message.topic(),
                )

                span.set_attribute(
                    "messaging.kafka.partition",
                    message.partition(),
                )

                span.set_attribute(
                    "messaging.kafka.offset",
                    message.offset(),
                )

                try:
                    event = TelemetryEvent.model_validate_json(message.value() or b"")

                except ValidationError as exc:
                    # Publish invalid message to DLQ
                    send_to_dlq(message, exc)

                    # Record successful DLQ publication
                    record_dlq()

                    span.set_attribute(
                        "cloudops.message.outcome",
                        "dlq",
                    )

                    span.set_attribute(
                        "cloudops.validation.error_count",
                        exc.error_count(),
                    )

                    logger.warning("Invalid event sent to dead-letter topic")

                else:
                    # Persist event in PostgreSQL
                    with factory.begin() as session:
                        inserted = insert_events(
                            session,
                            [event],
                        )

                    # Record metrics after successful DB commit
                    record_ingestion(
                        source="kafka",
                        received=1,
                        inserted=inserted,
                    )

                    span.set_attribute(
                        "cloudops.events.inserted",
                        inserted,
                    )

                    span.set_attribute(
                        "cloudops.message.outcome",
                        "inserted" if inserted else "duplicate",
                    )

                    span.set_attribute(
                        "cloudops.telemetry.service",
                        event.service,
                    )

                    logger.debug(
                        "Inserted records: %d",
                        inserted,
                    )

                # Commit Kafka offset only after successful
                # database insertion or DLQ publication
                offsets = consumer.commit(
                    message=message,
                    asynchronous=False,
                )

                if offsets is None or any(
                    partition.error is not None for partition in offsets
                ):
                    raise RuntimeError("Kafka offset commit failed")

                span.set_attribute(
                    "cloudops.kafka.offset_committed",
                    True,
                )

    except KeyboardInterrupt:
        logger.info("Consumer stopped")

    finally:
        consumer.close()


if __name__ == "__main__":
    main()
