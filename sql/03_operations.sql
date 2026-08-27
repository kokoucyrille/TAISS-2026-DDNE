-- Migration idempotente pour les environnements deja initialises.
-- A appliquer avec `make migrate` apres une mise a jour du depot.
ALTER TABLE journal_chargements
    ADD COLUMN IF NOT EXISTS taux_rejets NUMERIC(7, 6),
    ADD COLUMN IF NOT EXISTS bronze_prefix TEXT,
    ADD COLUMN IF NOT EXISTS statut TEXT NOT NULL DEFAULT 'SUCCESS',
    ADD COLUMN IF NOT EXISTS erreur TEXT;

CREATE INDEX IF NOT EXISTS idx_journal_chargements_horodatage
    ON journal_chargements (horodatage DESC);

-- Voir sql/02_vues.sql : contrat de lecture pour les filtres Grafana.
CREATE OR REPLACE VIEW v_sales_ligne AS
SELECT
    f.sale_id,
    f.quantity,
    f.unit_price,
    f.total_amount,
    d.annee,
    d.mois,
    to_char(make_date(d.annee, d.mois, 1), 'YYYY-MM') AS annee_mois,
    s.nom AS magasin,
    s.ville,
    p.nom AS produit,
    p.categorie
FROM fact_sales f
JOIN dim_date d ON d.sk_date = f.sk_date
JOIN dim_store s ON s.sk_store = f.sk_store
JOIN dim_product p ON p.sk_product = f.sk_product;
