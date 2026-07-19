"""
store_analytics.py + inventory bits

Store performance comparisons and inventory health checks (low stock,
dead stock, restock suggestions).
"""

import pandas as pd


def get_store_performance(engine):
    query = """
        SELECT s.store_id, s.store_name, s.city, s.store_type, s.staff_count,
               s.square_footage,
               SUM(o.order_total) as revenue,
               SUM(o.order_profit) as profit,
               COUNT(o.order_id) as order_count,
               COUNT(DISTINCT o.customer_id) as unique_customers,
               ROUND(SUM(o.order_total) * 1.0 / NULLIF(s.square_footage, 0), 2) as revenue_per_sqft
        FROM stores s
        LEFT JOIN orders o ON s.store_id = o.store_id AND o.is_returned = 0
        GROUP BY s.store_id
        ORDER BY revenue DESC
    """
    df = pd.read_sql(query, engine)
    df["revenue"] = df["revenue"].fillna(0)
    df["profit"] = df["profit"].fillna(0)

    # rank stores so underperformers are easy to flag on the dashboard
    df["revenue_rank"] = df["revenue"].rank(ascending=False, method="min").astype(int)
    median_rev = df["revenue"].median()
    df["is_underperforming"] = df["revenue"] < (median_rev * 0.5)

    return df.to_dict(orient="records")


def get_store_monthly_trend(engine, store_id=None):
    query = """
        SELECT store_id, order_date, order_total
        FROM orders
        WHERE is_returned = 0
    """
    params = {}
    if store_id:
        query += " AND store_id = :store_id"
        params["store_id"] = store_id

    df = pd.read_sql(query, engine, params=params, parse_dates=["order_date"])
    if df.empty:
        return []

    df["month_period"] = df["order_date"].dt.to_period("M")
    monthly = df.groupby(["store_id", "month_period"])["order_total"].sum().reset_index()
    monthly["month_period"] = monthly["month_period"].astype(str)
    monthly.columns = ["store_id", "month", "revenue"]
    return monthly.to_dict(orient="records")


def get_low_stock_items(engine, limit=50):
    query = """
        SELECT i.inventory_id, s.store_name, p.product_name, p.category_id,
               i.stock_quantity, i.reorder_level, i.last_restocked
        FROM inventory i
        JOIN stores s ON i.store_id = s.store_id
        JOIN products p ON i.product_id = p.product_id
        WHERE i.stock_quantity <= i.reorder_level
        ORDER BY (i.reorder_level - i.stock_quantity) DESC
        LIMIT :limit
    """
    df = pd.read_sql(query, engine, params={"limit": limit})
    return df.to_dict(orient="records")


def get_dead_stock(engine, min_stock_qty=20):
    """
    Products sitting at meaningfully high stock levels that have sold
    almost nothing in the last 60 days -- classic dead stock candidates
    for a clearance/discount push.
    """
    query = """
        SELECT p.product_id, p.product_name, i.store_id, i.stock_quantity,
               COALESCE(recent_sales.units_sold_60d, 0) as units_sold_60d
        FROM inventory i
        JOIN products p ON i.product_id = p.product_id
        LEFT JOIN (
            SELECT oi.product_id, o.store_id, SUM(oi.quantity) as units_sold_60d
            FROM order_items oi
            JOIN orders o ON oi.order_id = o.order_id
            WHERE o.order_date >= date('now', '-60 day') AND o.is_returned = 0
            GROUP BY oi.product_id, o.store_id
        ) recent_sales ON recent_sales.product_id = i.product_id AND recent_sales.store_id = i.store_id
        WHERE i.stock_quantity >= :min_stock_qty
        ORDER BY units_sold_60d ASC, i.stock_quantity DESC
        LIMIT 50
    """
    df = pd.read_sql(query, engine, params={"min_stock_qty": min_stock_qty})
    # only really "dead" if sales are near zero
    return df[df["units_sold_60d"] <= 2].to_dict(orient="records")


def get_inventory_turnover(engine):
    """
    Rough inventory turnover ratio per category: COGS sold in last 90 days
    / average inventory value. Higher = moving faster.
    """
    cogs_query = """
        SELECT p.category_id, SUM(oi.line_cost) as cogs_90d
        FROM order_items oi
        JOIN products p ON oi.product_id = p.product_id
        JOIN orders o ON oi.order_id = o.order_id
        WHERE o.order_date >= date('now', '-90 day') AND o.is_returned = 0
        GROUP BY p.category_id
    """
    inv_value_query = """
        SELECT p.category_id, SUM(i.stock_quantity * p.cost_price) as inventory_value
        FROM inventory i
        JOIN products p ON i.product_id = p.product_id
        GROUP BY p.category_id
    """
    cat_query = "SELECT category_id, category_name FROM categories"

    cogs_df = pd.read_sql(cogs_query, engine)
    inv_df = pd.read_sql(inv_value_query, engine)
    cat_df = pd.read_sql(cat_query, engine)

    merged = cat_df.merge(cogs_df, on="category_id", how="left").merge(inv_df, on="category_id", how="left")
    merged["cogs_90d"] = merged["cogs_90d"].fillna(0)
    merged["inventory_value"] = merged["inventory_value"].fillna(0)
    merged["turnover_ratio"] = (merged["cogs_90d"] / merged["inventory_value"].replace(0, pd.NA)).fillna(0).round(2)

    return merged.sort_values("turnover_ratio", ascending=False).to_dict(orient="records")
