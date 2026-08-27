"""Cas d'usage lecture des indicateurs. Independant de FastAPI et de SQL.

Panier moyen = SUM(total_amount) / COUNT(*) a la requete.
Anti-pattern : le stocker dans fact_sales (faux des le 2e GROUP BY).
Grain : une ligne = une ligne de ticket, pas un ticket caisse entier.
"""

from retail.domain.ports import SalesQueryPort


class AucuneVenteError(LookupError):
    """Warehouse vide : le DAG n'a pas encore charge Gold."""


def panier_moyen(chiffre: float, transactions: int) -> float:
    if transactions <= 0:
        return 0.0
    return round(chiffre / transactions, 2)


def _rejets(queries: SalesQueryPort) -> int:
    journal = queries.dernier_chargement()
    if not journal or journal.get("lignes_rejetees") is None:
        return 0
    return int(journal["lignes_rejetees"])


class SalesService:
    def __init__(self, queries: SalesQueryPort):
        self._queries = queries

    def summary(self) -> dict:
        row = self._queries.summary()
        if not row:
            raise AucuneVenteError("Aucune vente chargee")
        ca = float(row["total_sales"])
        n = int(row["transactions"])
        return {
            "total_sales": ca,
            "transactions": n,
            "panier_moyen": panier_moyen(ca, n),
            "transactions_rejetees": _rejets(self._queries),
            "best_selling_product": row["best_selling_product"],
        }

    def by_store(self) -> list[dict]:
        return [
            {
                "store_id": r["store_id"],
                "store_name": r["store_name"],
                "ville": r["ville"],
                "transactions": int(r["transactions"]),
                "total_sales": float(r["total_sales"]),
                "panier_moyen": panier_moyen(
                    float(r["total_sales"]), int(r["transactions"])
                ),
            }
            for r in self._queries.by_store()
        ]

    def by_product(self) -> list[dict]:
        return [
            {
                "product_id": r["product_id"],
                "product_name": r["product_name"],
                "categorie": r["categorie"],
                "quantity": int(r["quantity"]),
                "total_sales": float(r["total_sales"]),
            }
            for r in self._queries.by_product()
        ]

    def metrics(self) -> dict:
        """Les six indicateurs demandes : globaux + coupes magasin / produit."""
        resume = self.summary()
        return {
            "total_sales": resume["total_sales"],
            "transactions": resume["transactions"],
            "panier_moyen": resume["panier_moyen"],
            "transactions_rejetees": resume["transactions_rejetees"],
            "by_store": self.by_store(),
            "by_product": self.by_product(),
        }
