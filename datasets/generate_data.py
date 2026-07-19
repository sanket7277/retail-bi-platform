"""
generate_data.py

Quick and dirty script to build a fake but realistic retail dataset
for the BI platform. I didn't have access to a real POS export so I'm
generating everything here using some rough assumptions about how an
Indian retail chain (think D-Mart / Reliance Smart style store) would
actually behave over a couple of years.

Things I tried to bake in on purpose (not just random noise):
    - Diwali/festive season spike (Oct-Nov) and a summer lull (Apr-May)
    - Weekend orders should be higher than weekday orders
    - A small number of "premium" customers who buy often and spend big
    - A handful of stores that are just... bad. Underperforming on purpose
      so the store analytics module has something to actually find.
    - Some categories with thin margins (groceries) vs fat margins
      (electronics accessories) so profit KPIs aren't flat everywhere.
    - Basket "bundles" -- e.g. people who buy a laptop are much more
      likely to also buy a mouse/bag/keyboard in the same order, so the
      Apriori algorithm later actually finds something meaningful.

Run this once to (re)build datasets/*.csv. Everything downstream reads
from those CSVs.
"""

import random
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from faker import Faker

# fixed seed so the numbers don't move around every time I re-run this
random.seed(42)
np.random.seed(42)
fake = Faker("en_IN")
Faker.seed(42)

START_DATE = datetime(2023, 1, 1)
END_DATE = datetime(2024, 12, 31)
TOTAL_DAYS = (END_DATE - START_DATE).days

N_CUSTOMERS = 2500
N_STORES = 12
N_ORDERS = 42000

INDIAN_CITIES = [
    ("Mumbai", "Maharashtra"), ("Pune", "Maharashtra"), ("Nagpur", "Maharashtra"),
    ("Delhi", "Delhi"), ("Bengaluru", "Karnataka"), ("Hyderabad", "Telangana"),
    ("Chennai", "Tamil Nadu"), ("Kolkata", "West Bengal"), ("Ahmedabad", "Gujarat"),
    ("Jaipur", "Rajasthan"), ("Lucknow", "Uttar Pradesh"), ("Surat", "Gujarat"),
]

PAYMENT_MODES = ["UPI", "Credit Card", "Debit Card", "Cash on Delivery", "Net Banking", "Wallet"]
# UPI dominates in real India retail data, so weight it heavily
PAYMENT_WEIGHTS = [0.42, 0.16, 0.14, 0.15, 0.06, 0.07]


# ---------------------------------------------------------------------
# CATEGORIES + PRODUCTS
# ---------------------------------------------------------------------
# margin_pct is rough gross margin for the category. Groceries run thin,
# electronics accessories run fat. This isn't scientifically accurate,
# just directionally sensible for demo purposes.
CATEGORY_DEFS = {
    "Groceries & Staples":     {"margin_pct": 0.08, "price_range": (20, 800)},
    "Fruits & Vegetables":     {"margin_pct": 0.12, "price_range": (10, 300)},
    "Dairy & Bakery":          {"margin_pct": 0.10, "price_range": (15, 400)},
    "Beverages":               {"margin_pct": 0.18, "price_range": (20, 600)},
    "Personal Care":           {"margin_pct": 0.25, "price_range": (50, 1200)},
    "Home & Kitchen":          {"margin_pct": 0.22, "price_range": (100, 5000)},
    "Electronics":             {"margin_pct": 0.14, "price_range": (500, 60000)},
    "Electronics Accessories": {"margin_pct": 0.35, "price_range": (150, 3500)},
    "Mobiles & Tablets":       {"margin_pct": 0.09, "price_range": (4000, 90000)},
    "Fashion - Men":           {"margin_pct": 0.30, "price_range": (200, 4000)},
    "Fashion - Women":         {"margin_pct": 0.32, "price_range": (200, 5000)},
    "Footwear":                {"margin_pct": 0.28, "price_range": (300, 6000)},
    "Furniture":               {"margin_pct": 0.20, "price_range": (1500, 45000)},
    "Toys & Baby Care":        {"margin_pct": 0.24, "price_range": (100, 3000)},
    "Sports & Fitness":        {"margin_pct": 0.21, "price_range": (200, 8000)},
}

PRODUCT_NAME_BANK = {
    "Groceries & Staples": ["Basmati Rice 5kg", "Toor Dal 1kg", "Sunflower Oil 1L", "Wheat Atta 10kg",
                            "Sugar 1kg", "Salt 1kg", "Besan 1kg", "Poha 500g", "Tea Powder 500g", "Coffee Powder 200g"],
    "Fruits & Vegetables": ["Onion 1kg", "Potato 1kg", "Tomato 1kg", "Banana Dozen", "Apple 1kg",
                             "Mango 1kg (Seasonal)", "Green Chilli 250g", "Spinach Bunch", "Carrot 1kg", "Pomegranate 1kg"],
    "Dairy & Bakery": ["Toned Milk 1L", "Paneer 200g", "Butter 100g", "Bread Loaf", "Curd 400g",
                       "Cheese Slices", "Eggs (12pc)", "Ghee 500ml", "Whole Wheat Bread", "Pav Bun Pack"],
    "Beverages": ["Cola 750ml", "Packaged Water 1L", "Fruit Juice 1L", "Energy Drink 250ml",
                  "Green Tea Bags", "Instant Coffee Jar", "Soda 300ml", "Buttermilk 200ml", "Lassi 200ml", "Flavored Milk 200ml"],
    "Personal Care": ["Shampoo 340ml", "Toothpaste 150g", "Body Wash 250ml", "Face Wash 100g",
                      "Deodorant Spray", "Hair Oil 200ml", "Sunscreen SPF50", "Razor Pack", "Talcum Powder", "Hand Sanitizer 500ml"],
    "Home & Kitchen": ["Non-Stick Tawa", "Pressure Cooker 5L", "Storage Container Set", "Mixer Grinder 750W",
                       "Dinner Set 24pc", "LED Bulb 9W", "Bedsheet Double", "Curtain Set", "Vacuum Flask", "Cutlery Set 12pc"],
    "Electronics": ["LED TV 43 inch", "Laptop 15.6 inch", "Bluetooth Speaker", "Microwave Oven 20L",
                    "Refrigerator 190L", "Washing Machine 6.5kg", "Air Conditioner 1.5T", "Desktop PC", "Printer Inkjet", "Smartwatch"],
    "Electronics Accessories": ["Wireless Mouse", "Mechanical Keyboard", "Laptop Bag", "USB-C Hub",
                                "Laptop Cooling Stand", "HDMI Cable 2m", "Power Bank 10000mAh", "Wireless Earbuds",
                                "Monitor Stand", "Webcam 1080p"],
    "Mobiles & Tablets": ["Smartphone 128GB", "Smartphone 256GB", "Tablet 10 inch", "Budget Smartphone 64GB",
                          "5G Smartphone", "Tablet with Keyboard", "Rugged Phone", "Foldable Phone", "Basic Feature Phone", "Tablet 8 inch"],
    "Fashion - Men": ["Men Cotton T-Shirt", "Men Formal Shirt", "Men Jeans", "Men Track Pants",
                      "Men Jacket", "Men Kurta", "Men Formal Trousers", "Men Polo T-Shirt", "Men Shorts", "Men Sweatshirt"],
    "Fashion - Women": ["Women Kurti", "Women Saree", "Women Leggings", "Women Jeans", "Women Top",
                        "Women Dress", "Women Dupatta Set", "Women Nightwear", "Women Ethnic Set", "Women Jacket"],
    "Footwear": ["Men Running Shoes", "Women Casual Sandals", "Kids School Shoes", "Men Formal Shoes",
                "Women Heels", "Flip Flops", "Sports Shoes", "Loafers", "Sneakers", "Women Flats"],
    "Furniture": ["Study Table", "Office Chair", "3-Seater Sofa", "Bookshelf", "Bed Frame Queen",
                 "Wardrobe 3 Door", "Dining Table Set", "TV Unit", "Bean Bag", "Shoe Rack"],
    "Toys & Baby Care": ["Baby Diapers Pack", "Baby Wipes", "Remote Control Car", "Building Blocks Set",
                        "Soft Toy Teddy", "Baby Feeding Bottle", "Puzzle Game", "Baby Stroller", "Kids Cycle", "Board Game"],
    "Sports & Fitness": ["Yoga Mat", "Dumbbell Set 10kg", "Cricket Bat", "Football", "Badminton Racket Set",
                        "Gym Gloves", "Skipping Rope", "Treadmill", "Resistance Bands Set", "Cycling Helmet"],
}

STORE_NAME_PREFIXES = ["Reliance Smart", "MegaMart", "ValueBazaar", "CityMart", "FreshPoint", "SuperSave"]


def build_stores():
    rows = []
    for i in range(1, N_STORES + 1):
        city, state = INDIAN_CITIES[(i - 1) % len(INDIAN_CITIES)]
        # last 3 stores are intentionally the underperformers -- opened late,
        # smaller footprint, understaffed. store_analytics.py should surface these.
        is_underperformer = i in (10, 11, 12)
        opened = fake.date_between(start_date="-6y", end_date="-2y" if not is_underperformer else "-1y")
        rows.append({
            "store_id": i,
            "store_name": f"{random.choice(STORE_NAME_PREFIXES)} - {city}",
            "city": city,
            "state": state,
            "store_type": random.choice(["Hypermarket", "Supermarket", "Express Store"]),
            "square_footage": random.randint(2500, 4500) if is_underperformer else random.randint(6000, 18000),
            "opened_on": opened,
            "staff_count": random.randint(8, 15) if is_underperformer else random.randint(20, 60),
            "is_flagship": (i in (1, 2)),
        })
    return pd.DataFrame(rows)


def build_categories():
    rows = []
    for idx, (cat_name, meta) in enumerate(CATEGORY_DEFS.items(), start=1):
        rows.append({
            "category_id": idx,
            "category_name": cat_name,
            "avg_margin_pct": meta["margin_pct"],
        })
    return pd.DataFrame(rows)


def build_products(categories_df):
    rows = []
    pid = 1
    cat_lookup = {row.category_name: row.category_id for row in categories_df.itertuples()}
    for cat_name, names in PRODUCT_NAME_BANK.items():
        cat_id = cat_lookup[cat_name]
        margin = CATEGORY_DEFS[cat_name]["margin_pct"]
        low, high = CATEGORY_DEFS[cat_name]["price_range"]
        for name in names:
            # a bit of price variance so not every "T-Shirt" costs the same
            cost_price = round(np.random.uniform(low, high), 2)
            selling_price = round(cost_price * (1 + margin + np.random.uniform(-0.03, 0.05)), 2)
            rows.append({
                "product_id": pid,
                "product_name": name,
                "category_id": cat_id,
                "cost_price": cost_price,
                "selling_price": selling_price,
                "brand": fake.company().split(" ")[0],
                "is_active": True,
            })
            pid += 1
    return pd.DataFrame(rows)


def build_customers():
    rows = []
    for i in range(1, N_CUSTOMERS + 1):
        city, state = random.choice(INDIAN_CITIES)
        # spreading customers across 5 rough tiers instead of 3 so there's
        # actual gradation for K-Means to find later -- with only 3 sharply
        # separated tiers the clustering just kept collapsing to k=2 no
        # matter what, which looked lazy for a segmentation demo
        segment_seed = np.random.random()
        if segment_seed < 0.06:
            base_tier = "premium_seed"
        elif segment_seed < 0.18:
            base_tier = "high_value_seed"
        elif segment_seed < 0.45:
            base_tier = "regular_seed"
        elif segment_seed < 0.72:
            base_tier = "occasional_seed"
        else:
            base_tier = "dormant_seed"

        signup_date = fake.date_between(start_date=START_DATE - timedelta(days=200), end_date=END_DATE - timedelta(days=30))
        rows.append({
            "customer_id": i,
            "full_name": fake.name(),
            "email": fake.unique.email(),
            "phone": fake.msisdn()[:10],
            "city": city,
            "state": state,
            "gender": random.choice(["Male", "Female", "Other"]),
            "age": int(np.clip(np.random.normal(34, 10), 18, 70)),
            "signup_date": signup_date,
            "_tier_seed": base_tier,  # internal only, dropped before saving
        })
    return pd.DataFrame(rows)


def seasonal_weight(date):
    """Rough seasonal multiplier: festive season boost, summer lull, weekend bump."""
    month = date.month
    weight = 1.0
    if month in (10, 11):       # Diwali season
        weight *= 1.55
    elif month in (4, 5):       # summer lull
        weight *= 0.80
    elif month == 12:           # year-end sales
        weight *= 1.25
    if date.weekday() >= 5:     # weekend bump
        weight *= 1.20
    return weight


def build_orders_and_items(customers_df, products_df, stores_df, categories_df):
    order_rows = []
    item_rows = []
    order_id = 1
    item_id = 1

    # precompute daily weights across the date range so we can sample order
    # dates non-uniformly (more orders on high-weight days)
    all_days = [START_DATE + timedelta(days=d) for d in range(TOTAL_DAYS + 1)]
    day_weights = np.array([seasonal_weight(d) for d in all_days])
    day_probs = day_weights / day_weights.sum()

    cust_ids = customers_df["customer_id"].values
    tier_map = customers_df.set_index("customer_id")["_tier_seed"].to_dict()

    # customer purchase frequency depends on tier
    tier_order_count = {
        "premium_seed": (35, 60),
        "high_value_seed": (18, 34),
        "regular_seed": (8, 17),
        "occasional_seed": (3, 7),
        "dormant_seed": (1, 2),
    }

    store_ids = stores_df["store_id"].values
    # underperforming stores get much lower probability of being chosen
    store_weights = np.array([0.35 if sid in (10, 11, 12) else 1.0 for sid in store_ids])
    store_probs = store_weights / store_weights.sum()

    products_by_cat = products_df.groupby("category_id")["product_id"].apply(list).to_dict()
    product_lookup = products_df.set_index("product_id").to_dict("index")

    # simple "bundle" rules to make market basket analysis meaningful later.
    # keyed by product_name substring -> list of product_name substrings likely
    # to be bought alongside it.
    bundle_triggers = {
        "Laptop 15.6 inch": ["Wireless Mouse", "Laptop Bag", "Laptop Cooling Stand", "USB-C Hub"],
        "Smartphone 128GB": ["Wireless Earbuds", "Power Bank 10000mAh"],
        "Smartphone 256GB": ["Wireless Earbuds", "Power Bank 10000mAh"],
        "5G Smartphone": ["Wireless Earbuds", "Power Bank 10000mAh"],
        "Desktop PC": ["Wireless Mouse", "Mechanical Keyboard", "Monitor Stand", "Webcam 1080p"],
        "Cricket Bat": ["Sports Shoes", "Gym Gloves"],
        "Yoga Mat": ["Resistance Bands Set", "Skipping Rope"],
        "Men Formal Shirt": ["Men Formal Trousers", "Men Formal Shoes"],
        "Women Kurti": ["Women Leggings", "Women Dupatta Set"],
        "Baby Feeding Bottle": ["Baby Diapers Pack", "Baby Wipes"],
    }
    name_to_pid = products_df.set_index("product_name")["product_id"].to_dict()

    for cust_id in cust_ids:
        tier = tier_map[cust_id]
        n_orders_for_cust = random.randint(*tier_order_count[tier])
        sampled_days = np.random.choice(all_days, size=n_orders_for_cust, p=day_probs, replace=True)

        for order_date in sampled_days:
            store_id = np.random.choice(store_ids, p=store_probs)
            payment_mode = np.random.choice(PAYMENT_MODES, p=PAYMENT_WEIGHTS)

            # decide basket size -- higher tiers buy bigger baskets
            if tier == "premium_seed":
                basket_size = random.randint(4, 8)
            elif tier == "high_value_seed":
                basket_size = random.randint(3, 6)
            elif tier == "regular_seed":
                basket_size = random.randint(2, 5)
            elif tier == "occasional_seed":
                basket_size = random.randint(1, 3)
            else:  # dormant_seed
                basket_size = random.randint(1, 2)

            chosen_products = []
            # pick an "anchor" product first
            anchor_cat = random.choice(list(products_by_cat.keys()))
            anchor_pid = random.choice(products_by_cat[anchor_cat])
            chosen_products.append(anchor_pid)

            anchor_name = product_lookup[anchor_pid]["product_name"]
            if anchor_name in bundle_triggers and basket_size > 1:
                # high chance of pulling in the bundle partners
                for partner_name in bundle_triggers[anchor_name]:
                    if len(chosen_products) >= basket_size:
                        break
                    if np.random.random() < 0.65 and partner_name in name_to_pid:
                        chosen_products.append(name_to_pid[partner_name])

            # fill up remaining basket slots with random products
            while len(chosen_products) < basket_size:
                rand_cat = random.choice(list(products_by_cat.keys()))
                rand_pid = random.choice(products_by_cat[rand_cat])
                if rand_pid not in chosen_products:
                    chosen_products.append(rand_pid)

            order_total = 0.0
            order_profit = 0.0
            returned_flag = np.random.random() < 0.045  # ~4.5% return rate

            for pid in chosen_products:
                prod = product_lookup[pid]
                qty = random.randint(1, 4) if prod["selling_price"] < 1000 else 1
                unit_price = prod["selling_price"]
                line_total = round(unit_price * qty, 2)
                line_cost = round(prod["cost_price"] * qty, 2)

                item_rows.append({
                    "order_item_id": item_id,
                    "order_id": order_id,
                    "product_id": pid,
                    "quantity": qty,
                    "unit_price": unit_price,
                    "line_total": line_total,
                    "line_cost": line_cost,
                })
                item_id += 1
                order_total += line_total
                order_profit += (line_total - line_cost)

            order_rows.append({
                "order_id": order_id,
                "customer_id": cust_id,
                "store_id": store_id,
                "order_date": order_date.strftime("%Y-%m-%d"),
                "payment_mode": payment_mode,
                "order_total": round(order_total, 2),
                "order_profit": round(order_profit, 2),
                "is_returned": returned_flag,
                "item_count": len(chosen_products),
            })
            order_id += 1

    return pd.DataFrame(order_rows), pd.DataFrame(item_rows)


def build_inventory(products_df, stores_df):
    rows = []
    inv_id = 1
    for store_id in stores_df["store_id"]:
        # underperforming stores also tend to run worse inventory practices
        is_weak_store = store_id in (10, 11, 12)
        # not every product is stocked at every store -- sample ~60%
        sampled_products = products_df.sample(frac=0.6, random_state=store_id)
        for _, prod in sampled_products.iterrows():
            reorder_level = random.randint(10, 30)
            if is_weak_store:
                stock_qty = random.randint(0, 15)  # frequent stockouts / dead stock mix
            else:
                stock_qty = random.randint(15, 200)
            rows.append({
                "inventory_id": inv_id,
                "store_id": store_id,
                "product_id": prod["product_id"],
                "stock_quantity": stock_qty,
                "reorder_level": reorder_level,
                "last_restocked": fake.date_between(start_date="-90d", end_date="today"),
            })
            inv_id += 1
    return pd.DataFrame(rows)


def main():
    print("Building stores...")
    stores_df = build_stores()

    print("Building categories...")
    categories_df = build_categories()

    print("Building products...")
    products_df = build_products(categories_df)

    print("Building customers...")
    customers_df = build_customers()

    print("Building orders + order items (this takes a bit)...")
    orders_df, order_items_df = build_orders_and_items(customers_df, products_df, stores_df, categories_df)

    print("Building inventory snapshot...")
    inventory_df = build_inventory(products_df, stores_df)

    # drop internal helper column before saving
    customers_out = customers_df.drop(columns=["_tier_seed"])

    stores_df.to_csv("datasets/stores.csv", index=False)
    categories_df.to_csv("datasets/categories.csv", index=False)
    products_df.to_csv("datasets/products.csv", index=False)
    customers_out.to_csv("datasets/customers.csv", index=False)
    orders_df.to_csv("datasets/orders.csv", index=False)
    order_items_df.to_csv("datasets/order_items.csv", index=False)
    inventory_df.to_csv("datasets/inventory.csv", index=False)

    print("\nDone. Row counts:")
    print(f"  stores:       {len(stores_df)}")
    print(f"  categories:   {len(categories_df)}")
    print(f"  products:     {len(products_df)}")
    print(f"  customers:    {len(customers_out)}")
    print(f"  orders:       {len(orders_df)}")
    print(f"  order_items:  {len(order_items_df)}")
    print(f"  inventory:    {len(inventory_df)}")


if __name__ == "__main__":
    main()
