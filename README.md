# Retail Data Pipeline — TP F3

IALAB Summer School 2026 (filière Data Engineering & MLOps).

Chaîne reproductible : CSV magasins → MinIO → Airflow → PostgreSQL (étoile) → API FastAPI / Grafana / chat.

Un nouveau fichier dans `data/landing/transactions/` est pris en charge **sans modifier le code**.

## Ce que le projet produit

Une ligne chargée = **une transaction** (un produit, un client, un magasin, une date).  
Mesure principale : `total_amount = quantity × unit_price`.

| Sortie | Adresse |
|---|---|
| Synthèse CA / transactions / panier moyen / rejets | `GET http://localhost:8003/sales/summary` |
| CA par magasin | `GET http://localhost:8003/sales/by-store` |
| CA par produit | `GET http://localhost:8003/sales/by-product` |
| Les six indicateurs | `GET http://localhost:8003/sales/metrics` |
| Documentation OpenAPI | http://localhost:8003/docs |
| Chat (lit l’API, pas les CSV) | http://localhost:8003/chat |

## Reproduire (machine propre)

Prérequis : Docker, Docker Compose, ~5 Go de RAM (NiFi). Ports décalés pour cohabiter avec une autre pile Airflow.

```bash
git clone <url-du-depot>
cd projet_summer_school_ai_lab_2026
cp .env.example .env    # déjà fait par `make up` si .env absent
make up
make check              # ~2 min au premier boot (NiFi)
make migrate            # une fois si le volume Postgres existait déjà
make lancer             # déclenche le DAG retail_sales
make total
curl http://localhost:8003/sales/summary
```

Dans Airflow (http://localhost:8083, `admin` / `admin`) : DAG `retail_sales`, quatre tâches vertes  
`ingest_data` → `validate_data` → `transform_data` → `load_warehouse`.

Tests (hors Airflow) :

```bash
make test
```

## Démonstration « nouveau fichier »

```bash
make demo-fichier    # crée data/landing/transactions/sales_2026_08_04.csv
make lancer
make total
curl http://localhost:8003/sales/summary
```

Comparer le total avant / après. Déposer n’importe quel CSV compatible dans `data/landing/transactions/` produit le même effet.

## Accès des services

| Service | URL | Identifiants |
|---|---|---|
| Airflow | http://localhost:8083 | `admin` / `admin` |
| API | http://localhost:8003/docs | — |
| Chat | http://localhost:8003/chat | — |
| Grafana | http://localhost:3002 | lecture anonyme ; *Ventes magasins* (KPI + CA filtré mois / magasin / produit) et *Santé du pipeline* |
| MinIO | http://localhost:9013 | `minio` / `minio12345` |
| NiFi | https://localhost:8444/nifi | `admin` / `NifiAdmin12!` |
| PostgreSQL (warehouse) | `localhost:5434` | user `retail`, base `retail`, mot de passe `retail` |

NiFi : certificat auto-signé → dans le navigateur, « Avancé » puis continuer vers localhost.  
Si le login NiFi échoue (volume créé avec un autre mot de passe) : `make nifi-reset`, attendre ~2 min.

NiFi est **optionnel** pour la démo : le DAG copie déjà `data/landing/` vers MinIO. Le flux GetFile → PutS3Object se construit une fois dans l’UI si on veut montrer l’ingestion continue.

Deux Postgres : `retail` = ventes ; `airflow` = métadonnées du scheduler. Couper le warehouse n’arrête pas Airflow.

Sur *Ventes magasins*, les listes **Magasin / Produit / Mois** filtrent `v_sales_ligne` (même grain que `fact_sales`). Les KPI bleus du haut restent le total warehouse (vues matérialisées).

## Carte du dépôt (code)

```
data/landing/          CSV sources (stores, products, customers, transactions/)
sql/                   Schéma étoile + vues KPI + v_sales_ligne (filtres Grafana)
src/retail/            Qualité, ingestion MinIO, chargement Postgres
airflow/dags/          DAG retail_sales (orchestration uniquement)
api/                   FastAPI + chat
grafana/               Tableaux provisionnés
k8s/                   Manifestes API (cible, pas le runtime de démo)
tests/                 Qualité + chat sans Docker métier
scripts/check.sh       Santé des conteneurs
```

`data/travail/` = JSON intermédiaires d’un run Airflow (non versionné).

## Commandes

```bash
make aide          # liste
make logs          # journaux Compose
make psql          # shell SQL warehouse
make reset         # vide fact_sales, garde le schéma
make down          # arrête, conserve les volumes
```

## Dépannage rapide

| Symptôme | Action |
|---|---|
| `make check` KO sur NiFi | Attendre 2 min ; certificat : curl utilise `-k` |
| API 404 « aucune vente » | `make lancer` et attendre la fin du DAG |
| Colonnes journal manquantes | `make migrate` |
| Login NiFi refusé | `make nifi-reset` |
| Ports déjà pris | Vérifier `.env` (8083, 8003, 3002, 5434, 9012/9013, 8444) |

## Contributeurs

IA LAB Summer School 2026 · filière F3 (Data Engineering & MLOps).

| Nom | Contact |
|---|---|
| DOLA Koami | koami.dola@fucec-togo.com |
| DAYO Kokou Cyrille  | cyridayo@gmail.com |
| NAMESSI Mazama-Esso |  |
| EPEY Pascal Chirac |  |