"""Qualite retail : types, dates, doublons, FK produit/magasin, total_amount.

Grain retenu : une ligne = une ligne de ticket identifiee par sale_id.
Aucune I/O ici : le module recoit des octets, rend des dicts (SRP).
"""

import csv
import io
import logging
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation

log = logging.getLogger(__name__)

COLONNES_VENTE = (
    "sale_id",
    "sale_date",
    "store_id",
    "customer_id",
    "product_id",
    "quantity",
    "unit_price",
)
FORMATS_DATE = (
    "%Y-%m-%d",
    "%Y-%m-%d %H:%M:%S",
    "%d/%m/%Y",
    "%Y/%m/%d",
    "%d-%m-%Y",
)


def _texte(valeur):
    if valeur is None:
        return ""
    return str(valeur).strip()


def _champ(ligne, *noms):
    """Lit un champ canonique ou l'un de ses alias fournisseur.

    Les fichiers historiques du TP utilisent ``transaction_id`` et
    ``transaction_date`` alors que le contrat interne parle de ``sale_*``.
    Cette adaptation reste a la frontiere du domaine : les couches suivantes
    ne manipulent qu'un vocabulaire unique.
    """
    for nom in noms:
        if nom in ligne:
            return ligne[nom]
    return None


def _lire_csv(nom, corps):
    if isinstance(corps, bytes):
        texte = corps.decode("utf-8-sig")
    else:
        texte = corps
    lecteur = csv.DictReader(io.StringIO(texte))
    if not lecteur.fieldnames:
        raise ValueError(f"{nom}: en-tete absent")
    lecteur.fieldnames = [c.strip().lstrip("\ufeff") for c in lecteur.fieldnames]
    return list(lecteur)


def _date(valeur):
    brut = _texte(valeur)
    for fmt in FORMATS_DATE:
        try:
            return datetime.strptime(brut, fmt).replace(tzinfo=UTC).date()
        except ValueError:
            continue
    return None


def charger_refs(fichiers):
    """fichiers: dict nom -> corps. Retourne ids stores, products, customers, prix."""
    stores, products, customers, prix = set(), set(), {"UNKNOWN"}, {}
    if "stores.csv" in fichiers:
        for row in _lire_csv("stores.csv", fichiers["stores.csv"]):
            sid = _texte(row.get("store_id"))
            if sid:
                stores.add(sid)
    if "products.csv" in fichiers:
        for row in _lire_csv("products.csv", fichiers["products.csv"]):
            pid = _texte(row.get("product_id"))
            if pid:
                products.add(pid)
                try:
                    prix[pid] = Decimal(
                        _texte(_champ(row, "prix_catalogue", "unit_price"))
                    )
                except (InvalidOperation, TypeError):
                    pass
    if "customers.csv" in fichiers:
        for row in _lire_csv("customers.csv", fichiers["customers.csv"]):
            cid = _texte(row.get("customer_id"))
            if cid:
                customers.add(cid)
    return stores, products, customers, prix


def _rejet(fichier, rang, motif, brut):
    return {"fichier": fichier, "rang": rang, "motif": motif, "brut": brut}


def valider_ligne(brut, rang, fichier, deja_vus, stores, products, customers, prix):
    sale_id = _texte(_champ(brut, "sale_id", "transaction_id"))
    if not sale_id:
        return None, _rejet(fichier, rang, "sale_id vide", brut)
    if sale_id in deja_vus:
        return None, _rejet(fichier, rang, "doublon", brut)

    jour = _date(_champ(brut, "sale_date", "transaction_date"))
    if jour is None:
        return None, _rejet(fichier, rang, "date invalide", brut)

    store_id = _texte(brut.get("store_id"))
    if store_id not in stores:
        return None, _rejet(fichier, rang, "magasin inconnu", brut)

    product_id = _texte(brut.get("product_id"))
    if product_id not in products:
        return None, _rejet(fichier, rang, "produit inexistant", brut)

    customer_id = _texte(brut.get("customer_id")) or "UNKNOWN"
    if customer_id not in customers:
        return None, _rejet(fichier, rang, "client inconnu", brut)

    try:
        quantity = int(_texte(brut.get("quantity")))
    except (TypeError, ValueError):
        return None, _rejet(fichier, rang, "quantite invalide", brut)
    if quantity <= 0:
        return None, _rejet(fichier, rang, "quantite non positive", brut)

    prix_brut = _texte(brut.get("unit_price"))
    try:
        unit_price = Decimal(prix_brut) if prix_brut else prix.get(product_id)
    except InvalidOperation:
        unit_price = prix.get(product_id)
    if unit_price is None or unit_price < 0:
        return None, _rejet(fichier, rang, "prix invalide", brut)

    deja_vus.add(sale_id)
    total = (unit_price * quantity).quantize(Decimal("0.01"))
    return {
        "sale_id": sale_id,
        "sale_date": jour.isoformat(),
        "store_id": store_id,
        "customer_id": customer_id,
        "product_id": product_id,
        "quantity": quantity,
        "unit_price": str(unit_price),
        "total_amount": str(total),
        "source_file": fichier,
    }, None


def transformer(fichiers):
    """fichiers: iterable (nom, corps). Retourne lignes valides, rejets, nb lignes vues."""
    par_nom = {nom: corps for nom, corps in fichiers}
    stores, products, customers, prix = charger_refs(par_nom)
    lignes, rejets, deja_vus = [], [], set()
    vues = 0
    for nom, corps in fichiers:
        if not nom.endswith(".csv") or nom in (
            "stores.csv",
            "products.csv",
            "customers.csv",
        ):
            continue
        try:
            bruts = _lire_csv(nom, corps)
        except (UnicodeDecodeError, ValueError) as exc:
            rejets.append(
                {"fichier": nom, "rang": None, "motif": str(exc), "brut": None}
            )
            continue
        vues += len(bruts)
        for rang, brut in enumerate(bruts, start=2):
            ligne, rejet = valider_ligne(
                brut, rang, nom, deja_vus, stores, products, customers, prix
            )
            if rejet:
                rejets.append(rejet)
            else:
                lignes.append(ligne)
    log.info("%d ligne(s) retenue(s), %d rejet(s)", len(lignes), len(rejets))
    return lignes, rejets, vues


def poser_sk_date(lignes):
    """Cle de substitution date = YYYYMMDD. Pas une mesure : une FK."""
    for ligne in lignes:
        jour = datetime.fromisoformat(ligne["sale_date"]).date()
        ligne["sk_date"] = int(jour.strftime("%Y%m%d"))
    return lignes


def refs_en_lignes(fichiers):
    """Normalise les trois referentiels pour le chargement des dimensions."""
    par_nom = {nom: corps for nom, corps in fichiers}
    stores = (
        [
            {
                "store_id": _texte(r.get("store_id")),
                "nom": _texte(_champ(r, "nom", "store_name")),
                "ville": _texte(_champ(r, "ville", "city")) or None,
                "region": _texte(_champ(r, "region", "country")) or None,
            }
            for r in _lire_csv("stores.csv", par_nom["stores.csv"])
        ]
        if "stores.csv" in par_nom
        else []
    )
    products = (
        [
            {
                "product_id": _texte(r.get("product_id")),
                "nom": _texte(_champ(r, "nom", "product_name")),
                "categorie": _texte(_champ(r, "categorie", "category")) or None,
                "prix_catalogue": _texte(_champ(r, "prix_catalogue", "unit_price"))
                or "0",
            }
            for r in _lire_csv("products.csv", par_nom["products.csv"])
        ]
        if "products.csv" in par_nom
        else []
    )
    customers = (
        [
            {
                "customer_id": _texte(r.get("customer_id")),
                "nom": _texte(_champ(r, "nom", "customer_name")),
                "prenom": None,
                "segment": _texte(_champ(r, "segment", "customer_type")) or None,
                "ville": _texte(_champ(r, "ville", "city")) or None,
            }
            for r in _lire_csv("customers.csv", par_nom["customers.csv"])
        ]
        if "customers.csv" in par_nom
        else []
    )
    return stores, products, customers
