"""Chargement idempotent du star — adapter Postgres (DIP)."""

import datetime as dt
import logging

import psycopg2
from psycopg2 import sql
from psycopg2.extras import execute_values

log = logging.getLogger(__name__)

JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
VUES = ("v_sales_summary", "v_sales_by_store", "v_sales_by_product")


class PostgresWarehouse:
    def __init__(self, params: dict):
        self._params = params

    def load(self, lignes, stores, products, customers, journal: dict) -> int:
        with psycopg2.connect(**self._params) as connexion:
            with connexion.cursor() as curseur:
                self._dates(curseur, lignes)
                self._stores(curseur, stores)
                self._products(curseur, products)
                self._customers(curseur, customers)
                n = self._faits(curseur, lignes)
                curseur.execute(
                    """
                    INSERT INTO journal_chargements
                        (execution, fichiers_lus, lignes_vues, lignes_ecrites,
                         lignes_rejetees, taux_rejets, bronze_prefix, statut)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, 'SUCCESS')
                    """,
                    (
                        journal["execution"],
                        journal["fichiers_lus"],
                        journal["lignes_vues"],
                        n,
                        journal["lignes_rejetees"],
                        journal["taux_rejets"],
                        journal["bronze_prefix"],
                    ),
                )
            connexion.commit()
        self.refresh_views()
        log.info("%d vente(s) chargee(s)", n)
        return n

    def refresh_views(self) -> None:
        with psycopg2.connect(**self._params) as connexion:
            connexion.autocommit = True
            with connexion.cursor() as curseur:
                for vue in VUES:
                    curseur.execute(
                        sql.SQL("REFRESH MATERIALIZED VIEW {}").format(
                            sql.Identifier(vue)
                        )
                    )

    def _dates(self, curseur, lignes):
        vues = {}
        for ligne in lignes:
            jour = dt.date.fromisoformat(ligne["sale_date"])
            sk = ligne["sk_date"]
            if sk in vues:
                continue
            vues[sk] = (
                sk,
                jour,
                jour.year,
                jour.month,
                jour.day,
                JOURS[jour.weekday()],
                int(jour.strftime("%V")),
            )
        if vues:
            execute_values(
                curseur,
                """
                INSERT INTO dim_date (sk_date, date_jour, annee, mois, jour, nom_jour, semaine)
                VALUES %s ON CONFLICT (sk_date) DO NOTHING
                """,
                list(vues.values()),
            )

    def _stores(self, curseur, stores):
        valeurs = [
            (r["store_id"].strip(), r["nom"].strip(), r.get("ville"), r.get("region"))
            for r in stores
            if r.get("store_id")
        ]
        if not valeurs:
            return
        execute_values(
            curseur,
            """
            INSERT INTO dim_store (nk_store, nom, ville, region, recu_le)
            VALUES %s
            ON CONFLICT (nk_store) DO UPDATE SET
                nom = EXCLUDED.nom, ville = EXCLUDED.ville, region = EXCLUDED.region, recu_le = now()
            """,
            valeurs,
            template="(%s,%s,%s,%s, now())",
        )

    def _products(self, curseur, products):
        valeurs = [
            (
                r["product_id"].strip(),
                r["nom"].strip(),
                r.get("categorie"),
                r.get("prix_catalogue") or 0,
            )
            for r in products
            if r.get("product_id")
        ]
        if not valeurs:
            return
        execute_values(
            curseur,
            """
            INSERT INTO dim_product (nk_product, nom, categorie, prix_catalogue, recu_le)
            VALUES %s
            ON CONFLICT (nk_product) DO UPDATE SET
                nom = EXCLUDED.nom, categorie = EXCLUDED.categorie,
                prix_catalogue = EXCLUDED.prix_catalogue, recu_le = now()
            """,
            valeurs,
            template="(%s,%s,%s,%s, now())",
        )

    def _customers(self, curseur, customers):
        valeurs = [
            (
                r["customer_id"].strip(),
                r.get("nom"),
                r.get("prenom"),
                r.get("segment"),
                r.get("ville"),
            )
            for r in customers
            if r.get("customer_id")
        ]
        if not valeurs:
            return
        execute_values(
            curseur,
            """
            INSERT INTO dim_customer (nk_customer, nom, prenom, segment, ville, recu_le)
            VALUES %s
            ON CONFLICT (nk_customer) DO UPDATE SET
                nom = EXCLUDED.nom, prenom = EXCLUDED.prenom, segment = EXCLUDED.segment,
                ville = EXCLUDED.ville, recu_le = now()
            """,
            valeurs,
            template="(%s,%s,%s,%s,%s, now())",
        )

    def _faits(self, curseur, lignes):
        curseur.execute("SELECT nk_store, sk_store FROM dim_store")
        stores = dict(curseur.fetchall())
        curseur.execute("SELECT nk_product, sk_product FROM dim_product")
        products = dict(curseur.fetchall())
        curseur.execute("SELECT nk_customer, sk_customer FROM dim_customer")
        customers = dict(curseur.fetchall())
        valeurs = [
            (
                l["sale_id"],
                l["sk_date"],
                stores[l["store_id"]],
                products[l["product_id"]],
                customers[l["customer_id"]],
                l["quantity"],
                l["unit_price"],
                l["total_amount"],
                l.get("source_file"),
            )
            for l in lignes
        ]
        execute_values(
            curseur,
            """
            INSERT INTO fact_sales
                (sale_id, sk_date, sk_store, sk_product, sk_customer,
                 quantity, unit_price, total_amount, source_file, recu_le)
            VALUES %s
            ON CONFLICT (sale_id) DO UPDATE SET
                sk_date = EXCLUDED.sk_date, sk_store = EXCLUDED.sk_store,
                sk_product = EXCLUDED.sk_product, sk_customer = EXCLUDED.sk_customer,
                quantity = EXCLUDED.quantity, unit_price = EXCLUDED.unit_price,
                total_amount = EXCLUDED.total_amount, source_file = EXCLUDED.source_file,
                recu_le = now()
            """,
            valeurs,
            template="(%s,%s,%s,%s,%s,%s,%s,%s,%s, now())",
            page_size=500,
        )
        return len(valeurs)
