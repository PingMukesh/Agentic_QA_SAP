"""Kafka streaming adapter supporting real brokers (confluent-kafka) and a local test bus."""

from __future__ import annotations

import json
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any


@dataclass
class KafkaRecord:
    topic: str
    key: str | None
    value: dict[str, Any]
    offset: int
    headers: dict[str, str] = field(default_factory=dict)


class LocalKafkaBroker:
    """Thread-safe in-process Kafka-compatible event bus for local and CI E2E tests."""

    def __init__(self) -> None:
        self._topics: dict[str, list[KafkaRecord]] = defaultdict(list)

    def produce(
        self,
        topic: str,
        value: dict[str, Any],
        key: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> KafkaRecord:
        records = self._topics[topic]
        record = KafkaRecord(
            topic=topic,
            key=key,
            value=value,
            offset=len(records),
            headers=headers or {},
        )
        records.append(record)
        return record

    def consume(self, topic: str, from_offset: int = 0) -> list[KafkaRecord]:
        return list(self._topics[topic][from_offset:])

    def clear(self, topic: str | None = None) -> None:
        if topic is None:
            self._topics.clear()
        else:
            self._topics[topic].clear()


class KafkaAdapter:
    """Produces, consumes, and asserts Kafka event streams across SAP/API boundaries."""

    def __init__(
        self,
        mode: str = "local",
        bootstrap_servers: str = "localhost:9092",
        local_broker: LocalKafkaBroker | None = None,
    ) -> None:
        self.mode = mode
        self.bootstrap_servers = bootstrap_servers
        self.local_broker = local_broker or LocalKafkaBroker()

    def publish(
        self,
        topic: str,
        payload: dict[str, Any],
        key: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> int:
        """Publish an event to Kafka and return the assigned offset (or 0 in real async mode)."""
        if self.mode == "real":
            from confluent_kafka import Producer  # type: ignore[import-not-found]

            producer = Producer({"bootstrap.servers": self.bootstrap_servers})
            producer.produce(
                topic=topic,
                key=key.encode("utf-8") if key else None,
                value=json.dumps(payload).encode("utf-8"),
                headers=[(k, v.encode("utf-8")) for k, v in (headers or {}).items()],
            )
            producer.flush(10.0)
            return 0

        rec = self.local_broker.produce(topic=topic, value=payload, key=key, headers=headers)
        return rec.offset

    def wait_for_event(
        self,
        topic: str,
        *,
        predicate_key: str | None = None,
        predicate_value: Any = None,
        required_schema_keys: list[str] | None = None,
        timeout_sec: float = 5.0,
    ) -> KafkaRecord:
        """Poll a topic until a matching event arrives and validate its schema."""
        deadline = time.monotonic() + timeout_sec
        while time.monotonic() <= deadline:
            records = self._poll_records(topic)
            for rec in records:
                if predicate_key is not None:
                    actual = self._extract_nested(rec.value, predicate_key)
                    if actual != predicate_value:
                        continue
                if required_schema_keys:
                    missing = [k for k in required_schema_keys if k not in rec.value]
                    if missing:
                        raise AssertionError(
                            f"Kafka schema drift on topic '{topic}'; missing keys: {missing}"
                        )
                return rec
            time.sleep(0.05)

        raise AssertionError(
            f"Timed out after {timeout_sec}s waiting for Kafka event on '{topic}' "
            f"matching {predicate_key}={predicate_value}"
        )

    def _poll_records(self, topic: str) -> list[KafkaRecord]:
        if self.mode == "real":
            from confluent_kafka import Consumer  # type: ignore[import-not-found]

            consumer = Consumer(
                {
                    "bootstrap.servers": self.bootstrap_servers,
                    "group.id": f"nexus-qa-{int(time.time())}",
                    "auto.offset.reset": "earliest",
                }
            )
            consumer.subscribe([topic])
            out: list[KafkaRecord] = []
            try:
                msg = consumer.poll(timeout=0.5)
                if msg is not None and not msg.error():
                    out.append(
                        KafkaRecord(
                            topic=topic,
                            key=msg.key().decode("utf-8") if msg.key() else None,
                            value=json.loads(msg.value().decode("utf-8")),
                            offset=msg.offset(),
                        )
                    )
            finally:
                consumer.close()
            return out

        return self.local_broker.consume(topic)

    @staticmethod
    def _extract_nested(data: dict[str, Any], dotted_key: str) -> Any:
        curr: Any = data
        for part in dotted_key.split("."):
            if not isinstance(curr, dict) or part not in curr:
                return None
            curr = curr[part]
        return curr
