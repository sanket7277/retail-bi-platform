# kpi_service.py
# Getting all the numbers for the dashboard
# Using pandas to run SQL queries and calculate stuff

import pandas as pd
from datetime import date, timedelta


def _read_orders(engine, start_date=None, end_date=None):
    query = "SELECT * FROM orders WHERE is_returned = 0"
    params = {}
    if start_date:
        query += " AND order_date >= :start_date"
        params["start_date"] = start_date
    if end_date:
        query += " AND order_date <= :end_date"
        params["end_date"] = end_date
    return pd.read_sql(query, engine, params=params, parse_dates=["order_date"])


def get_headline_kpis(engine, start_date=None, end_date=None):
    # get the big numbers for top cards
    orders = _read_orders(engine, start_date, end_date)

    if orders.empty:
        return {
            "total_revenue": 0, "total_profit": 0, "gross_margin_pct": 0,
            "total_orders": 0, "avg_order_value": 0, "avg_basket_size": 0,
        }

    total_revenue = orders["order_total"].sum()
    total_profit = orders["order_profit"].sum()
    total_orders = len(orders)
    # print("Total Revenue:", total_revenue) # for debugging

    return {
        "total_revenue": round(total_revenue, 2),
        "total_profit": round(total_profit, 2),
        "gross_margin_pct": round((total_profit / total_revenue) * 100, 2) if total_revenue else 0,
        "total_orders": total_orders,
        "avg_order_value": round(total_revenue / total_orders, 2) if total_orders else 0,
        "avg_basket_size": round(orders["item_count"].mean(), 2),
    }


def get_revenue_growth(engine):
    # calculate growth mom and yoy
    orders = _read_orders(engine)
    if orders.empty:
        return {"mom_growth_pct": 0, "yoy_growth_pct": 0}

    orders["month_period"] = orders["order_date"].dt.to_period("M")
    monthly_rev = orders.groupby("month_period")["order_total"].sum().sort_index()

    if len(monthly_rev) < 2:
        return {"mom_growth_pct": 0, "yoy_growth_pct": 0}

    latest_month = monthly_rev.index[-1]
    prev_month = monthly_rev.index[-2]
    mom_growth = ((monthly_rev[latest_month] - monthly_rev[prev_month]) / monthly_rev[prev_month]) * 100

    yoy_growth = 0
    same_month_last_year = latest_month - 12
    if same_month_last_year in monthly_rev.index:
        prior_year_val = monthly_rev[same_month_last_year]
        if prior_year_val:
            yoy_growth = ((monthly_rev[latest_month] - prior_year_val) / prior_year_val) * 100

    return {
        "mom_growth_pct": round(mom_growth, 2),
        "yoy_growth_pct": round(yoy_growth, 2),
        "latest_month": str(latest_month),
    }


def get_monthly_revenue_trend(engine, months_back=18):
    orders = _read_orders(engine)
    if orders.empty:
        return []

    orders["month_period"] = orders["order_date"].dt.to_period("M")
    monthly = orders.groupby("month_period").agg(
        revenue=("order_total", "sum"),
        profit=("order_profit", "sum"),
        orders=("order_id", "count"),
    ).sort_index().tail(months_back)

    monthly = monthly.reset_index()
    monthly["month_period"] = monthly["month_period"].astype(str)
    return monthly.to_dict(orient="records")


def get_daily_orders_trend(engine, days_back=90):
    cutoff = date.today() - timedelta(days=days_back)
    orders = _read_orders(engine, start_date=cutoff)
    if orders.empty:
        return []

    daily = orders.groupby(orders["order_date"].dt.date).agg(
        revenue=("order_total", "sum"),
        orders=("order_id", "count"),
    ).reset_index()
    daily.columns = ["order_date", "revenue", "orders"]
    daily["order_date"] = daily["order_date"].astype(str)
    return daily.to_dict(orient="records")


def get_repeat_customer_rate(engine):
    # percentage of repeat customers
    query = """
        SELECT customer_id, COUNT(*) as order_count
        FROM orders
        WHERE is_returned = 0
        GROUP BY customer_id
    """
    df = pd.read_sql(query, engine)
    if df.empty:
        return {"repeat_customer_rate_pct": 0, "repeat_customers": 0, "total_customers": 0}

    repeat_customers = (df["order_count"] > 1).sum()
    total_customers = len(df)
    return {
        "repeat_customer_rate_pct": round((repeat_customers / total_customers) * 100, 2),
        "repeat_customers": int(repeat_customers),
        "total_customers": int(total_customers),
    }


def get_top_categories(engine, limit=8):
    query = """
        SELECT c.category_name,
               SUM(oi.line_total) as revenue,
               SUM(oi.line_total - oi.line_cost) as profit,
               SUM(oi.quantity) as units_sold
        FROM order_items oi
        JOIN products p ON oi.product_id = p.product_id
        JOIN categories c ON p.category_id = c.category_id
        JOIN orders o ON oi.order_id = o.order_id
        WHERE o.is_returned = 0
        GROUP BY c.category_name
        ORDER BY revenue DESC
        LIMIT :limit
    """
    df = pd.read_sql(query, engine, params={"limit": limit})
    return df.to_dict(orient="records")


def get_top_stores(engine, limit=10):
    query = """
        SELECT s.store_name, s.city,
               SUM(o.order_total) as revenue,
               SUM(o.order_profit) as profit,
               COUNT(o.order_id) as order_count,
               COUNT(DISTINCT o.customer_id) as unique_customers
        FROM orders o
        JOIN stores s ON o.store_id = s.store_id
        WHERE o.is_returned = 0
        GROUP BY s.store_id
        ORDER BY revenue DESC
        LIMIT :limit
    """
    df = pd.read_sql(query, engine, params={"limit": limit})
    return df.to_dict(orient="records")


def get_payment_mode_breakdown(engine):
    query = """
        SELECT payment_mode, COUNT(*) as order_count, SUM(order_total) as revenue
        FROM orders
        WHERE is_returned = 0
        GROUP BY payment_mode
        ORDER BY revenue DESC
    """
    df = pd.read_sql(query, engine)
    return df.to_dict(orient="records")


def get_inventory_value(engine):
    # total inventory value
    query = """
        SELECT SUM(i.stock_quantity * p.cost_price) as inventory_value,
               COUNT(*) as sku_count
        FROM inventory i
        JOIN products p ON i.product_id = p.product_id
    """
    df = pd.read_sql(query, engine)
    row = df.iloc[0]
    return {
        "inventory_value": round(row["inventory_value"] or 0, 2),
        "sku_count": int(row["sku_count"] or 0),
    }
