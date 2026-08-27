"""Tests de la logique metier — hors Airflow, comme la demo Togo."""

from retail.application.quality import poser_sk_date, transformer

STORES = "store_id,nom,ville,region\nST01,Centre,Lome,Maritime\n"
PRODUCTS = "product_id,nom,categorie,prix_catalogue\nPR01,Riz,Alimentaire,4500\n"
CUSTOMERS = "customer_id,nom,prenom,segment,ville\nCU01,Mensah,Kossi,Standard,Lome\n"


def pack(ventes: str):
    return [
        ("stores.csv", STORES),
        ("products.csv", PRODUCTS),
        ("customers.csv", CUSTOMERS),
        ("sales_2026_08_01.csv", ventes),
    ]


class TestGrain:
    def test_une_ligne_valide_produit_total_amount(self):
        csv = (
            "sale_id,sale_date,store_id,customer_id,product_id,quantity,unit_price\n"
            "S1,2026-08-01,ST01,CU01,PR01,2,4500\n"
        )
        lignes, rejets, vues = transformer(pack(csv))
        assert vues == 1
        assert rejets == []
        assert lignes[0]["total_amount"] == "9000.00"
        assert lignes[0]["quantity"] == 2

    def test_sk_date_yyyyymmdd(self):
        lignes = [{"sale_date": "2026-08-01"}]
        poser_sk_date(lignes)
        assert lignes[0]["sk_date"] == 20260801

    def test_contrat_fournisseur_est_normalise_a_la_frontiere(self):
        fichiers = [
            ("stores.csv", "store_id,store_name,city,country\nS1,Boutique,Lome,Togo\n"),
            (
                "products.csv",
                "product_id,product_name,category,unit_price\nP1,Riz,Food,4500\n",
            ),
            (
                "customers.csv",
                "customer_id,customer_name,city,customer_type\nC1,Afi,Lome,Particulier\n",
            ),
            (
                "sales.csv",
                "transaction_id,transaction_date,store_id,customer_id,product_id,quantity,unit_price\nT1,2026-08-01 10:00:00,S1,C1,P1,2,4500\n",
            ),
        ]
        lignes, rejets, _ = transformer(fichiers)
        assert rejets == []
        assert lignes[0]["sale_id"] == "T1"
        assert lignes[0]["sale_date"] == "2026-08-01"


class TestDoublons:
    def test_deuxieme_sale_id_rejete(self):
        csv = (
            "sale_id,sale_date,store_id,customer_id,product_id,quantity,unit_price\n"
            "S1,2026-08-01,ST01,CU01,PR01,1,4500\n"
            "S1,2026-08-01,ST01,CU01,PR01,1,4500\n"
        )
        lignes, rejets, _ = transformer(pack(csv))
        assert len(lignes) == 1
        assert rejets[0]["motif"] == "doublon"


class TestQualite:
    def test_produit_inconnu_rejete(self):
        csv = (
            "sale_id,sale_date,store_id,customer_id,product_id,quantity,unit_price\n"
            "S1,2026-08-01,ST01,CU01,PR99,1,100\n"
        )
        lignes, rejets, _ = transformer(pack(csv))
        assert lignes == []
        assert rejets[0]["motif"] == "produit inexistant"

    def test_date_slash_normalisee(self):
        csv = (
            "sale_id,sale_date,store_id,customer_id,product_id,quantity,unit_price\n"
            "S1,01/08/2026,ST01,CU01,PR01,1,4500\n"
        )
        lignes, rejets, _ = transformer(pack(csv))
        assert rejets == []
        assert lignes[0]["sale_date"] == "2026-08-01"

    def test_quantite_negative_rejetee(self):
        csv = (
            "sale_id,sale_date,store_id,customer_id,product_id,quantity,unit_price\n"
            "S1,2026-08-01,ST01,CU01,PR01,-2,4500\n"
        )
        _, rejets, _ = transformer(pack(csv))
        assert rejets[0]["motif"] == "quantite non positive"

    def test_client_vide_devient_unknown(self):
        csv = (
            "sale_id,sale_date,store_id,customer_id,product_id,quantity,unit_price\n"
            "S1,2026-08-01,ST01,,PR01,1,4500\n"
        )
        lignes, rejets, _ = transformer(pack(csv))
        assert rejets == []
        assert lignes[0]["customer_id"] == "UNKNOWN"
