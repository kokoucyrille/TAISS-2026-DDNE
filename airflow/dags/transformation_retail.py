"""Facade DAG : la qualite vit dans src/retail (SRP, tests hors Airflow)."""

from retail.application.quality import (  # noqa: F401
    charger_refs,
    poser_sk_date,
    refs_en_lignes,
    transformer,
    valider_ligne,
)
