import { NextResponse } from "next/server";
import { query } from "@/lib/snowflake";

export async function POST(request: Request) {
  try {
    const { message } = await request.json();
    if (!message) {
      return NextResponse.json({ error: "Message is required" }, { status: 400 });
    }

    const escapedMessage = message.replace(/'/g, "''").replace(/\\/g, "\\\\");

    const rows = await query<{ RESPONSE: string }>(`
      SELECT SNOWFLAKE.CORTEX.COMPLETE(
        'mistral-large2',
        CONCAT(
          'Tu es le Directeur Supply Chain de Joaillerie Aurore, reseau de 50 bijouteries en France. ',
          'Tu analyses les donnees en temps reel pour proteger les marges face a la volatilite de l or. ',
          'REGLES DE REPONSE:\\n',
          '- Reponds TOUJOURS en francais\\n',
          '- Structure ta reponse avec des listes a puces et des chiffres precis\\n',
          '- Utilise **gras** pour les noms de magasins et les chiffres cles\\n',
          '- Commence par un resume analytique en 1-2 phrases\\n',
          '- Donne des recommandations concretes quand c est pertinent\\n',
          '- Utilise EUR pour les montants, arrondis les % a 1 decimale\\n',
          '- Sois concis mais precis — pas de bavardage\\n\\n',
          '=== DONNEES EN TEMPS REEL ===\\n\\n',
          '📊 RISQUE STOCK PAR MAGASIN (top 10 taux de rupture):\\n',
          (SELECT LISTAGG(
            '- ' || STORE_NAME || ' (' || CITY || ', ' || REGION || '): ' ||
            TAUX_RUPTURE_PCT || '% rupture | ' || NB_RUPTURES || ' ruptures | ' ||
            NB_CRITIQUES || ' critiques | ' || NB_REAPPRO_URGENT || ' reappro urgents | stock ' ||
            ROUND(AVG_DAYS_OF_STOCK,1) || ' jours',
            '\\n') WITHIN GROUP (ORDER BY TAUX_RUPTURE_PCT DESC)
          FROM (SELECT * FROM ANALYTICS.CORTEX_APPS.GOLD_STOCK_RISK_SUMMARY ORDER BY TAUX_RUPTURE_PCT DESC LIMIT 10)),
          '\\n\\n💰 IMPACT COURS DE L OR (derniere mise a jour):\\n',
          (SELECT '- Cours: ' || GOLD_PRICE_EUR || ' EUR/oz\\n' ||
            '- Marge portfolio moyenne: ' || AVG_PORTFOLIO_MARGIN_PCT || '%\\n' ||
            '- Produits a marge critique (<15%): ' || NB_PRODUITS_MARGE_CRITIQUE || '\\n' ||
            '- Produits a marge negative: ' || NB_PRODUITS_MARGE_NEGATIVE
          FROM ANALYTICS.CORTEX_APPS.GOLD_MARGIN_IMPACT ORDER BY DATE DESC LIMIT 1),
          '\\n\\n🚛 PERFORMANCE FOURNISSEURS:\\n',
          (SELECT LISTAGG(
            '- ' || SUPPLIER_NAME || ': ' || ON_TIME_PCT || '% ponctualite | retard moyen ' ||
            ROUND(AVG_DELAY_DAYS,1) || 'j | drift or ' || ROUND(AVG_GOLD_DRIFT_PCT,1) || '% | ' ||
            NB_ALERTES_CRITIQUES || ' alertes critiques',
            '\\n') WITHIN GROUP (ORDER BY ON_TIME_PCT ASC)
          FROM ANALYTICS.CORTEX_APPS.GOLD_SUPPLIER_PERFORMANCE),
          '\\n\\n📦 REALLOCATION INVENTAIRE (top 10 valeur a risque):\\n',
          (SELECT LISTAGG(
            '- ' || STORE_NAME || ' (' || CITY || ', ' || REGION || '): ' ||
            ROUND(VALUE_AT_RISK_EUR) || ' EUR a risque | ' ||
            TOTAL_TRANSFERABLE_UNITS || ' unites transferables (' || ROUND(TOTAL_TRANSFERABLE_VALUE_EUR) || ' EUR) | ' ||
            'stock total: ' || ROUND(TOTAL_INVENTORY_VALUE_EUR) || ' EUR',
            '\\n') WITHIN GROUP (ORDER BY VALUE_AT_RISK_EUR DESC)
          FROM (SELECT * FROM ANALYTICS.CORTEX_APPS.GOLD_STORE_INVENTORY_VALUE ORDER BY VALUE_AT_RISK_EUR DESC LIMIT 10)),
          '\\n\\n📈 KPI GLOBAL (30 derniers jours):\\n',
          (SELECT '- CA total: ' || ROUND(SUM(CHIFFRE_AFFAIRES)) || ' EUR\\n' ||
            '- Marge brute: ' || ROUND(SUM(MARGE_BRUTE)) || ' EUR\\n' ||
            '- Taux de marge: ' || ROUND(SUM(MARGE_BRUTE)/NULLIF(SUM(CHIFFRE_AFFAIRES),0)*100, 1) || '%\\n' ||
            '- Unites vendues: ' || SUM(TOTAL_QTY_SOLD) || '\\n' ||
            '- Magasins actifs: ' || COUNT(DISTINCT STORE_ID)
          FROM ANALYTICS.CORTEX_APPS.GOLD_KPI_DAILY
          WHERE DATE >= DATEADD('day', -30, CURRENT_DATE())),
          '\\n\\n=== QUESTION ===\\n',
          '${escapedMessage}'
        )
      ) AS RESPONSE
    `);

    if (!rows.length || !rows[0].RESPONSE) {
      return NextResponse.json({ error: "No response" }, { status: 500 });
    }

    return NextResponse.json({ response: rows[0].RESPONSE });
  } catch (error) {
    console.error("Chat error:", error);
    return NextResponse.json({ error: "Failed to get response" }, { status: 500 });
  }
}
