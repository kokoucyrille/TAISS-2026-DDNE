"""Jeu retail volontairement imparfait — seed 42, rejouable.

Anomalies injectees (partie 2 du TP) :
- doublons de sale_id
- dates dans plusieurs formats
- product_id inconnu
- quantity manquante ou negative
- customer_id vide
"""
import csv
import random
from pathlib import Path

SEED = 42
ROOT = Path(__file__).resolve().parents[1] / "data" / "landing"

STORES = [
    ("ST01", "Magasin Lome Centre", "Lome", "Maritime"),
    ("ST02", "Magasin Lome Agoe", "Lome", "Maritime"),
    ("ST03", "Magasin Kara", "Kara", "Kara"),
    ("ST04", "Magasin Sokode", "Sokode", "Centrale"),
    ("ST05", "Magasin Kpalime", "Kpalime", "Plateaux"),
]

PRODUCTS = [
    ("PR01", "Riz 5kg", "Alimentaire", 4500),
    ("PR02", "Huile 1L", "Alimentaire", 1800),
    ("PR03", "Lait en poudre", "Alimentaire", 3200),
    ("PR04", "Sucre 1kg", "Alimentaire", 900),
    ("PR05", "Savon", "Hygiene", 600),
    ("PR06", "Dentifrice", "Hygiene", 1200),
    ("PR07", "Eau 1.5L", "Boissons", 500),
    ("PR08", "Jus d'ananas", "Boissons", 1500),
    ("PR09", "Cahier 200 pages", "Fournitures", 800),
    ("PR10", "Stylo", "Fournitures", 200),
    ("PR11", "Chargeur telephone", "Electroniques", 5500),
    ("PR12", "Ecouteurs", "Electroniques", 3500),
    ("PR13", "T-shirt", "Textile", 4000),
    ("PR14", "Sandales", "Textile", 6500),
    ("PR15", "Pile AA", "Electroniques", 700),
]

PRENOMS = [
    "Kossi", "Ama", "Komi", "Afi", "Yawo", "Esso", "Mawuena", "Kokou",
    "Akouvi", "Mensah", "Sena", "Adjo", "Koffi", "Akossiwa", " Yao",
]
NOMS = [
    "Agbeko", "Lawson", "Mensah", "Koudjo", "Amegbo", "Togbe", "Adabra",
    "Sossou", "Gbedo", "Amedjonekou",
]
SEGMENTS = ["Standard", "Premium", "Etudiant"]


def ecrire(chemin, colonnes, lignes):
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with chemin.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=colonnes)
        w.writeheader()
        w.writerows(lignes)


def main():
    rng = random.Random(SEED)
    customers = []
    for i in range(1, 31):
        customers.append(
            {
                "customer_id": f"CU{i:02d}",
                "nom": rng.choice(NOMS),
                "prenom": rng.choice(PRENOMS).strip(),
                "segment": rng.choice(SEGMENTS),
                "ville": rng.choice(["Lome", "Kara", "Sokode", "Kpalime", "Atakpame"]),
            }
        )

    ecrire(
        ROOT / "stores.csv",
        ["store_id", "nom", "ville", "region"],
        [{"store_id": a, "nom": b, "ville": c, "region": d} for a, b, c, d in STORES],
    )
    ecrire(
        ROOT / "products.csv",
        ["product_id", "nom", "categorie", "prix_catalogue"],
        [
            {"product_id": a, "nom": b, "categorie": c, "prix_catalogue": d}
            for a, b, c, d in PRODUCTS
        ],
    )
    ecrire(
        ROOT / "customers.csv",
        ["customer_id", "nom", "prenom", "segment", "ville"],
        customers,
    )

    jours = [
        ("2026-08-01", "sales_2026_08_01.csv"),
        ("2026-08-02", "sales_2026_08_02.csv"),
        ("2026-08-03", "sales_2026_08_03.csv"),
    ]
    compteur = 1
    for iso, nom_fichier in jours:
        lignes = []
        for _ in range(80):
            produit = rng.choice(PRODUCTS)
            qte = rng.randint(1, 5)
            lignes.append(
                {
                    "sale_id": f"S{compteur:05d}",
                    "sale_date": iso,
                    "store_id": rng.choice(STORES)[0],
                    "customer_id": rng.choice(customers)["customer_id"],
                    "product_id": produit[0],
                    "quantity": qte,
                    "unit_price": produit[3],
                }
            )
            compteur += 1

        # Anomalies volontaires
        lignes.append(dict(lignes[0]))  # doublon
        lignes.append(
            {
                "sale_id": f"S{compteur:05d}",
                "sale_date": "01/08/2026" if iso.endswith("01") else iso.replace("-", "/"),
                "store_id": rng.choice(STORES)[0],
                "customer_id": rng.choice(customers)["customer_id"],
                "product_id": rng.choice(PRODUCTS)[0],
                "quantity": rng.randint(1, 3),
                "unit_price": 1500,
            }
        )
        compteur += 1
        lignes.append(
            {
                "sale_id": f"S{compteur:05d}",
                "sale_date": iso,
                "store_id": rng.choice(STORES)[0],
                "customer_id": rng.choice(customers)["customer_id"],
                "product_id": "PR99",
                "quantity": 1,
                "unit_price": 1000,
            }
        )
        compteur += 1
        lignes.append(
            {
                "sale_id": f"S{compteur:05d}",
                "sale_date": iso,
                "store_id": rng.choice(STORES)[0],
                "customer_id": rng.choice(customers)["customer_id"],
                "product_id": rng.choice(PRODUCTS)[0],
                "quantity": "",
                "unit_price": 900,
            }
        )
        compteur += 1
        lignes.append(
            {
                "sale_id": f"S{compteur:05d}",
                "sale_date": iso,
                "store_id": rng.choice(STORES)[0],
                "customer_id": "",
                "product_id": rng.choice(PRODUCTS)[0],
                "quantity": 2,
                "unit_price": 500,
            }
        )
        compteur += 1
        lignes.append(
            {
                "sale_id": f"S{compteur:05d}",
                "sale_date": iso,
                "store_id": rng.choice(STORES)[0],
                "customer_id": rng.choice(customers)["customer_id"],
                "product_id": rng.choice(PRODUCTS)[0],
                "quantity": -2,
                "unit_price": 800,
            }
        )
        compteur += 1

        ecrire(
            ROOT / "transactions" / nom_fichier,
            ["sale_id", "sale_date", "store_id", "customer_id", "product_id", "quantity", "unit_price"],
            lignes,
        )
        print(f"{nom_fichier}: {len(lignes)} lignes (dont anomalies)")


if __name__ == "__main__":
    main()
