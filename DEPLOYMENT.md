# Deployment Guide

Complete step-by-step instructions to deploy this demo into any Snowflake account.

## Prerequisites

| Requirement | Details |
|------------|---------|
| **Snowflake account** | Enterprise edition or higher (for Cortex Agent) |
| **Snowflake features** | Cortex (for Agent + Semantic View), Dynamic Tables |
| **Role** | `ACCOUNTADMIN` or a role with `CREATE DATABASE`, `CREATE WAREHOUSE`, `CREATE AGENT` |
| **Warehouse** | Any warehouse (default: `COMPUTE_WH`) |
| **Python** | 3.10+ with `snowflake-connector-python`, `requests`, `pandas` |
| **Metal Price API key** | Free tier at [metalpriceapi.com](https://metalpriceapi.com) — ~500 requests/month |
| **Snowflake CLI** | `snow` CLI for Streamlit deployment (optional) |

## Estimated Resources

| Resource | Estimate |
|----------|----------|
| **Credits** | ~0.5-1 credit for data loading + Dynamic Table refresh |
| **Storage** | ~50 MB (8 tables, ~120K rows total) |
| **Deployment time** | ~15-20 minutes |
| **Warehouse size** | XS is sufficient |

## Step 1: Configure Environment

```bash
cp .env.example .env
```

Edit `.env`:
- `METAL_PRICE_API_KEY`: Your API key from [metalpriceapi.com](https://metalpriceapi.com)
- `SNOWFLAKE_CONNECTION_NAME`: Your connection name from `~/.snowflake/connections.toml`

## Step 2: Generate Data

```bash
SNOWFLAKE_CONNECTION_NAME=<your-connection> python3 data/generate_data.py
```

This will:
1. Fetch real gold price data from the Metal Price API (last 4 days)
2. Generate ~1 year of synthetic gold price history calibrated to real market trends
3. Generate synthetic business data (suppliers, products, stores, orders, sales, incidents)
4. Upload all CSVs to `@ANALYTICS.CORTEX_APPS.JEWELRY_STAGE`

> **Note**: If the Metal Price API is unavailable, the script generates fully synthetic prices.

### Customizing Database/Schema

The data generator uses `ANALYTICS.CORTEX_APPS` by default. To change, edit the constants at the top of `data/generate_data.py`:

```python
DB = "YOUR_DATABASE"
SCHEMA = "YOUR_SCHEMA"
STAGE = "JEWELRY_STAGE"
```

Then update the same references in all SQL files under `snowflake/`.

## Step 3: Run SQL Scripts

Execute these scripts **in order** in Snowflake (via Snowsight, SnowSQL, or the Snowflake CLI):

| Script | What it creates |
|--------|----------------|
| `01_setup.sql` | Schema + internal stage |
| `02_bronze.sql` | 8 Bronze tables + COPY INTO from stage |
| `03_silver.sql` | 3 Silver Dynamic Tables (enriched products, POs, inventory risk) |
| `04_gold.sql` | 4 Gold Dynamic Tables (KPIs, stock risk, supplier perf, margin impact) |
| `05_semantic_view.sql` | Semantic View over Gold tables (French labels) |
| `06_agent.sql` | Cortex Agent with `cortex_analyst_text_to_sql` tool |

**Important**: If you changed the database/schema in Step 2, update the `USE DATABASE` and `USE SCHEMA` statements at the top of each SQL file, as well as all fully qualified object references.

### What These Scripts Create

**Objects created** (all in `ANALYTICS.CORTEX_APPS`):
- 8 tables: `BRONZE_GOLD_PRICE_DAILY`, `BRONZE_SUPPLIERS`, `BRONZE_PRODUCTS`, `BRONZE_STORES`, `BRONZE_PURCHASE_ORDERS`, `BRONZE_STORE_INVENTORY`, `BRONZE_DAILY_SALES`, `BRONZE_SUPPLY_INCIDENTS`
- 3 Dynamic Tables: `SILVER_PRODUCTS_ENRICHED`, `SILVER_PO_ENRICHED`, `SILVER_INVENTORY_RISK`
- 4 Dynamic Tables: `GOLD_KPI_DAILY`, `GOLD_STOCK_RISK_SUMMARY`, `GOLD_SUPPLIER_PERFORMANCE`, `GOLD_MARGIN_IMPACT`
- 1 Semantic View: `JEWELRY_SUPPLY_CHAIN_SV`
- 1 Cortex Agent: `JEWELRY_SUPPLY_CHAIN_AGENT`
- 1 Stage: `JEWELRY_STAGE`

**Objects expected** (must exist before deployment):
- Database: `ANALYTICS`
- Warehouse: `COMPUTE_WH`

## Step 4: Deploy Streamlit Dashboard

```bash
cd streamlit
snow streamlit deploy
```

Or manually in Snowsight:
1. Go to **Streamlit** > **+ Streamlit App**
2. Upload `streamlit/streamlit_app.py`
3. Set warehouse to `COMPUTE_WH`, database to `ANALYTICS`, schema to `CORTEX_APPS`

## Step 5: Test the Cortex Agent

In Snowsight, go to **Snowflake Intelligence** and find the `JEWELRY_SUPPLY_CHAIN_AGENT`. Try these questions:

- *"Quel est le chiffre d'affaires total par région ce mois-ci ?"*
- *"Quels magasins ont le plus de ruptures de stock ?"*
- *"Quel est l'impact du cours de l'or sur nos marges ?"*
- *"Quel fournisseur a le plus de retards ?"*

## Step 6 (Optional): Deploy React SPCS App

The `react-app/` directory contains a Next.js control tower that can be deployed to Snowpark Container Services.

### Prerequisites for SPCS
- A compute pool (e.g., `TUTORIAL_COMPUTE_POOL` with `CPU_X64_XS`)
- An image repository in your schema
- External access integration for the Metal Price API

### Build and Deploy

```bash
cd react-app

# Build Docker image
docker build -t jewelry-control-tower .

# Tag for Snowflake registry
docker tag jewelry-control-tower \
  <your-account>.registry.snowflakecomputing.com/analytics/cortex_apps/<repo>/jewelry-control-tower:latest

# Push
docker push <your-account>.registry.snowflakecomputing.com/analytics/cortex_apps/<repo>/jewelry-control-tower:latest

# Create service in Snowflake (adjust spec as needed)
```

See the [Snowpark Container Services documentation](https://docs.snowflake.com/en/developer-guide/snowpark-container-services/overview) for full SPCS deployment instructions.

## Post-Deployment Verification

- [ ] Dynamic Tables are refreshing (`SHOW DYNAMIC TABLES` — check `SCHEDULING_STATE` = `RUNNING`)
- [ ] Streamlit dashboard loads with data
- [ ] Cortex Agent responds to French questions
- [ ] Gold price chart shows ~1 year of price history

## Cleanup / Teardown

```sql
-- Drop agent and semantic view
DROP AGENT IF EXISTS ANALYTICS.CORTEX_APPS.JEWELRY_SUPPLY_CHAIN_AGENT;
DROP SEMANTIC VIEW IF EXISTS ANALYTICS.CORTEX_APPS.JEWELRY_SUPPLY_CHAIN_SV;

-- Drop Gold Dynamic Tables
DROP DYNAMIC TABLE IF EXISTS ANALYTICS.CORTEX_APPS.GOLD_MARGIN_IMPACT;
DROP DYNAMIC TABLE IF EXISTS ANALYTICS.CORTEX_APPS.GOLD_SUPPLIER_PERFORMANCE;
DROP DYNAMIC TABLE IF EXISTS ANALYTICS.CORTEX_APPS.GOLD_STOCK_RISK_SUMMARY;
DROP DYNAMIC TABLE IF EXISTS ANALYTICS.CORTEX_APPS.GOLD_KPI_DAILY;

-- Drop Silver Dynamic Tables
DROP DYNAMIC TABLE IF EXISTS ANALYTICS.CORTEX_APPS.SILVER_INVENTORY_RISK;
DROP DYNAMIC TABLE IF EXISTS ANALYTICS.CORTEX_APPS.SILVER_PO_ENRICHED;
DROP DYNAMIC TABLE IF EXISTS ANALYTICS.CORTEX_APPS.SILVER_PRODUCTS_ENRICHED;

-- Drop Bronze tables
DROP TABLE IF EXISTS ANALYTICS.CORTEX_APPS.BRONZE_DAILY_SALES;
DROP TABLE IF EXISTS ANALYTICS.CORTEX_APPS.BRONZE_SUPPLY_INCIDENTS;
DROP TABLE IF EXISTS ANALYTICS.CORTEX_APPS.BRONZE_STORE_INVENTORY;
DROP TABLE IF EXISTS ANALYTICS.CORTEX_APPS.BRONZE_PURCHASE_ORDERS;
DROP TABLE IF EXISTS ANALYTICS.CORTEX_APPS.BRONZE_STORES;
DROP TABLE IF EXISTS ANALYTICS.CORTEX_APPS.BRONZE_PRODUCTS;
DROP TABLE IF EXISTS ANALYTICS.CORTEX_APPS.BRONZE_SUPPLIERS;
DROP TABLE IF EXISTS ANALYTICS.CORTEX_APPS.BRONZE_GOLD_PRICE_DAILY;

-- Drop stage
DROP STAGE IF EXISTS ANALYTICS.CORTEX_APPS.JEWELRY_STAGE;

-- Drop Streamlit app (if deployed)
DROP STREAMLIT IF EXISTS ANALYTICS.CORTEX_APPS.JEWELRY_SUPPLY_CHAIN_DASHBOARD;
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `COPY INTO` fails | Check that `generate_data.py` completed successfully and files exist in `@JEWELRY_STAGE` |
| Dynamic Tables not refreshing | Run `ALTER DYNAMIC TABLE <name> REFRESH` manually, then check `SCHEDULING_STATE` |
| Cortex Agent not responding | Verify your account region supports Cortex. Check that the Semantic View exists. |
| Metal Price API errors | The free tier has rate limits. The data generator works without the API (synthetic prices). |
| Streamlit connection error | Ensure the Streamlit app is deployed in the same database/schema as the tables |
