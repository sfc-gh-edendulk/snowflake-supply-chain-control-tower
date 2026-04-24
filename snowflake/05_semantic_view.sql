USE DATABASE ANALYTICS;
USE SCHEMA CORTEX_APPS;
USE WAREHOUSE COMPUTE_WH;

-- =============================================
-- SEMANTIC VIEW: French NLP interface for Cortex Analyst
-- =============================================

CREATE OR REPLACE SEMANTIC VIEW ANALYTICS.CORTEX_APPS.JEWELRY_SUPPLY_CHAIN_SV
  TABLES (
    kpi AS ANALYTICS.CORTEX_APPS.GOLD_KPI_DAILY
      PRIMARY KEY (DATE, STORE_ID, CATEGORY, METAL_TYPE)
      COMMENT = 'KPIs de vente quotidiens par magasin categorie et type de metal',

    stock AS ANALYTICS.CORTEX_APPS.GOLD_STOCK_RISK_SUMMARY
      PRIMARY KEY (STORE_ID)
      COMMENT = 'Resume du risque de rupture de stock par magasin',

    supplier AS ANALYTICS.CORTEX_APPS.GOLD_SUPPLIER_PERFORMANCE
      PRIMARY KEY (SUPPLIER_ID)
      COMMENT = 'Performance des fournisseurs ponctualite retards derive prix or',

    margin AS ANALYTICS.CORTEX_APPS.GOLD_MARGIN_IMPACT
      PRIMARY KEY (DATE)
      COMMENT = 'Impact quotidien du cours or sur la marge du portfolio produits'
  )
  RELATIONSHIPS (
    kpi (STORE_ID) REFERENCES stock (STORE_ID)
  )
  FACTS (
    kpi.nb_transactions AS kpi.NB_TRANSACTIONS
      COMMENT = 'Nombre de transactions de vente',
    kpi.total_qty_sold AS kpi.TOTAL_QTY_SOLD
      COMMENT = 'Quantite totale unites vendues',
    kpi.chiffre_affaires AS kpi.CHIFFRE_AFFAIRES
      COMMENT = 'Chiffre affaires en EUR - aussi appele CA ou revenus',
    kpi.marge_brute AS kpi.MARGE_BRUTE
      COMMENT = 'Marge brute en EUR',
    kpi.panier_moyen AS kpi.PANIER_MOYEN
      COMMENT = 'Panier moyen ou ticket moyen en EUR par transaction',
    kpi.taux_marge_pct AS kpi.TAUX_MARGE_PCT
      COMMENT = 'Taux de marge brute en pourcentage',
    kpi.gold_price_eur_oz AS kpi.GOLD_PRICE_EUR_OZ
      COMMENT = 'Cours de or en EUR par once',
    stock.nb_ruptures AS stock.NB_RUPTURES
      COMMENT = 'Nombre de references en rupture de stock',
    stock.nb_critiques AS stock.NB_CRITIQUES
      COMMENT = 'Nombre de references en stock critique moins de 3 jours',
    stock.taux_rupture_pct AS stock.TAUX_RUPTURE_PCT
      COMMENT = 'Taux de rupture en pourcentage',
    stock.avg_days_of_stock AS stock.AVG_DAYS_OF_STOCK
      COMMENT = 'Nombre moyen de jours de stock restant',
    supplier.total_pos AS supplier.TOTAL_POS
      COMMENT = 'Nombre total de commandes fournisseur',
    supplier.on_time_pct AS supplier.ON_TIME_PCT
      COMMENT = 'Pourcentage de livraisons a heure',
    supplier.avg_delay_days AS supplier.AVG_DELAY_DAYS
      COMMENT = 'Retard moyen en jours',
    supplier.avg_gold_drift_pct AS supplier.AVG_GOLD_DRIFT_PCT
      COMMENT = 'Derive moyenne du prix or entre commande et livraison',
    margin.gold_price_eur AS margin.GOLD_PRICE_EUR
      COMMENT = 'Cours or en EUR par once',
    margin.avg_portfolio_margin_pct AS margin.AVG_PORTFOLIO_MARGIN_PCT
      COMMENT = 'Marge moyenne du portfolio en pourcent',
    margin.nb_produits_marge_critique AS margin.NB_PRODUITS_MARGE_CRITIQUE
      COMMENT = 'Nombre de produits avec marge inferieure a 15 pourcent',
    margin.nb_produits_marge_negative AS margin.NB_PRODUITS_MARGE_NEGATIVE
      COMMENT = 'Nombre de produits vendus a perte marge negative'
  )
  DIMENSIONS (
    kpi.date_vente AS kpi.DATE
      COMMENT = 'Date de la vente',
    kpi.store_name AS kpi.STORE_NAME
      COMMENT = 'Nom du magasin boutique ou point de vente',
    kpi.city AS kpi.CITY
      COMMENT = 'Ville du magasin',
    kpi.region AS kpi.REGION
      COMMENT = 'Region du magasin',
    kpi.store_type AS kpi.STORE_TYPE
      COMMENT = 'Type de magasin: centre_commercial centre_ville outlet',
    kpi.category AS kpi.CATEGORY
      COMMENT = 'Categorie de produit: Bagues Colliers Bracelets Boucles oreilles Montres',
    kpi.metal_type AS kpi.METAL_TYPE
      COMMENT = 'Type de metal: Or 18K Or 14K Or 9K Argent 925 Acier',
    stock.store_name_stock AS stock.STORE_NAME
      COMMENT = 'Nom du magasin',
    stock.region_stock AS stock.REGION
      COMMENT = 'Region du magasin',
    supplier.supplier_name AS supplier.SUPPLIER_NAME
      COMMENT = 'Nom du fournisseur',
    margin.date_impact AS margin.DATE
      COMMENT = 'Date impact marge'
  )
  METRICS (
    kpi.total_ca AS SUM(kpi.chiffre_affaires)
      COMMENT = 'Chiffre affaires total en EUR',
    kpi.total_marge AS SUM(kpi.marge_brute)
      COMMENT = 'Marge brute totale en EUR',
    kpi.avg_taux_marge AS AVG(kpi.taux_marge_pct)
      COMMENT = 'Taux de marge moyen en pourcentage',
    kpi.total_unites AS SUM(kpi.total_qty_sold)
      COMMENT = 'Total unites vendues',
    stock.total_ruptures AS SUM(stock.nb_ruptures)
      COMMENT = 'Total des ruptures de stock tous magasins',
    stock.avg_autonomie AS AVG(stock.avg_days_of_stock)
      COMMENT = 'Autonomie moyenne de stock en jours'
  )
  COMMENT = 'Vue semantique supply chain bijouterie - Impact du cours or sur les marges et le stock en magasin'
  AI_SQL_GENERATION 'Ce modele represente la supply chain d un retailer bijouterie. Les questions porteront principalement en francais sur: le chiffre d affaires (CA), les marges, l impact du cours de l or, les ruptures de stock en magasin, et la performance fournisseurs. Quand on parle de or il s agit du metal precieux utilise dans la fabrication des bijoux. Le cours de l or impacte directement le cout de revient et donc la marge. Les magasins sont en France.';
