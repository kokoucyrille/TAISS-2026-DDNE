"""Depose les CSV du landing (disque et MinIO) vers le bronze, sans les modifier.

Sources :
- data/landing/ (volume Airflow) — demo « cp un fichier »
- bucket MinIO hors brut/ et quarantaine/ — upload console
"""

import logging
from pathlib import Path

log = logging.getLogger(__name__)

REFS = ("stores.csv", "products.csv", "customers.csv")
PREFIXES_INTERNES = ("brut/", "quarantaine/")


def lister_transactions(dossier_landing):
    """Tous les CSV de transactions/, tries par nom. Aucun nom en dur."""
    racine = Path(dossier_landing) / "transactions"
    if not racine.is_dir():
        return []
    return sorted(p for p in racine.glob("*.csv") if p.is_file())


def lister_refs(dossier_landing):
    racine = Path(dossier_landing)
    return [racine / nom for nom in REFS if (racine / nom).is_file()]


def lister_minio_csv(client, bucket):
    """CSV du bucket qui ne sont pas des copies internes bronze/quarantaine."""
    cles, jeton = [], None
    while True:
        arguments = {"Bucket": bucket}
        if jeton:
            arguments["ContinuationToken"] = jeton
        reponse = client.list_objects_v2(**arguments)
        for objet in reponse.get("Contents", []):
            cle = objet["Key"]
            if not cle.lower().endswith(".csv"):
                continue
            if cle.startswith(PREFIXES_INTERNES):
                continue
            cles.append(cle)
        if not reponse.get("IsTruncated"):
            break
        jeton = reponse.get("NextContinuationToken")
    cles.sort()
    return cles


def _relative_minio(cle):
    """landing/transactions/x.csv -> transactions/x.csv ; x.csv vente -> transactions/x.csv."""
    relative = cle.removeprefix("landing/")
    nom = relative.rsplit("/", 1)[-1]
    if nom in REFS:
        return nom
    if "/" not in relative:
        return f"transactions/{nom}"
    return relative


def archiver(dossier_landing, deposer, client=None, bucket=None):
    """Lit le disque puis MinIO ; deposer(cle_relative, corps)."""
    vus = set()
    deposees = []

    def _deposer(relative, corps):
        if relative in vus:
            return
        deposer(relative, corps)
        vus.add(relative)
        deposees.append(relative)
        log.info("Bronze %s (%d octet(s))", relative, len(corps))

    for chemin in lister_refs(dossier_landing) + lister_transactions(dossier_landing):
        relative = str(chemin.relative_to(dossier_landing))
        _deposer(relative, chemin.read_bytes())

    if client and bucket:
        for cle in lister_minio_csv(client, bucket):
            relative = _relative_minio(cle)
            if relative in vus:
                continue
            corps = client.get_object(Bucket=bucket, Key=cle)["Body"].read()
            _deposer(relative, corps)

    return deposees
