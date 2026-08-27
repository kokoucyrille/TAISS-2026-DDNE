"""Agent conversationnel sur les indicateurs — bonus recueil TP F3.

OCP : un nouvel intent = une classe handler, sans modifier le chatbot.
DIP : le chatbot parle a SalesService, jamais a Postgres.
Pas de LLM obligatoire : la demo jury tient sans cle API.
"""

from __future__ import annotations

import unicodedata
from typing import Protocol

from app.services.sales import AucuneVenteError, SalesService


def _sans_accent(texte: str) -> str:
    nfkd = unicodedata.normalize("NFKD", texte or "")
    return "".join(c for c in nfkd if not unicodedata.combining(c)).lower()


def _montant(valeur: float) -> str:
    return f"{valeur:,.0f}".replace(",", " ") + " FCFA"


class IntentHandler(Protocol):
    nom: str

    def matches(self, question: str) -> bool: ...

    def repondre(self, sales: SalesService, question: str) -> str: ...


class ResumeHandler:
    nom = "resume"
    _mots = (
        "ca",
        "chiffre",
        "resume",
        "total",
        "meilleur",
        "synthese",
        "summary",
        "combien",
        "global",
        "ensemble",
        "vente",
        "ventes",
    )

    def matches(self, question: str) -> bool:
        q = _sans_accent(question)
        if any(
            m in q
            for m in ("magasin", "store", "ville", "produit", "article", "categorie")
        ):
            return False
        return any(m in q for m in self._mots)

    def repondre(self, sales: SalesService, question: str) -> str:
        s = sales.summary()
        return (
            f"Chiffre d'affaires : {_montant(s['total_sales'])}. "
            f"{s['transactions']} transactions. "
            f"Panier moyen : {_montant(s['panier_moyen'])}. "
            f"{s['transactions_rejetees']} ligne(s) rejetée(s) au dernier chargement. "
            f"Meilleur produit : {s['best_selling_product']}."
        )


class MagasinHandler:
    nom = "magasin"
    _mots = ("magasin", "store", "ville", "region", "lome", "kara", "sokode")

    def matches(self, question: str) -> bool:
        return any(m in _sans_accent(question) for m in self._mots)

    def repondre(self, sales: SalesService, question: str) -> str:
        rows = sales.by_store()
        if not rows:
            return "Aucun magasin dans le warehouse."
        q = _sans_accent(question)
        matches = [
            r
            for r in rows
            if _sans_accent(r["ville"]) in q or _sans_accent(r["store_name"]) in q
        ]
        if len(matches) == 1:
            r = matches[0]
            return (
                f"{r['store_name']} ({r['ville']}) : {_montant(r['total_sales'])}, "
                f"{r['transactions']} transactions."
            )
        cible = matches or rows
        titre = (
            "Magasins correspondants"
            if matches
            else "Classement magasins (CA décroissant)"
        )
        lignes = [
            f"• {r['store_name']} ({r['ville']}) — {_montant(r['total_sales'])}, {r['transactions']} transactions"
            for r in cible
        ]
        return f"{titre} :\n" + "\n".join(lignes)


class ProduitHandler:
    nom = "produit"
    _mots = ("produit", "article", "categorie", "top", "best")

    def matches(self, question: str) -> bool:
        q = _sans_accent(question)
        return any(m in q for m in self._mots)

    def repondre(self, sales: SalesService, question: str) -> str:
        rows = sales.by_product()
        if not rows:
            return "Aucun produit dans le warehouse."
        q = _sans_accent(question)
        for r in rows:
            if (
                _sans_accent(r["product_name"]) in q
                or _sans_accent(r["product_id"]) in q
            ):
                return (
                    f"{r['product_name']} ({r['categorie']}) : "
                    f"{r['quantity']} unités, {_montant(r['total_sales'])}."
                )
        top = rows[:5]
        lignes = [
            f"• {r['product_name']} — {r['quantity']} u., {_montant(r['total_sales'])}"
            for r in top
        ]
        return "Top produits (CA) :\n" + "\n".join(lignes)


class PanierHandler:
    nom = "panier"
    _mots = ("panier", "moyenne", "moyen")

    def matches(self, question: str) -> bool:
        q = _sans_accent(question)
        return any(m in q for m in self._mots)

    def repondre(self, sales: SalesService, question: str) -> str:
        s = sales.summary()
        return (
            f"Panier moyen : {_montant(s['panier_moyen'])} "
            f"(CA / {s['transactions']} transactions)."
        )


class RejetHandler:
    nom = "rejet"
    _mots = ("rejet", "qualite", "anomalie", "invalide", "quarantaine")

    def matches(self, question: str) -> bool:
        return any(m in _sans_accent(question) for m in self._mots)

    def repondre(self, sales: SalesService, question: str) -> str:
        s = sales.summary()
        n = s["transactions_rejetees"]
        if n == 0:
            return "Aucun rejet au dernier chargement (journal_chargements)."
        return (
            f"{n} ligne(s) rejetée(s) au dernier run du DAG "
            f"(doublons, dates, produits inconnus, quantités). "
            f"{s['transactions']} transactions chargées."
        )


class AideHandler:
    nom = "aide"

    def matches(self, question: str) -> bool:
        return True

    def repondre(self, sales: SalesService, question: str) -> str:
        return (
            "Je lis les indicateurs Gold (GET /sales/metrics). "
            "Exemples : « Quel est le CA ? », « Panier moyen », « Transactions rejetées », "
            "« Classement des magasins », « Top produits »."
        )


class RetailChatbot:
    def __init__(
        self, sales: SalesService, handlers: list[IntentHandler] | None = None
    ):
        self._sales = sales
        self._handlers = handlers or [
            RejetHandler(),
            PanierHandler(),
            MagasinHandler(),
            ProduitHandler(),
            ResumeHandler(),
            AideHandler(),
        ]

    def repondre(self, question: str) -> dict:
        q = (question or "").strip()
        if not q:
            return {"reponse": AideHandler().repondre(self._sales, q), "intent": "vide"}
        try:
            for handler in self._handlers:
                if handler.matches(q):
                    return {
                        "reponse": handler.repondre(self._sales, q),
                        "intent": handler.nom,
                    }
        except AucuneVenteError:
            return {
                "reponse": "Le warehouse est vide. Déclenchez le DAG retail_sales d'abord.",
                "intent": "vide_warehouse",
            }
        return {"reponse": AideHandler().repondre(self._sales, q), "intent": "aide"}
