"""Contrats du domaine — le DAG et l'API dependent de ces ports, pas de Postgres."""

from typing import Protocol


class SalesQueryPort(Protocol):
    """Lecture seule du warehouse. Aucun SQL ici."""

    def summary(self) -> dict: ...

    def by_store(self) -> list[dict]: ...

    def by_product(self) -> list[dict]: ...

    def dernier_chargement(self) -> dict | None: ...
