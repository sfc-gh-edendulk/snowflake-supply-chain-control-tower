# Agent Context — Snowflake Supply Chain Control Tower

## Project Purpose
End-to-end Snowflake demo: a **Supply Chain Control Tower** for a fictional French jewelry retailer (Joaillerie Aurore). Demonstrates Dynamic Tables, Semantic Views, Cortex Agent, and Streamlit — all driven by the impact of gold price volatility on retail margins and stock.

## Architecture

```
Metal Price API → Python data gen → Snowflake Stage
                                        ↓
Bronze (8 raw tables) → Silver (3 enriched DTs) → Gold (4+ KPI DTs)
                                                       ↓
                                          Semantic View + Cortex Agent
                                          Streamlit Dashboard
                                          React/Next.js SPCS App (optional)
```

## Key Files

| File | Role |
|------|------|
| `data/generate_data.py` | Generates synthetic data calibrated to real gold prices, uploads to Snowflake stage |
| `snowflake/01_setup.sql` | Creates schema + stage |
| `snowflake/02_bronze.sql` | 8 Bronze tables with COPY INTO from stage |
| `snowflake/03_silver.sql` | 3 Silver Dynamic Tables (enriched products, POs, inventory) |
| `snowflake/04_gold.sql` | 4 Gold Dynamic Tables (daily KPIs, stock risk, supplier perf, margin impact) |
| `snowflake/05_semantic_view.sql` | French-language Semantic View over Gold tables |
| `snowflake/06_agent.sql` | Cortex Agent with cortex_analyst_text_to_sql |
| `streamlit/streamlit_app.py` | Streamlit in Snowflake dashboard |
| `react-app/` | Next.js SPCS control tower with chatbot |

## Snowflake Objects

All objects live in `ANALYTICS.CORTEX_APPS`:

- **Bronze**: `BRONZE_GOLD_PRICE_DAILY`, `BRONZE_SUPPLIERS`, `BRONZE_PRODUCTS`, `BRONZE_STORES`, `BRONZE_PURCHASE_ORDERS`, `BRONZE_STORE_INVENTORY`, `BRONZE_DAILY_SALES`, `BRONZE_SUPPLY_INCIDENTS`
- **Silver DTs**: `SILVER_PRODUCTS_ENRICHED`, `SILVER_PO_ENRICHED`, `SILVER_INVENTORY_RISK`
- **Gold DTs**: `GOLD_KPI_DAILY`, `GOLD_STOCK_RISK_SUMMARY`, `GOLD_SUPPLIER_PERFORMANCE`, `GOLD_MARGIN_IMPACT`
- **Semantic View**: `JEWELRY_SUPPLY_CHAIN_SV`
- **Cortex Agent**: `JEWELRY_SUPPLY_CHAIN_AGENT`
- **Stage**: `JEWELRY_STAGE`

## Development Conventions

- SQL scripts are numbered for execution order (01-06)
- All SQL uses `CREATE OR REPLACE` for idempotency
- Dynamic Tables use `TARGET_LAG = DOWNSTREAM`
- French labels on Semantic View columns and dashboard UI
- Database/schema are hardcoded — update all files if changing

## Data Details

- ~120K+ daily sales rows, 381 days of gold prices, 50 stores, ~80 products, 8 suppliers
- Gold price trend: €2,650 → €4,100 over 1 year with realistic spikes/corrections
- Supply delay probability correlates with gold price (15% → 30% → 45%)
- Seasonal patterns: Christmas spike, Valentine's, summer dip

## Known Considerations

- Metal Price API free tier: ~500 requests/month. Data gen works without it (synthetic fallback).
- Cortex Agent uses `auto` model — availability depends on Snowflake region.
- React app uses dual auth: PAT locally, OAuth token on SPCS.
- The `GOLD_STORE_INVENTORY_VALUE` and `GOLD_INVENTORY_REALLOCATION` Dynamic Tables are referenced in the React app but not in the numbered SQL scripts — they may need to be added if deploying the React app.
