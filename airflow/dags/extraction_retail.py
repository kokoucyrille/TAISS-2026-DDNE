"""Facade DAG : l'ingestion vit dans src/retail (testable hors Airflow)."""

from retail.infrastructure.ingest import (  # noqa: F401
    PREFIXES_INTERNES,
    REFS,
    archiver,
    lister_minio_csv,
    lister_refs,
    lister_transactions,
)
