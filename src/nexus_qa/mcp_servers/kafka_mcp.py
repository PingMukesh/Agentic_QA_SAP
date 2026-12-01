"""Kafka MCP Server exposing publish, consume, and schema/correlation assertion tools."""

from __future__ import annotations

import os
from typing import Any

from nexus_qa.adapters.kafka_adapter import KafkaAdapter, LocalKafkaBroker
from nexus_qa.mcp_servers.base_mcp import BaseMCPServer, MCPTool


def build_kafka_mcp_server(adapter: KafkaAdapter | None = None) -> BaseMCPServer:
    """Create a Kafka MCP server backed by real confluent-kafka or LocalKafkaBroker."""
    kafka = adapter or KafkaAdapter(
        mode=os.getenv("KAFKA_MODE", "local"),
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"),
        local_broker=LocalKafkaBroker(),
    )
    server = BaseMCPServer(server_name="kafka-mcp")

    def publish_event(args: dict[str, Any]) -> dict[str, Any]:
        offset = kafka.publish(
            topic=args["topic"],
            payload=args["payload"],
            key=args.get("key"),
            headers=args.get("headers"),
        )
        return {"status": "published", "topic": args["topic"], "offset": offset}

    def consume_events(args: dict[str, Any]) -> dict[str, Any]:
        topic = args["topic"]
        from_offset = int(args.get("from_offset", 0))
        records = kafka._poll_records(topic)
        filtered = [
            {"offset": r.offset, "key": r.key, "value": r.value, "headers": r.headers}
            for r in records
            if r.offset >= from_offset
        ]
        return {"topic": topic, "count": len(filtered), "records": filtered}

    def assert_event(args: dict[str, Any]) -> dict[str, Any]:
        rec = kafka.wait_for_event(
            topic=args["topic"],
            predicate_key=args.get("predicate_key"),
            predicate_value=args.get("predicate_value"),
            required_schema_keys=args.get("required_schema_keys"),
            timeout_sec=float(args.get("timeout_sec", 3.0)),
        )
        return {"matched": True, "offset": rec.offset, "value": rec.value}

    server.register_tool(
        MCPTool(
            name="kafka_publish_event",
            description="Publish a JSON event payload to a Kafka topic.",
            input_schema={
                "type": "object",
                "properties": {
                    "topic": {"type": "string"},
                    "payload": {"type": "object"},
                    "key": {"type": "string"},
                },
                "required": ["topic", "payload"],
            },
            handler=publish_event,
        )
    )
    server.register_tool(
        MCPTool(
            name="kafka_consume_events",
            description="Consume events from a Kafka topic starting at an offset.",
            input_schema={
                "type": "object",
                "properties": {
                    "topic": {"type": "string"},
                    "from_offset": {"type": "integer"},
                },
                "required": ["topic"],
            },
            handler=consume_events,
        )
    )
    server.register_tool(
        MCPTool(
            name="kafka_assert_event",
            description="Wait for a matching Kafka event and validate required schema keys.",
            input_schema={
                "type": "object",
                "properties": {
                    "topic": {"type": "string"},
                    "predicate_key": {"type": "string"},
                    "predicate_value": {},
                    "required_schema_keys": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["topic"],
            },
            handler=assert_event,
        )
    )
    return server


if __name__ == "__main__":
    build_kafka_mcp_server().serve_stdio()
