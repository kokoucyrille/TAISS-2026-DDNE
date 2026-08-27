"""Adapter Postgres — le SQL reste ici, jamais dans un router (SRP)."""

from contextlib import contextmanager

import psycopg2
from psycopg2.extras import RealDictCursor


class PostgresSalesRepository:
    """Implemente SalesQueryPort. Le service ne connait pas psycopg2."""

    def __init__(self, params: dict):
        self._params = params

    @contextmanager
    def _connexion(self):
        conn = psycopg2.connect(**self._params)
        try:
            yield conn
        finally:
            conn.close()

    def summary(self) -> dict | None:
        with (
            self._connexion() as conn,
            conn.cursor(cursor_factory=RealDictCursor) as cur,
        ):
            cur.execute(
                "SELECT total_sales, transactions, best_selling_product FROM v_sales_summary"
            )
            return cur.fetchone()

    def by_store(self) -> list[dict]:
        with (
            self._connexion() as conn,
            conn.cursor(cursor_factory=RealDictCursor) as cur,
        ):
            cur.execute(
                """
                SELECT store_id, store_name, ville, transactions, total_sales
                FROM v_sales_by_store
                ORDER BY total_sales DESC
                """
            )
            return list(cur.fetchall())

    def by_product(self) -> list[dict]:
        with (
            self._connexion() as conn,
            conn.cursor(cursor_factory=RealDictCursor) as cur,
        ):
            cur.execute(
                """
                SELECT product_id, product_name, categorie, quantity, total_sales
                FROM v_sales_by_product
                ORDER BY total_sales DESC
                """
            )
            return list(cur.fetchall())

    def dernier_chargement(self) -> dict | None:
        """Dernier run seulement : SUM(rejets) doublerait a chaque rejeu du DAG."""
        with (
            self._connexion() as conn,
            conn.cursor(cursor_factory=RealDictCursor) as cur,
        ):
            cur.execute(
                """
                SELECT lignes_rejetees, lignes_vues, lignes_ecrites, taux_rejets,
                       bronze_prefix, statut, execution, horodatage
                FROM journal_chargements
                ORDER BY horodatage DESC
                LIMIT 1
                """
            )
            return cur.fetchone()
