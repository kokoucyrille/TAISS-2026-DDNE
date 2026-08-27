"""Le panier moyen se calcule a la requete, jamais dans le fait."""

from app.services.sales import SalesService, panier_moyen


class FauxWarehouse:
    def summary(self):
        return {
            "total_sales": 1_500_000,
            "transactions": 42,
            "best_selling_product": "Riz",
        }

    def by_store(self):
        return [
            {
                "store_id": "ST01",
                "store_name": "Centre",
                "ville": "Lome",
                "transactions": 30,
                "total_sales": 1_000_000,
            }
        ]

    def by_product(self):
        return [
            {
                "product_id": "PR01",
                "product_name": "Riz",
                "categorie": "Alimentaire",
                "quantity": 100,
                "total_sales": 900_000,
            }
        ]

    def dernier_chargement(self):
        return {"lignes_rejetees": 7}


def test_panier_est_un_ratio():
    assert panier_moyen(1_500_000, 42) == 35714.29
    assert panier_moyen(100, 0) == 0.0


def test_metrics_expose_les_six_indicateurs():
    m = SalesService(FauxWarehouse()).metrics()
    assert m["total_sales"] == 1_500_000
    assert m["transactions"] == 42
    assert m["panier_moyen"] == 35714.29
    assert m["transactions_rejetees"] == 7
    assert m["by_store"][0]["total_sales"] == 1_000_000
    assert m["by_product"][0]["total_sales"] == 900_000
