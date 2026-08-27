-- Vues materialisees lues par l'API et Grafana.
-- Rafraichies par la tache Airflow load_warehouse / rafraichir_vues.

DROP MATERIALIZED VIEW IF EXISTS v_sales_summary CASCADE;
CREATE MATERIALIZED VIEW v_sales_summary AS
SELECT
    1 AS ligne,
    coalesce(sum(total_amount), 0) AS total_sales,
    count(*) AS transactions,
    (
        SELECT p.nom
        FROM fact_sales f
        JOIN dim_product p ON p.sk_product = f.sk_product
        GROUP BY p.nom
        ORDER BY sum(f.total_amount) DESC, p.nom
        LIMIT 1
    ) AS best_selling_product
FROM fact_sales;

DROP MATERIALIZED VIEW IF EXISTS v_sales_by_store CASCADE;
CREATE MATERIALIZED VIEW v_sales_by_store AS
SELECT
    s.nk_store AS store_id,
    s.nom AS store_name,
    s.ville,
    count(*) AS transactions,
    coalesce(sum(f.total_amount), 0) AS total_sales
FROM fact_sales f
JOIN dim_store s ON s.sk_store = f.sk_store
GROUP BY s.nk_store, s.nom, s.ville;

DROP MATERIALIZED VIEW IF EXISTS v_sales_by_product CASCADE;
CREATE MATERIALIZED VIEW v_sales_by_product AS
SELECT
    p.nk_product AS product_id,
    p.nom AS product_name,
    p.categorie,
    coalesce(sum(f.quantity), 0) AS quantity,
    coalesce(sum(f.total_amount), 0) AS total_sales
FROM fact_sales f
JOIN dim_product p ON p.sk_product = f.sk_product
GROUP BY p.nk_product, p.nom, p.categorie;

CREATE UNIQUE INDEX IF NOT EXISTS idx_v_sales_summary     ON v_sales_summary (ligne);
CREATE UNIQUE INDEX IF NOT EXISTS idx_v_sales_by_store    ON v_sales_by_store (store_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_v_sales_by_product  ON v_sales_by_product (product_id);

-- grain: une ligne = une transaction (meme grain que fact_sales).
-- Vue de lecture, pas un nouveau fait : attributs de dim denormalises
-- pour que Grafana / l'API coupent sans recopier les JOIN.
-- Non materialisee : un TRUNCATE de fact_sales est visible tout de suite.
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
