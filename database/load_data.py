"""
load_data.py

Reads the CSVs from datasets/ and loads them into the SQLite DB using
the SQLAlchemy models (rather than raw pandas.to_sql) so that FK
relationships and column types match exactly what the app expects.

Usage:
    python database/load_data.py --reset

--reset drops and recreates all tables first. Without it, the script
will just try to insert on top of whatever's already there (which will
blow up on duplicate primary keys -- that's intentional, it's a safety
net against accidentally double-loading data).
"""

import argparse
import sys
import os
import pandas as pd

# so this can be run as `python database/load_data.py` from project root
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from app.extensions import db
from app.models import Store, Category, Product, Customer, Order, OrderItem, Inventory

DATASET_DIR = os.path.join(os.path.dirname(__file__), "..", "datasets")


def load_stores():
    df = pd.read_csv(os.path.join(DATASET_DIR, "stores.csv"), parse_dates=["opened_on"])
    for row in df.itertuples():
        db.session.add(Store(
            store_id=row.store_id,
            store_name=row.store_name,
            city=row.city,
            state=row.state,
            store_type=row.store_type,
            square_footage=row.square_footage,
            opened_on=row.opened_on.date(),
            staff_count=row.staff_count,
            is_flagship=bool(row.is_flagship),
        ))
    db.session.commit()
    print(f"  loaded {len(df)} stores")


def load_categories():
    df = pd.read_csv(os.path.join(DATASET_DIR, "categories.csv"))
    for row in df.itertuples():
        db.session.add(Category(
            category_id=row.category_id,
            category_name=row.category_name,
            avg_margin_pct=row.avg_margin_pct,
        ))
    db.session.commit()
    print(f"  loaded {len(df)} categories")


def load_products():
    df = pd.read_csv(os.path.join(DATASET_DIR, "products.csv"))
    for row in df.itertuples():
        db.session.add(Product(
            product_id=row.product_id,
            product_name=row.product_name,
            category_id=row.category_id,
            cost_price=row.cost_price,
            selling_price=row.selling_price,
            brand=row.brand,
            is_active=bool(row.is_active),
        ))
    db.session.commit()
    print(f"  loaded {len(df)} products")


def load_customers():
    df = pd.read_csv(os.path.join(DATASET_DIR, "customers.csv"), parse_dates=["signup_date"])
    for row in df.itertuples():
        db.session.add(Customer(
            customer_id=row.customer_id,
            full_name=row.full_name,
            email=row.email,
            phone=str(row.phone),
            city=row.city,
            state=row.state,
            gender=row.gender,
            age=row.age,
            signup_date=row.signup_date.date(),
        ))
    db.session.commit()
    print(f"  loaded {len(df)} customers")


def load_orders_and_items():
    orders_df = pd.read_csv(os.path.join(DATASET_DIR, "orders.csv"), parse_dates=["order_date"])
    items_df = pd.read_csv(os.path.join(DATASET_DIR, "order_items.csv"))

    # bulk insert mappings are WAY faster than db.session.add() one row at a
    # time for ~25k+90k rows -- learned this after the first attempt took
    # something like 10 minutes and I got impatient
    order_mappings = [
        {
            "order_id": r.order_id,
            "customer_id": r.customer_id,
            "store_id": r.store_id,
            "order_date": r.order_date.date(),
            "payment_mode": r.payment_mode,
            "order_total": r.order_total,
            "order_profit": r.order_profit,
            "is_returned": bool(r.is_returned),
            "item_count": r.item_count,
        }
        for r in orders_df.itertuples()
    ]
    db.session.bulk_insert_mappings(Order, order_mappings)
    db.session.commit()
    print(f"  loaded {len(orders_df)} orders")

    item_mappings = [
        {
            "order_item_id": r.order_item_id,
            "order_id": r.order_id,
            "product_id": r.product_id,
            "quantity": r.quantity,
            "unit_price": r.unit_price,
            "line_total": r.line_total,
            "line_cost": r.line_cost,
        }
        for r in items_df.itertuples()
    ]
    db.session.bulk_insert_mappings(OrderItem, item_mappings)
    db.session.commit()
    print(f"  loaded {len(items_df)} order items")


def load_inventory():
    df = pd.read_csv(os.path.join(DATASET_DIR, "inventory.csv"), parse_dates=["last_restocked"])
    mappings = [
        {
            "inventory_id": r.inventory_id,
            "store_id": r.store_id,
            "product_id": r.product_id,
            "stock_quantity": r.stock_quantity,
            "reorder_level": r.reorder_level,
            "last_restocked": r.last_restocked.date(),
        }
        for r in df.itertuples()
    ]
    db.session.bulk_insert_mappings(Inventory, mappings)
    db.session.commit()
    print(f"  loaded {len(df)} inventory rows")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="drop and recreate all tables first")
    args = parser.parse_args()

    app = create_app()
    with app.app_context():
        if args.reset:
            print("Dropping + recreating all tables...")
            db.drop_all()
            db.create_all()
        else:
            db.create_all()  # no-op if tables already exist

        print("Loading stores...")
        load_stores()
        print("Loading categories...")
        load_categories()
        print("Loading products...")
        load_products()
        print("Loading customers...")
        load_customers()
        print("Loading orders + order items...")
        load_orders_and_items()
        print("Loading inventory...")
        load_inventory()

        print("\nAll done. Database is ready at database/retail_bi.db")


if __name__ == "__main__":
    main()
