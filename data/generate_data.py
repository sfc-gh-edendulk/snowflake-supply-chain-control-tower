import os
import json
import math
import random
import datetime
import requests
import pandas as pd
import snowflake.connector

random.seed(42)

API_KEY = os.getenv("METAL_PRICE_API_KEY", "")
CONN_NAME = os.getenv("SNOWFLAKE_CONNECTION_NAME", "default")
DB = "ANALYTICS"
SCHEMA = "CORTEX_APPS"
STAGE = "JEWELRY_STAGE"


def fetch_recent_gold_prices():
    today = datetime.date.today()
    start = today - datetime.timedelta(days=4)
    url = (
        f"https://api.metalpriceapi.com/v1/timeframe"
        f"?api_key={API_KEY}&start_date={start}&end_date={today}"
        f"&base=EUR&currencies=XAU"
    )
    resp = requests.get(url, timeout=15)
    data = resp.json()
    if data.get("success"):
        return data["rates"]
    print(f"API warning: {data.get('error', {}).get('message', 'unknown')}. Using synthetic only.")
    return None


def generate_gold_price_history():
    recent = fetch_recent_gold_prices()
    rows = []
    start = datetime.date(2025, 4, 1)
    end = datetime.date.today()
    d = start
    base_eur = 2650
    while d <= end:
        days_elapsed = (d - start).days
        total_days = (end - start).days
        progress = days_elapsed / total_days
        trend = base_eur + 1450 * progress
        seasonal = 80 * math.sin(2 * math.pi * (d.month - 1) / 12)
        noise = random.gauss(0, 40)
        spike = 0
        if d >= datetime.date(2026, 1, 10) and d <= datetime.date(2026, 1, 25):
            spike = 200 + random.gauss(0, 30)
        if d >= datetime.date(2026, 3, 15) and d <= datetime.date(2026, 3, 25):
            spike = -180 + random.gauss(0, 25)
        price_eur = round(trend + seasonal + noise + spike, 2)

        if recent and str(d) in recent:
            api_row = recent[str(d)]
            price_eur = round(api_row.get("EURXAU", price_eur), 2)

        price_usd = round(price_eur * 1.09, 2)
        prev = rows[-1]["PRICE_EUR_OZ"] if rows else price_eur
        change_pct = round((price_eur - prev) / prev * 100, 2) if prev else 0.0
        silver_eur = round(price_eur / 55 + random.gauss(0, 1.5), 2)

        rows.append({
            "DATE": d.isoformat(),
            "PRICE_EUR_OZ": price_eur,
            "PRICE_USD_OZ": price_usd,
            "SILVER_EUR_OZ": silver_eur,
            "DAILY_CHANGE_PCT": change_pct,
        })
        d += datetime.timedelta(days=1)
    return pd.DataFrame(rows)


def generate_suppliers():
    data = [
        ("S001", "Aurifex Italia", "Italie", "Or", 14, 0.92, "Valenza, fabrication haut de gamme bagues/colliers or 18K"),
        ("S002", "Oro Turco", "Turquie", "Or", 18, 0.85, "Istanbul, chaines et bracelets or 14K et 18K, gros volumes"),
        ("S003", "Diamantaires d'Anvers", "Belgique", "Diamant", 10, 0.95, "Taille et sertissage diamants, certification GIA"),
        ("S004", "Silver Craft India", "Inde", "Argent", 25, 0.78, "Bijoux argent 925, boucles d'oreilles et pendentifs"),
        ("S005", "Thai Gold Works", "Thailande", "Or", 22, 0.82, "Fabrication mixte or 9K/14K, composants de montres"),
        ("S006", "Rhine Silver GmbH", "Allemagne", "Argent", 8, 0.96, "Argent premium, alliance et bagues de fiancailles"),
        ("S007", "Iberian Metals", "Espagne", "Or", 16, 0.88, "Or recycle, approvisionnement responsable certifie RJC"),
        ("S008", "Maison Joaillerie Paris", "France", "Or", 7, 0.97, "Atelier parisien, pieces sur mesure, collections capsule"),
    ]
    return pd.DataFrame(data, columns=[
        "SUPPLIER_ID", "SUPPLIER_NAME", "COUNTRY", "METAL_TYPE",
        "AVG_LEAD_TIME_DAYS", "RELIABILITY_SCORE", "DESCRIPTION"
    ])


def generate_products():
    categories = {
        "Bagues": [
            ("Alliance classique or 18K", "Or 18K", 4.5, 12),
            ("Bague solitaire diamant 0.3ct", "Or 18K", 3.8, 8),
            ("Bague trilogy or 18K", "Or 18K", 5.2, 6),
            ("Chevaliere or 9K", "Or 9K", 8.0, 10),
            ("Bague cocktail argent", "Argent 925", 6.0, 15),
            ("Alliance bicolore or 14K", "Or 14K", 5.0, 9),
            ("Bague perle or 18K", "Or 18K", 3.2, 7),
            ("Bague pavee diamants or 18K", "Or 18K", 4.0, 5),
        ],
        "Colliers": [
            ("Chaine maille forccat or 18K 45cm", "Or 18K", 8.5, 10),
            ("Pendentif coeur or 9K", "Or 9K", 2.8, 18),
            ("Collier riviere diamants", "Or 18K", 6.0, 4),
            ("Sautoir perles argent", "Argent 925", 12.0, 14),
            ("Chaine serpent or 14K", "Or 14K", 6.2, 11),
            ("Pendentif initiale or 18K", "Or 18K", 1.8, 16),
            ("Collier multi-rangs argent", "Argent 925", 15.0, 13),
            ("Ras de cou or 9K", "Or 9K", 5.5, 9),
        ],
        "Bracelets": [
            ("Bracelet jonc or 18K", "Or 18K", 12.0, 8),
            ("Bracelet chaine or 9K", "Or 9K", 6.5, 14),
            ("Bracelet tennis diamants", "Or 18K", 5.8, 3),
            ("Jonc argent massif", "Argent 925", 18.0, 12),
            ("Bracelet maille or 14K", "Or 14K", 9.0, 10),
            ("Bracelet charm argent", "Argent 925", 8.0, 20),
        ],
        "Boucles d'oreilles": [
            ("Creoules or 18K", "Or 18K", 3.5, 15),
            ("Puces diamant 0.2ct", "Or 18K", 1.2, 10),
            ("Dormeuses perles or 9K", "Or 9K", 2.0, 18),
            ("Pendants goutte argent", "Argent 925", 4.0, 22),
            ("Clous or 14K", "Or 14K", 1.5, 16),
            ("Creoles XXL argent", "Argent 925", 7.0, 12),
        ],
        "Montres": [
            ("Montre classique acier/or", "Acier/Or", 0.0, 8),
            ("Montre sport homme acier", "Acier", 0.0, 12),
            ("Montre bijou femme or rose", "Or Rose 14K", 3.0, 6),
            ("Montre automatique acier", "Acier", 0.0, 5),
            ("Coffret montre + bracelet", "Acier/Or", 0.0, 10),
        ],
    }

    metal_price_factor = {
        "Or 18K": 1.0, "Or 14K": 0.58, "Or 9K": 0.375,
        "Or Rose 14K": 0.58, "Argent 925": 0.012, "Acier": 0.0, "Acier/Or": 0.1,
        "Diamant": 0.0, "Platine": 1.6,
    }

    rows = []
    pid = 1
    for cat, products in categories.items():
        for name, metal, weight, base_qty in products:
            for variant in range(1, random.randint(2, 5)):
                suffix = f" - V{variant}" if variant > 1 else ""
                gold_base = 2650
                metal_cost = weight * metal_price_factor.get(metal, 0) * gold_base / 31.1035
                craft_cost = random.uniform(15, 80)
                base_cost = round(metal_cost + craft_cost, 2)
                markup = random.uniform(2.2, 3.5)
                sell_price = round(base_cost * markup, 2)
                supplier = random.choice(["S001", "S002", "S003", "S004", "S005", "S006", "S007", "S008"])
                rows.append({
                    "PRODUCT_ID": f"P{pid:04d}",
                    "PRODUCT_NAME": f"{name}{suffix}",
                    "CATEGORY": cat,
                    "METAL_TYPE": metal,
                    "WEIGHT_GRAMS": weight,
                    "METAL_PRICE_FACTOR": metal_price_factor.get(metal, 0),
                    "BASE_COST_EUR": base_cost,
                    "SELL_PRICE_EUR": sell_price,
                    "PRIMARY_SUPPLIER_ID": supplier,
                })
                pid += 1
    return pd.DataFrame(rows)


def generate_stores():
    store_data = [
        ("Bordeaux", "Nouvelle-Aquitaine", "centre_commercial"), ("Lyon Part-Dieu", "Auvergne-Rhone-Alpes", "centre_commercial"),
        ("Paris Rivoli", "Ile-de-France", "centre_ville"), ("Marseille Prado", "Provence-Alpes-Cote d'Azur", "centre_commercial"),
        ("Toulouse Capitole", "Occitanie", "centre_ville"), ("Nice Etoile", "Provence-Alpes-Cote d'Azur", "centre_commercial"),
        ("Nantes Atlantis", "Pays de la Loire", "centre_commercial"), ("Strasbourg", "Grand Est", "centre_ville"),
        ("Lille Euralille", "Hauts-de-France", "centre_commercial"), ("Rennes Alma", "Bretagne", "centre_commercial"),
        ("Montpellier Odysseum", "Occitanie", "centre_commercial"), ("Grenoble Grand Place", "Auvergne-Rhone-Alpes", "centre_commercial"),
        ("Rouen", "Normandie", "centre_ville"), ("Toulon Grand Var", "Provence-Alpes-Cote d'Azur", "centre_commercial"),
        ("Clermont-Ferrand", "Auvergne-Rhone-Alpes", "centre_ville"), ("Metz", "Grand Est", "centre_ville"),
        ("Le Mans", "Pays de la Loire", "centre_commercial"), ("Aix-en-Provence", "Provence-Alpes-Cote d'Azur", "centre_ville"),
        ("Paris La Defense", "Ile-de-France", "centre_commercial"), ("Paris Chatelet", "Ile-de-France", "centre_commercial"),
        ("Dijon Toison d'Or", "Bourgogne-Franche-Comte", "centre_commercial"), ("Angers", "Pays de la Loire", "centre_ville"),
        ("Tours", "Centre-Val de Loire", "centre_commercial"), ("Saint-Etienne", "Auvergne-Rhone-Alpes", "centre_ville"),
        ("Orleans", "Centre-Val de Loire", "centre_commercial"), ("Caen", "Normandie", "centre_commercial"),
        ("Perpignan", "Occitanie", "centre_commercial"), ("Brest", "Bretagne", "centre_ville"),
        ("Limoges", "Nouvelle-Aquitaine", "centre_ville"), ("Amiens", "Hauts-de-France", "centre_commercial"),
        ("Pau", "Nouvelle-Aquitaine", "centre_commercial"), ("Bayonne", "Nouvelle-Aquitaine", "centre_ville"),
        ("Avignon", "Provence-Alpes-Cote d'Azur", "centre_commercial"), ("Valence", "Auvergne-Rhone-Alpes", "centre_ville"),
        ("Chambery", "Auvergne-Rhone-Alpes", "centre_commercial"), ("La Rochelle", "Nouvelle-Aquitaine", "centre_ville"),
        ("Besancon", "Bourgogne-Franche-Comte", "centre_commercial"), ("Poitiers", "Nouvelle-Aquitaine", "centre_commercial"),
        ("Lorient", "Bretagne", "centre_commercial"), ("Troyes McArthurGlen", "Grand Est", "outlet"),
        ("Roubaix McArthurGlen", "Hauts-de-France", "outlet"), ("Villefontaine The Village", "Auvergne-Rhone-Alpes", "outlet"),
        ("Miramas Outlet", "Provence-Alpes-Cote d'Azur", "outlet"), ("Cholet", "Pays de la Loire", "centre_ville"),
        ("Colmar", "Grand Est", "centre_ville"), ("Annecy", "Auvergne-Rhone-Alpes", "centre_ville"),
        ("Paris Opera", "Ile-de-France", "centre_ville"), ("Nancy", "Grand Est", "centre_commercial"),
        ("Vannes", "Bretagne", "centre_commercial"), ("Quimper", "Bretagne", "centre_ville"),
    ]
    rows = []
    for i, (city, region, stype) in enumerate(store_data, 1):
        rows.append({
            "STORE_ID": f"MAG{i:03d}",
            "STORE_NAME": f"Joaillerie Aurore {city}",
            "CITY": city.split(" ")[0],
            "REGION": region,
            "STORE_TYPE": stype,
            "MONTHLY_FOOT_TRAFFIC": random.randint(8000, 45000),
        })
    return pd.DataFrame(rows)


def generate_purchase_orders(products_df, suppliers_df, gold_df):
    gold_lookup = dict(zip(gold_df["DATE"], gold_df["PRICE_EUR_OZ"]))
    rows = []
    start = datetime.date(2025, 5, 1)
    end = datetime.date(2026, 4, 10)
    d = start
    po_id = 1
    while d <= end:
        n_orders = random.randint(1, 4)
        if d.month in [10, 11]:
            n_orders += 2
        if d.month == 1:
            n_orders += 1
        if d.weekday() >= 5:
            d += datetime.timedelta(days=1)
            continue
        gold_price = gold_lookup.get(d.isoformat(), 3200)
        for _ in range(n_orders):
            prod = products_df.sample(1).iloc[0]
            supplier = suppliers_df[suppliers_df["SUPPLIER_ID"] == prod["PRIMARY_SUPPLIER_ID"]]
            if supplier.empty:
                supplier = suppliers_df.sample(1)
            sup = supplier.iloc[0]
            lead = int(sup["AVG_LEAD_TIME_DAYS"] + random.gauss(0, 3))
            lead = max(3, lead)
            expected = d + datetime.timedelta(days=lead)
            delay_prob = 0.15
            if gold_price > 3500:
                delay_prob = 0.30
            if gold_price > 4000:
                delay_prob = 0.45
            if random.random() < delay_prob:
                actual_delay = random.randint(2, 15)
                actual = expected + datetime.timedelta(days=actual_delay)
                status = "DELAYED" if actual > datetime.date.today() else "DELIVERED_LATE"
            else:
                actual = expected + datetime.timedelta(days=random.choice([-1, 0, 0, 0, 1]))
                status = "DELIVERED" if actual <= datetime.date.today() else "IN_TRANSIT"
            if expected > datetime.date.today():
                status = "IN_TRANSIT" if random.random() > 0.3 else "ORDERED"
                actual = None

            qty = random.randint(5, 50)
            metal_cost_per_unit = prod["WEIGHT_GRAMS"] * prod["METAL_PRICE_FACTOR"] * gold_price / 31.1035
            unit_cost = round(metal_cost_per_unit + random.uniform(10, 60), 2)

            rows.append({
                "PO_ID": f"PO{po_id:05d}",
                "SUPPLIER_ID": sup["SUPPLIER_ID"],
                "PRODUCT_ID": prod["PRODUCT_ID"],
                "QTY": qty,
                "UNIT_COST_EUR": unit_cost,
                "GOLD_PRICE_AT_ORDER": round(gold_price, 2),
                "ORDER_DATE": d.isoformat(),
                "EXPECTED_DELIVERY": expected.isoformat(),
                "ACTUAL_DELIVERY": actual.isoformat() if actual else None,
                "STATUS": status,
            })
            po_id += 1
        d += datetime.timedelta(days=1)
    return pd.DataFrame(rows)


def generate_store_inventory(products_df, stores_df):
    rows = []
    for _, store in stores_df.iterrows():
        n_products = random.randint(40, min(80, len(products_df)))
        sampled = products_df.sample(n_products)
        for _, prod in sampled.iterrows():
            base_stock = random.randint(2, 25)
            if prod["METAL_TYPE"] in ("Or 18K", "Or 14K"):
                base_stock = max(1, base_stock - random.randint(0, 5))
            rows.append({
                "STORE_ID": store["STORE_ID"],
                "PRODUCT_ID": prod["PRODUCT_ID"],
                "QTY_ON_HAND": base_stock,
                "QTY_RESERVED": random.randint(0, min(3, base_stock)),
                "REORDER_POINT": random.randint(3, 8),
                "LAST_REPLENISHMENT": (datetime.date.today() - datetime.timedelta(days=random.randint(1, 30))).isoformat(),
            })
    return pd.DataFrame(rows)


def generate_daily_sales(products_df, stores_df, gold_df):
    gold_lookup = dict(zip(gold_df["DATE"], gold_df["PRICE_EUR_OZ"]))
    rows = []
    start = datetime.date(2025, 4, 1)
    end = datetime.date(2026, 4, 15)
    d = start
    while d <= end:
        month = d.month
        dow = d.weekday()
        seasonal = 1.0
        if month == 12:
            seasonal = 2.5
        elif month == 2 and d.day >= 10 and d.day <= 16:
            seasonal = 1.8
        elif month == 5 and d.day >= 20 and d.day <= 31:
            seasonal = 1.6
        elif month in [7, 8]:
            seasonal = 0.7
        elif month in [1, 6] and d.day >= 1 and d.day <= 20:
            seasonal = 1.3
        if dow >= 5:
            seasonal *= 1.4

        gold_price = gold_lookup.get(d.isoformat(), 3200)
        demand_dampening = max(0.6, 1.0 - (gold_price - 2650) / 8000)

        for _, store in stores_df.iterrows():
            traffic_factor = store["MONTHLY_FOOT_TRAFFIC"] / 25000
            n_sales = max(0, int(random.gauss(5 * seasonal * demand_dampening * traffic_factor, 2)))
            if n_sales == 0:
                continue
            sold_products = products_df.sample(min(n_sales, len(products_df)))
            for _, prod in sold_products.head(n_sales).iterrows():
                qty = random.choices([1, 2, 3], weights=[0.85, 0.12, 0.03])[0]
                metal_cost_now = prod["WEIGHT_GRAMS"] * prod["METAL_PRICE_FACTOR"] * gold_price / 31.1035
                revenue = round(prod["SELL_PRICE_EUR"] * qty, 2)
                margin = round(revenue - (metal_cost_now + random.uniform(10, 40)) * qty, 2)
                rows.append({
                    "DATE": d.isoformat(),
                    "STORE_ID": store["STORE_ID"],
                    "PRODUCT_ID": prod["PRODUCT_ID"],
                    "QTY_SOLD": qty,
                    "REVENUE_EUR": revenue,
                    "MARGIN_EUR": margin,
                    "GOLD_PRICE_EUR_OZ": round(gold_price, 2),
                })
        d += datetime.timedelta(days=1)
    return pd.DataFrame(rows)


def generate_supply_incidents(suppliers_df):
    incidents_fr = [
        ("S002", "2025-06-15", "Retard de 10 jours sur lot de chaines or 14K suite a controle douanier renforce a Istanbul. Impact: rupture partielle sur 12 magasins region Sud."),
        ("S004", "2025-07-22", "Non-conformite detectee sur lot boucles argent 925 - titrage insuffisant (920 au lieu de 925). Lot retourne, delai supplementaire 3 semaines."),
        ("S005", "2025-09-10", "Fournisseur annonce augmentation tarifaire de 8% liee a la hausse du cours de l'or. Negociation en cours."),
        ("S001", "2025-10-05", "Pic de commandes Noel - capacite atelier Valenza saturee. Delai allonge de 7 jours sur bagues or 18K."),
        ("S002", "2025-11-18", "Greve des transporteurs en Turquie. Expedition bloquee 5 jours. 200 pieces en attente."),
        ("S003", "2025-12-02", "Penuries de diamants 0.3ct taille brillant. Delai passe de 10 a 18 jours. Prix en hausse de 12%."),
        ("S007", "2026-01-10", "Cours de l'or depasse 4500 EUR/oz. Fournisseur espagnol suspend temporairement les cotations en attendant stabilisation."),
        ("S001", "2026-01-15", "Atelier Valenza refuse de livrer au prix convenu en octobre. Ecart de 22% sur cout metal. Renegociation forcee."),
        ("S005", "2026-01-22", "Lot de composants montres retarde de 12 jours - conges Nouvel An chinois prolonges."),
        ("S002", "2026-02-05", "Qualite degradee sur bracelets or 9K - traces d'oxydation. Controle qualite renforce demande."),
        ("S008", "2026-02-14", "Rupture de stock pendentifs coeur or 18K juste avant Saint-Valentin. Atelier Paris en surcapacite pour rattraper."),
        ("S004", "2026-02-28", "Cours de l'argent en forte hausse (+15% en 1 mois). Impact sur marge collection argent 925."),
        ("S006", "2026-03-05", "Retard livraison alliances argent - probleme logistique transporteur allemand. 8 magasins impactes."),
        ("S001", "2026-03-12", "Or a 4200 EUR/oz. Cout metal depasse le prix de vente sur 3 references bagues or 18K. Retrait catalogue envisage."),
        ("S007", "2026-03-20", "Certificat RJC du fournisseur espagnol expire. Approvisionnement suspendu en attente de renouvellement."),
        ("S002", "2026-03-28", "Fluctuation extreme du cours: +5% en 3 jours puis -8% la semaine suivante. Impossible de fixer les prix d'achat."),
        ("S005", "2026-04-02", "Nouveau lot bracelet or 14K recu avec 15% de pieces non conformes (poids inferieur). Litige en cours."),
        ("S001", "2026-04-08", "Alerte capacite: commandes Fete des Meres saturent l'atelier. Delai passe a 21 jours."),
        ("S003", "2026-04-10", "Hausse prix diamants bruts +18% depuis janvier. Impact direct sur marge solitaires."),
        ("S008", "2026-04-14", "Rupture approvisionnement or 18K recycle chez atelier Paris. Basculement temporaire sur or mine, impact ESG."),
    ]
    rows = []
    for i, (sup, dt, desc) in enumerate(incidents_fr, 1):
        rows.append({
            "INCIDENT_ID": f"INC{i:03d}",
            "DATE": dt,
            "SUPPLIER_ID": sup,
            "DESCRIPTION": desc,
        })
    return pd.DataFrame(rows)


def upload_to_snowflake(dataframes: dict):
    conn = snowflake.connector.connect(connection_name=CONN_NAME)
    cur = conn.cursor()
    cur.execute(f"USE DATABASE {DB}")
    cur.execute(f"USE SCHEMA {SCHEMA}")

    for table_name, df in dataframes.items():
        csv_path = f"/tmp/jewelry_{table_name.lower()}.csv"
        df.to_csv(csv_path, index=False, encoding="utf-8")
        print(f"  Uploading {table_name} ({len(df)} rows)...")
        cur.execute(f"PUT 'file://{csv_path}' @{STAGE}/{table_name}/ AUTO_COMPRESS=TRUE OVERWRITE=TRUE")
        print(f"  -> {table_name} uploaded to @{STAGE}/{table_name}/")

    cur.close()
    conn.close()


def main():
    print("=== Jewelry Supply Chain Data Generator — Joaillerie Aurore ===\n")

    print("[1/8] Generating gold price history (with live API data)...")
    gold_df = generate_gold_price_history()
    print(f"  -> {len(gold_df)} days of gold prices")

    print("[2/8] Generating suppliers...")
    suppliers_df = generate_suppliers()
    print(f"  -> {len(suppliers_df)} suppliers")

    print("[3/8] Generating products...")
    products_df = generate_products()
    print(f"  -> {len(products_df)} products")

    print("[4/8] Generating stores...")
    stores_df = generate_stores()
    print(f"  -> {len(stores_df)} stores")

    print("[5/8] Generating purchase orders...")
    po_df = generate_purchase_orders(products_df, suppliers_df, gold_df)
    print(f"  -> {len(po_df)} purchase orders")

    print("[6/8] Generating store inventory...")
    inventory_df = generate_store_inventory(products_df, stores_df)
    print(f"  -> {len(inventory_df)} inventory records")

    print("[7/8] Generating daily sales...")
    sales_df = generate_daily_sales(products_df, stores_df, gold_df)
    print(f"  -> {len(sales_df)} sales records")

    print("[8/8] Generating supply incidents...")
    incidents_df = generate_supply_incidents(suppliers_df)
    print(f"  -> {len(incidents_df)} incidents")

    dataframes = {
        "GOLD_PRICE_DAILY": gold_df,
        "SUPPLIERS": suppliers_df,
        "PRODUCTS": products_df,
        "STORES": stores_df,
        "PURCHASE_ORDERS": po_df,
        "STORE_INVENTORY": inventory_df,
        "DAILY_SALES": sales_df,
        "SUPPLY_INCIDENTS": incidents_df,
    }

    print("\nUploading to Snowflake stage...")
    upload_to_snowflake(dataframes)
    print("\nDone! All data uploaded to @ANALYTICS.CORTEX_APPS.JEWELRY_STAGE/")


if __name__ == "__main__":
    main()
