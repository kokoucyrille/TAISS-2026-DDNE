"""Retail : des CSV magasins au star PostgreSQL.

Grain : une ligne de fact_sales represente une ligne de ticket
(un produit, un client, un magasin, une date), identifiee par sale_id.

Le DAG orchestre. Il ne parse pas le CSV, n'ecrit pas de SQL, ne calcule
pas total_amount. Anti-pattern evite : god object (SQL + I/O + qualite).
"""

import datetime as dt
import json
import logging
import os
import pathlib

import boto3
import pendulum
from airflow.decorators import dag, task

from retail.application.quality import poser_sk_date, refs_en_lignes, transformer
from retail.infrastructure.ingest import archiver
from retail.infrastructure.warehouse import PostgresWarehouse

log = logging.getLogger(__name__)

MINIO_ENDPOINT = os.environ.get("MINIO_ENDPOINT", "http://minio:9000")
MINIO_ACCES = os.environ.get("MINIO_ROOT_USER", "minio")
MINIO_SECRET = os.environ.get("MINIO_ROOT_PASSWORD", "minio12345")
MINIO_BUCKET = os.environ.get("MINIO_BUCKET", "retail")
LANDING = os.environ.get("DOSSIER_LANDING", "/opt/airflow/landing")
TRAVAIL = pathlib.Path(os.environ.get("DOSSIER_TRAVAIL", "/opt/airflow/travail"))
# Garde-fou operationnel : un chargement avec trop de rejets est suspect.
# Une equipe d'exploitation peut l'ajuster sans changer le DAG.
MAX_REJECTION_RATE = float(os.environ.get("MAX_REJECTION_RATE", "0.20"))

PG = {
    "host": os.environ.get("PGHOST", "postgres"),
    "port": int(os.environ.get("PGPORT", "5432")),
    "dbname": os.environ.get("PGDATABASE", "retail"),
    "user": os.environ.get("PGUSER", "retail"),
    "password": os.environ.get("PGPASSWORD", "retail"),
    "connect_timeout": 5,
}


def _minio():
    return boto3.client(
        "s3",
        endpoint_url=MINIO_ENDPOINT,
        aws_access_key_id=MINIO_ACCES,
        aws_secret_access_key=MINIO_SECRET,
        region_name="us-east-1",
    )


def _travail(run_id, suffixe):
    TRAVAIL.mkdir(parents=True, exist_ok=True)
    safe = run_id.replace(":", "-")
    return TRAVAIL / f"{safe}_{suffixe}"


@dag(
    dag_id="retail_sales",
    description="Ingere les ventes magasin, les nettoie et charge le star PostgreSQL",
    schedule=None,
    start_date=pendulum.datetime(2026, 8, 1, tz="UTC"),
    catchup=False,
    max_active_runs=1,
    default_args={
        "owner": "summer-school",
        "retries": 3,
        "retry_delay": dt.timedelta(seconds=20),
    },
    tags=["retail", "tp-f3", "star"],
)
def retail_sales():
    @task
    def ingest_data(**contexte):
        """Copie landing -> MinIO brut/jour/, fichiers tels quels."""
        jour = pendulum.now("UTC").format("YYYY-MM-DD")
        # Une execution est immuable : deux runs du meme jour ne s'ecrasent pas.
        # On peut donc rejouer exactement le jeu de fichiers d'un run donne.
        prefixe = f"brut/{jour}/execution={contexte['run_id']}/"
        client = _minio()

        def deposer(relative, corps):
            client.put_object(
                Bucket=MINIO_BUCKET,
                Key=f"{prefixe}{relative}",
                Body=corps,
                ContentType="text/csv; charset=utf-8",
            )

        cles = archiver(LANDING, deposer, client=client, bucket=MINIO_BUCKET)
        if not cles:
            raise ValueError(
                f"Aucun CSV dans {LANDING}. "
                "Deposez stores/products/customers.csv et transactions/*.csv."
            )
        log.info("%d fichier(s) archives sous %s", len(cles), prefixe)
        return {"prefixe": prefixe, "fichiers": cles}

    @task
    def validate_data(ingestion, **contexte):
        """Rejette doublons, dates cassees, produits inconnus, quantites invalides."""
        client = _minio()
        prefixe = ingestion["prefixe"]
        fichiers = []
        for relative in ingestion["fichiers"]:
            cle = f"{prefixe}{relative}"
            corps = client.get_object(Bucket=MINIO_BUCKET, Key=cle)["Body"].read()
            fichiers.append((pathlib.Path(relative).name, corps))

        lignes, rejets, vues = transformer(fichiers)
        for rejet in rejets[:15]:
            log.warning(
                "Rejet (%s) %s:%s",
                rejet["motif"],
                rejet.get("fichier"),
                rejet.get("rang"),
            )

        if not lignes:
            raise ValueError("Aucune ligne valide apres controle qualite.")
        taux_rejets = len(rejets) / vues if vues else 1.0
        if taux_rejets > MAX_REJECTION_RATE:
            raise ValueError(
                f"Qualite insuffisante : {len(rejets)}/{vues} lignes rejetees "
                f"({taux_rejets:.1%}), seuil {MAX_REJECTION_RATE:.1%}."
            )

        chemin = _travail(contexte["run_id"], "valide.json")
        chemin.write_text(json.dumps(lignes, ensure_ascii=False), encoding="utf-8")
        chemin_rejets = _travail(contexte["run_id"], "rejets.json")
        chemin_rejets.write_text(
            json.dumps(rejets, ensure_ascii=False, default=str), encoding="utf-8"
        )
        return {
            "fichier": str(chemin),
            "rejets": str(chemin_rejets),
            "fichiers_lus": len(ingestion["fichiers"]),
            "lignes_vues": vues,
            "lignes_retenues": len(lignes),
            "lignes_rejetees": len(rejets),
            "taux_rejets": taux_rejets,
            "prefixe": prefixe,
            "fichiers": ingestion["fichiers"],
        }

    @task
    def transform_data(validation, **contexte):
        """Mesure additive deja calculee (total_amount). Pose la cle de date."""
        lignes = json.loads(
            pathlib.Path(validation["fichier"]).read_text(encoding="utf-8")
        )
        poser_sk_date(lignes)
        chemin = _travail(contexte["run_id"], "gold.json")
        chemin.write_text(json.dumps(lignes, ensure_ascii=False), encoding="utf-8")
        log.info("%d ligne(s) pretes au chargement", len(lignes))
        sortie = dict(validation)
        sortie["fichier"] = str(chemin)
        return sortie

    @task
    def load_warehouse(gold, **contexte):
        """Upsert dimensions puis faits. Relancer le DAG ne duplique pas."""
        client = _minio()
        prefixe = gold["prefixe"]
        refs = []
        for relative in gold["fichiers"]:
            nom = pathlib.Path(relative).name
            if nom in ("stores.csv", "products.csv", "customers.csv"):
                corps = client.get_object(
                    Bucket=MINIO_BUCKET, Key=f"{prefixe}{relative}"
                )["Body"].read()
                refs.append((nom, corps))
        stores, products, customers = refs_en_lignes(refs)
        lignes = json.loads(pathlib.Path(gold["fichier"]).read_text(encoding="utf-8"))
        n = PostgresWarehouse(PG).load(
            lignes,
            stores,
            products,
            customers,
            journal={
                "execution": contexte["run_id"],
                "fichiers_lus": gold["fichiers_lus"],
                "lignes_vues": gold["lignes_vues"],
                "lignes_rejetees": gold["lignes_rejetees"],
                "taux_rejets": gold["taux_rejets"],
                "bronze_prefix": gold["prefixe"],
            },
        )
        return {"envoyees": n, "rejetees": gold["lignes_rejetees"]}

    load_warehouse(transform_data(validate_data(ingest_data())))


retail_sales()
