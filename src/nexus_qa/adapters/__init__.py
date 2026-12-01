"""Domain adapters for API, Kafka, SAP/Fiori, SQL, and Git."""

from nexus_qa.adapters.api_adapter import APIAdapter, APIResponseCheck
from nexus_qa.adapters.git_adapter import GitAdapter
from nexus_qa.adapters.kafka_adapter import KafkaAdapter, LocalKafkaBroker
from nexus_qa.adapters.sap_adapter import SAPFioriAdapter
from nexus_qa.adapters.sql_adapter import SQLAdapter

__all__ = [
    "APIAdapter",
    "APIResponseCheck",
    "GitAdapter",
    "KafkaAdapter",
    "LocalKafkaBroker",
    "SAPFioriAdapter",
    "SQLAdapter",
]
