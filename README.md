# Snowflake Supply Chain Control Tower

A complete Snowflake demo showing how a jewelry retailer can build a **Supply Chain Control Tower** to manage the impact of gold price volatility on store-level margins and stock availability.

> *Joaillerie Aurore is a fictional French jewelry retailer with 50 stores, created for this demo. Any resemblance to a real company is coincidental.*

## The Problem

Gold has surged past €4,000/oz. For a jewelry retailer, daily gold price swings directly erode margins on hundreds of SKUs and trigger supply chain disruptions — from delayed supplier deliveries to stock-outs in stores. Today, supply chain teams discover these impacts 2-3 weeks late.

## What This Demo Builds

```
Metal Price API (real gold/silver prices)
         │
    Python data generator (synthetic business data calibrated to real prices)
         │
    Snowflake Internal Stage
         │
    Bronze (raw) ──► Silver (enriched) ──► Gold (KPIs)
         │                                      │
    Streamlit Dashboard                  Semantic View + Cortex Agent
    "Tour de Contrôle"                   Natural Language Queries (FR/EN)
```

### Use Cases Demonstrated

1. **Gold-to-margin correlation**: Track how gold price movements erode product margins in real time
2. **Store-level stock risk**: Identify stock-outs and critical inventory levels per store
3. **Supplier performance under volatility**: Monitor delivery delays that increase when gold is volatile
4. **NLP-powered analytics**: Ask questions in French via Cortex Agent and get instant SQL-backed answers

### Snowflake Features Showcased

| Feature | Usage |
|---------|-------|
| **Dynamic Tables** | Bronze → Silver → Gold pipeline with `TARGET_LAG = DOWNSTREAM` |
| **Semantic View** | French-language business layer over Gold tables |
| **Cortex Agent** | Natural-language Q&A powered by `cortex_analyst_text_to_sql` |
| **Streamlit in Snowflake** | Interactive dashboard with KPI cards, charts, and inventory alerts |
| **Internal Stage** | Data loading from Python-generated CSVs |
| **SPCS (optional)** | React/Next.js control tower deployed as a container service |

## Quick Start

```bash
# 1. Clone
git clone https://github.com/sfc-gh-edendulk/snowflake-supply-chain-control-tower.git
cd snowflake-supply-chain-control-tower

# 2. Configure
cp .env.example .env
# Edit .env with your Metal Price API key and Snowflake connection name

# 3. Generate data
pip install snowflake-connector-python requests pandas
SNOWFLAKE_CONNECTION_NAME=default python3 data/generate_data.py

# 4. Run SQL scripts (in order, in Snowflake)
#    snowflake/01_setup.sql → 06_agent.sql

# 5. Deploy Streamlit
cd streamlit && snow streamlit deploy
```

See [DEPLOYMENT.md](DEPLOYMENT.md) for full step-by-step instructions.

## Project Structure

```
├── data/
│   └── generate_data.py         # Synthetic data generator (real gold prices + business data)
├── snowflake/
│   ├── 01_setup.sql             # Database, schema, stage creation
│   ├── 02_bronze.sql            # Raw table creation + COPY INTO from stage
│   ├── 03_silver.sql            # Silver Dynamic Tables (enriched)
│   ├── 04_gold.sql              # Gold Dynamic Tables (KPI aggregates)
│   ├── 05_semantic_view.sql     # Semantic View for Cortex Analyst
│   └── 06_agent.sql             # Cortex Agent definition
├── streamlit/
│   ├── streamlit_app.py         # Streamlit in Snowflake dashboard
│   └── snowflake.yml            # SiS deployment config
├── react-app/                   # Optional: Next.js SPCS control tower
│   ├── app/                     # Next.js app router
│   ├── components/              # Dashboard + chatbot UI
│   ├── lib/snowflake.ts         # Snowflake SDK connection (OAuth for SPCS)
│   └── Dockerfile               # Multi-stage build for SPCS
├── .env.example                 # Environment variable template
└── DEPLOYMENT.md                # Full deployment guide
```

## Data Model

- **8 Bronze tables**: Gold prices (381 days), 8 suppliers, ~80 products, 50 stores, ~700 purchase orders, ~3,000 inventory records, ~117K daily sales, 20 supply incidents
- **3 Silver Dynamic Tables**: Products enriched with current margin, POs enriched with delivery alerts, inventory with stock risk levels
- **4+ Gold Dynamic Tables**: Daily KPIs, stock risk summary, supplier performance, margin impact analysis

## Screenshots

*Deploy the demo and capture your own screenshots — the data is unique to each deployment based on current gold prices.*

## Credits & License

Built with [Snowflake](https://snowflake.com). Gold price data from [Metal Price API](https://metalpriceapi.com) (free tier).

Apache 2.0 License
