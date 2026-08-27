"""Le chatbot parle au port domaine, jamais a Postgres (DIP)."""

from app.services.chat import RetailChatbot
from app.services.sales import SalesService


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
            },
            {
                "store_id": "ST03",
                "store_name": "Agoe",
                "ville": "Lome",
                "transactions": 10,
                "total_sales": 200_000,
            },
            {
                "store_id": "ST02",
                "store_name": "Kara",
                "ville": "Kara",
                "transactions": 12,
                "total_sales": 500_000,
            },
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
        return {"lignes_rejetees": 7, "lignes_vues": 49, "lignes_ecrites": 42}


def bot():
    return RetailChatbot(SalesService(FauxWarehouse()))


class TestIntents:
    def test_resume_donne_le_ca(self):
        sortie = bot().repondre("Quel est le chiffre d'affaires ?")
        assert sortie["intent"] == "resume"
        assert "1 500 000" in sortie["reponse"]
        assert "Riz" in sortie["reponse"]

    def test_panier_moyen(self):
        sortie = bot().repondre("Quel est le panier moyen ?")
        assert sortie["intent"] == "panier"
        assert "35 714" in sortie["reponse"]

    def test_rejets(self):
        sortie = bot().repondre("Combien de transactions rejetées ?")
        assert sortie["intent"] == "rejet"
        assert "7" in sortie["reponse"]

    def test_magasin_filtre_par_ville(self):
        sortie = bot().repondre("CA à Lomé")
        assert sortie["intent"] == "magasin"
        assert "Centre" in sortie["reponse"]
        assert "Agoe" in sortie["reponse"]
        assert "Kara" not in sortie["reponse"]

    def test_classement_magasins(self):
        sortie = bot().repondre("classement des magasins")
        assert "Centre" in sortie["reponse"]
        assert "Kara" in sortie["reponse"]

    def test_produit_nomme(self):
        sortie = bot().repondre("ventes du produit Riz")
        assert sortie["intent"] == "produit"
        assert "100" in sortie["reponse"]

    def test_aide_si_hors_sujet(self):
        sortie = bot().repondre("quelle est la météo")
        assert sortie["intent"] == "aide"

    def test_warehouse_vide(self):
        class Vide:
            def summary(self):
                return None

            def by_store(self):
                return []

            def by_product(self):
                return []

            def dernier_chargement(self):
                return None

        sortie = RetailChatbot(SalesService(Vide())).repondre("Quel est le CA ?")
        assert sortie["intent"] == "vide_warehouse"
