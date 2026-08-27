-- grain: une ligne de fact_sales = une ligne de ticket
--         (un produit, un client, un magasin, une date, identifiee par sale_id)
-- process: vente en magasin

CREATE TABLE IF NOT EXISTS dim_date (
    sk_date     INTEGER PRIMARY KEY,
    date_jour   DATE NOT NULL UNIQUE,
    annee       INTEGER NOT NULL,
    mois        INTEGER NOT NULL,
    jour        INTEGER NOT NULL,
    nom_jour    TEXT NOT NULL,
    semaine     INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_store (
    sk_store    SERIAL PRIMARY KEY,
    nk_store    TEXT NOT NULL UNIQUE,
    nom         TEXT NOT NULL,
    ville       TEXT,
    region      TEXT,
    recu_le     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS dim_product (
    sk_product      SERIAL PRIMARY KEY,
    nk_product      TEXT NOT NULL UNIQUE,
    nom             TEXT NOT NULL,
    categorie       TEXT,
    prix_catalogue  NUMERIC(12, 2),
    recu_le         TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS dim_customer (
    sk_customer SERIAL PRIMARY KEY,
    nk_customer TEXT NOT NULL UNIQUE,
    nom         TEXT,
    prenom      TEXT,
    segment     TEXT,
    ville       TEXT,
    recu_le     TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO dim_customer (nk_customer, nom, prenom, segment, ville)
VALUES ('UNKNOWN', 'Client', 'Inconnu', 'Inconnu', NULL)
ON CONFLICT (nk_customer) DO NOTHING;

-- sale_id est la cle metier : le chargement est rejouable (ON CONFLICT).
CREATE TABLE IF NOT EXISTS fact_sales (
    sale_id       TEXT PRIMARY KEY,
    sk_date       INTEGER NOT NULL REFERENCES dim_date (sk_date),
    sk_store      INTEGER NOT NULL REFERENCES dim_store (sk_store),
    sk_product    INTEGER NOT NULL REFERENCES dim_product (sk_product),
    sk_customer   INTEGER NOT NULL REFERENCES dim_customer (sk_customer),
    quantity      INTEGER NOT NULL CHECK (quantity > 0),
    unit_price    NUMERIC(12, 2) NOT NULL CHECK (unit_price >= 0),
    total_amount  NUMERIC(12, 2) NOT NULL CHECK (total_amount >= 0),
    source_file   TEXT,
    recu_le       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_fact_sales_date    ON fact_sales (sk_date);
CREATE INDEX IF NOT EXISTS idx_fact_sales_store   ON fact_sales (sk_store);
CREATE INDEX IF NOT EXISTS idx_fact_sales_product ON fact_sales (sk_product);

CREATE TABLE IF NOT EXISTS journal_chargements (
    id               BIGSERIAL PRIMARY KEY,
    execution        TEXT NOT NULL,
    fichiers_lus     INTEGER,
    lignes_vues      INTEGER,
    lignes_ecrites   INTEGER,
    lignes_rejetees  INTEGER,
    taux_rejets      NUMERIC(7, 6),
    bronze_prefix    TEXT,
    statut           TEXT NOT NULL DEFAULT 'SUCCESS',
    erreur           TEXT,
    horodatage       TIMESTAMPTZ NOT NULL DEFAULT now()
);
