import { NextResponse } from "next/server";
import { query } from "@/lib/snowflake";

export async function GET() {
  try {
    const [kpi, margin, stockRisk, suppliers, reallocation] = await Promise.all([
      query<Record<string, number>>(`
        SELECT
          SUM(CHIFFRE_AFFAIRES) AS TOTAL_CA,
          SUM(MARGE_BRUTE) AS TOTAL_MARGE,
          ROUND(SUM(MARGE_BRUTE) / NULLIF(SUM(CHIFFRE_AFFAIRES), 0) * 100, 1) AS TAUX_MARGE,
          SUM(TOTAL_QTY_SOLD) AS TOTAL_UNITS,
          COUNT(DISTINCT STORE_ID) AS NB_MAGASINS
        FROM ANALYTICS.CORTEX_APPS.GOLD_KPI_DAILY
        WHERE DATE >= DATEADD('day', -30, CURRENT_DATE())
      `),
      query<Record<string, unknown>>(`
        SELECT DATE, GOLD_PRICE_EUR, AVG_PORTFOLIO_MARGIN_PCT,
               NB_PRODUITS_MARGE_CRITIQUE, NB_PRODUITS_MARGE_NEGATIVE
        FROM ANALYTICS.CORTEX_APPS.GOLD_MARGIN_IMPACT
        ORDER BY DATE
      `),
      query<Record<string, unknown>>(`
        SELECT STORE_ID, STORE_NAME, CITY, REGION, STORE_TYPE,
               TOTAL_SKUS, NB_RUPTURES, NB_CRITIQUES, NB_REAPPRO_URGENT,
               TAUX_RUPTURE_PCT, AVG_DAYS_OF_STOCK
        FROM ANALYTICS.CORTEX_APPS.GOLD_STOCK_RISK_SUMMARY
        ORDER BY TAUX_RUPTURE_PCT DESC
        LIMIT 15
      `),
      query<Record<string, unknown>>(`
        SELECT SUPPLIER_NAME, TOTAL_POS, ON_TIME_PCT,
               AVG_DELAY_DAYS, AVG_GOLD_DRIFT_PCT, NB_ALERTES_CRITIQUES
        FROM ANALYTICS.CORTEX_APPS.GOLD_SUPPLIER_PERFORMANCE
        ORDER BY ON_TIME_PCT ASC
      `),
      query<Record<string, unknown>>(`
        SELECT STORE_NAME, CITY, REGION,
               TOTAL_INVENTORY_VALUE_EUR, VALUE_AT_RISK_EUR,
               EARLIEST_REALLOCATION_DATE, TOTAL_TRANSFERABLE_UNITS,
               TOTAL_TRANSFERABLE_VALUE_EUR
        FROM ANALYTICS.CORTEX_APPS.GOLD_STORE_INVENTORY_VALUE
        ORDER BY VALUE_AT_RISK_EUR DESC
        LIMIT 15
      `),
    ]);

    return NextResponse.json({
      kpi: kpi[0] || {},
      margin,
      stockRisk,
      suppliers,
      reallocation,
    });
  } catch (error) {
    console.error("Dashboard error:", error);
    return NextResponse.json({ error: "Failed to fetch dashboard data" }, { status: 500 });
  }
}
