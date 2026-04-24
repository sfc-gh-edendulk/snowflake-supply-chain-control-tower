import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="Tour de Controle Supply Chain - Joaillerie Aurore",
    page_icon="💎",
    layout="wide",
)

conn = st.connection("snowflake")


@st.cache_data(ttl=300)
def load_margin_impact():
    return conn.query("""
        SELECT DATE, GOLD_PRICE_EUR, AVG_PORTFOLIO_MARGIN_PCT,
               NB_PRODUITS_MARGE_CRITIQUE, NB_PRODUITS_MARGE_NEGATIVE
        FROM ANALYTICS.CORTEX_APPS.GOLD_MARGIN_IMPACT
        ORDER BY DATE
    """)


@st.cache_data(ttl=300)
def load_stock_risk():
    return conn.query("""
        SELECT STORE_ID, STORE_NAME, CITY, REGION, STORE_TYPE,
               TOTAL_SKUS, NB_RUPTURES, NB_CRITIQUES, NB_REAPPRO_URGENT,
               NB_ATTENTION, TAUX_RUPTURE_PCT, AVG_DAYS_OF_STOCK
        FROM ANALYTICS.CORTEX_APPS.GOLD_STOCK_RISK_SUMMARY
        ORDER BY TAUX_RUPTURE_PCT DESC
    """)


@st.cache_data(ttl=300)
def load_supplier_perf():
    return conn.query("""
        SELECT SUPPLIER_ID, SUPPLIER_NAME, TOTAL_POS, DELIVERED_COUNT,
               LATE_COUNT, ON_TIME_PCT, AVG_DELAY_DAYS, AVG_GOLD_DRIFT_PCT,
               NB_ALERTES_CRITIQUES
        FROM ANALYTICS.CORTEX_APPS.GOLD_SUPPLIER_PERFORMANCE
        ORDER BY ON_TIME_PCT ASC
    """)


@st.cache_data(ttl=300)
def load_products_at_risk():
    return conn.query("""
        SELECT PRODUCT_ID, PRODUCT_NAME, CATEGORY, METAL_TYPE, WEIGHT_GRAMS,
               SELL_PRICE_EUR, CURRENT_METAL_COST, THEORETICAL_MARGIN,
               MARGIN_PCT, MARGIN_ALERT, SUPPLIER_NAME
        FROM ANALYTICS.CORTEX_APPS.SILVER_PRODUCTS_ENRICHED
        WHERE MARGIN_ALERT IN ('CRITIQUE', 'ATTENTION')
        ORDER BY MARGIN_PCT ASC
    """)


@st.cache_data(ttl=300)
def load_kpi_summary():
    return conn.query("""
        SELECT
            SUM(CHIFFRE_AFFAIRES) AS TOTAL_CA,
            SUM(MARGE_BRUTE) AS TOTAL_MARGE,
            ROUND(SUM(MARGE_BRUTE) / NULLIF(SUM(CHIFFRE_AFFAIRES), 0) * 100, 1) AS TAUX_MARGE,
            SUM(TOTAL_QTY_SOLD) AS TOTAL_UNITS,
            COUNT(DISTINCT STORE_ID) AS NB_MAGASINS
        FROM ANALYTICS.CORTEX_APPS.GOLD_KPI_DAILY
        WHERE DATE >= DATEADD('day', -30, CURRENT_DATE())
    """)


@st.cache_data(ttl=300)
def load_kpi_monthly():
    return conn.query("""
        SELECT DATE_TRUNC('month', DATE)::DATE AS MOIS,
               SUM(CHIFFRE_AFFAIRES) AS CA,
               SUM(MARGE_BRUTE) AS MARGE,
               SUM(TOTAL_QTY_SOLD) AS UNITES
        FROM ANALYTICS.CORTEX_APPS.GOLD_KPI_DAILY
        GROUP BY MOIS ORDER BY MOIS
    """)


@st.cache_data(ttl=300)
def load_inventory_details(region_filter=None, alert_filter=None):
    query = """
        SELECT STORE_NAME, CITY, REGION, PRODUCT_NAME, CATEGORY, METAL_TYPE,
               QTY_AVAILABLE, DAYS_OF_STOCK, STOCK_ALERT, AVG_DAILY_SALES
        FROM ANALYTICS.CORTEX_APPS.SILVER_INVENTORY_RISK
        WHERE STOCK_ALERT IN ('RUPTURE', 'CRITIQUE', 'REAPPRO_URGENT', 'ATTENTION')
        ORDER BY
            CASE STOCK_ALERT
                WHEN 'RUPTURE' THEN 1
                WHEN 'CRITIQUE' THEN 2
                WHEN 'REAPPRO_URGENT' THEN 3
                WHEN 'ATTENTION' THEN 4
            END,
            DAYS_OF_STOCK ASC
        LIMIT 200
    """
    return conn.query(query)


st.title("💎 Tour de Controle Supply Chain")
st.caption("Joaillerie Aurore — Impact du cours de l'or sur les operations retail")

margin_df = load_margin_impact()
stock_df = load_stock_risk()
kpi_df = load_kpi_summary()

latest_gold = margin_df.iloc[-1]["GOLD_PRICE_EUR"] if len(margin_df) > 0 else 0
prev_gold = margin_df.iloc[-2]["GOLD_PRICE_EUR"] if len(margin_df) > 1 else latest_gold
gold_change = round((latest_gold - prev_gold) / prev_gold * 100, 1) if prev_gold else 0
latest_margin = margin_df.iloc[-1]["AVG_PORTFOLIO_MARGIN_PCT"] if len(margin_df) > 0 else 0
nb_critique = int(margin_df.iloc[-1]["NB_PRODUITS_MARGE_CRITIQUE"]) if len(margin_df) > 0 else 0
total_ruptures = int(stock_df["NB_RUPTURES"].sum()) + int(stock_df["NB_CRITIQUES"].sum())

with st.container(horizontal=True):
    st.metric(
        "Cours de l'Or (EUR/oz)",
        f"{latest_gold:,.0f} €",
        f"{gold_change:+.1f}%",
        border=True,
    )
    st.metric(
        "Marge Portfolio",
        f"{latest_margin:.1f}%",
        delta_color="inverse" if latest_margin < 30 else "normal",
        border=True,
    )
    st.metric(
        "Produits Marge Critique",
        f"{nb_critique}",
        delta_color="inverse",
        border=True,
    )
    st.metric(
        "Alertes Stock (Rupture+Critique)",
        f"{total_ruptures}",
        delta_color="inverse",
        border=True,
    )

if len(kpi_df) > 0:
    row = kpi_df.iloc[0]
    with st.container(horizontal=True):
        st.metric("CA 30j", f"{row['TOTAL_CA']:,.0f} €", border=True)
        st.metric("Marge 30j", f"{row['TOTAL_MARGE']:,.0f} €", border=True)
        st.metric("Taux Marge 30j", f"{row['TAUX_MARGE']:.1f}%", border=True)
        st.metric("Unites Vendues 30j", f"{int(row['TOTAL_UNITS']):,}", border=True)

st.divider()

col1, col2 = st.columns(2)

with col1:
    with st.container(border=True):
        st.subheader("Cours de l'Or vs Marge Portfolio")
        if len(margin_df) > 0:
            chart_data = margin_df[["DATE", "GOLD_PRICE_EUR", "AVG_PORTFOLIO_MARGIN_PCT"]].copy()
            chart_data = chart_data.set_index("DATE")
            chart_data.columns = ["Or (EUR/oz)", "Marge (%)"]
            tab1, tab2 = st.tabs(["Cours de l'Or", "Marge Portfolio"])
            with tab1:
                st.line_chart(chart_data["Or (EUR/oz)"], color="#FFD700")
            with tab2:
                st.line_chart(chart_data["Marge (%)"], color="#FF4B4B")

with col2:
    with st.container(border=True):
        st.subheader("Risque Rupture par Magasin")
        if len(stock_df) > 0:
            top_risk = stock_df.head(15)
            st.bar_chart(
                top_risk.set_index("STORE_NAME")["TAUX_RUPTURE_PCT"],
                color="#FF4B4B",
            )

st.divider()

col3, col4 = st.columns(2)

with col3:
    with st.container(border=True):
        st.subheader("Produits a Risque (Marge Critique)")
        products_risk = load_products_at_risk()
        if len(products_risk) > 0:
            st.dataframe(
                products_risk[["PRODUCT_NAME", "CATEGORY", "METAL_TYPE", "SELL_PRICE_EUR",
                               "CURRENT_METAL_COST", "MARGIN_PCT", "MARGIN_ALERT"]],
                column_config={
                    "PRODUCT_NAME": "Produit",
                    "CATEGORY": "Categorie",
                    "METAL_TYPE": "Metal",
                    "SELL_PRICE_EUR": st.column_config.NumberColumn("Prix Vente", format="%.0f €"),
                    "CURRENT_METAL_COST": st.column_config.NumberColumn("Cout Metal", format="%.0f €"),
                    "MARGIN_PCT": st.column_config.NumberColumn("Marge %", format="%.1f%%"),
                    "MARGIN_ALERT": "Alerte",
                },
                hide_index=True,
                use_container_width=True,
            )

with col4:
    with st.container(border=True):
        st.subheader("Performance Fournisseurs")
        supplier_df = load_supplier_perf()
        if len(supplier_df) > 0:
            st.dataframe(
                supplier_df[["SUPPLIER_NAME", "TOTAL_POS", "ON_TIME_PCT",
                             "AVG_DELAY_DAYS", "AVG_GOLD_DRIFT_PCT", "NB_ALERTES_CRITIQUES"]],
                column_config={
                    "SUPPLIER_NAME": "Fournisseur",
                    "TOTAL_POS": "Commandes",
                    "ON_TIME_PCT": st.column_config.NumberColumn("A l'heure %", format="%.1f%%"),
                    "AVG_DELAY_DAYS": st.column_config.NumberColumn("Retard Moy (j)", format="%.1f"),
                    "AVG_GOLD_DRIFT_PCT": st.column_config.NumberColumn("Derive Or %", format="%.1f%%"),
                    "NB_ALERTES_CRITIQUES": "Alertes Crit.",
                },
                hide_index=True,
                use_container_width=True,
            )

st.divider()

with st.container(border=True):
    st.subheader("Detail Alertes Inventaire")
    inv_df = load_inventory_details()
    if len(inv_df) > 0:
        alert_colors = {"RUPTURE": "🔴", "CRITIQUE": "🟠", "REAPPRO_URGENT": "🟡", "ATTENTION": "🟢"}
        inv_display = inv_df.copy()
        inv_display["STOCK_ALERT"] = inv_display["STOCK_ALERT"].map(
            lambda x: f"{alert_colors.get(x, '')} {x}"
        )
        st.dataframe(
            inv_display,
            column_config={
                "STORE_NAME": "Magasin",
                "CITY": "Ville",
                "REGION": "Region",
                "PRODUCT_NAME": "Produit",
                "CATEGORY": "Categorie",
                "METAL_TYPE": "Metal",
                "QTY_AVAILABLE": "Stock Dispo",
                "DAYS_OF_STOCK": st.column_config.NumberColumn("Jours de Stock", format="%.1f"),
                "STOCK_ALERT": "Alerte",
                "AVG_DAILY_SALES": st.column_config.NumberColumn("Ventes/Jour", format="%.2f"),
            },
            hide_index=True,
            use_container_width=True,
            height=400,
        )

kpi_monthly = load_kpi_monthly()
if len(kpi_monthly) > 0:
    with st.container(border=True):
        st.subheader("Evolution Mensuelle")
        monthly_chart = kpi_monthly.set_index("MOIS")
        monthly_chart.columns = ["CA (EUR)", "Marge (EUR)", "Unites"]
        st.line_chart(monthly_chart[["CA (EUR)", "Marge (EUR)"]])
