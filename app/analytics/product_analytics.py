"""
product_analytics.py

Top/bottom sellers, fast vs slow movers, and category-level performance
trends. Nothing too fancy, mostly SQL aggregations over order_items.
"""

import pandas as pd


def get_top_products(engine, limit=15, by="revenue"):
    sort_col = {"revenue": "revenue", "profit": "profit", "units": "units_sold"}.get(by, "revenue")
    query = f"""
        SELECT p.product_id, p.product_name, c.category_name,
               SUM(oi.line_total) as revenue,
               SUM(oi.line_total - oi.line_cost) as profit,
               SUM(oi.quantity) as units_sold,
               COUNT(DISTINCT oi.order_id) as order_count
        FROM order_items oi
        JOIN products p ON oi.product_id = p.product_id
        JOIN categories c ON p.category_id = c.category_id
        JOIN orders o ON oi.order_id = o.order_id
        WHERE o.is_returned = 0
        GROUP BY p.product_id
        ORDER BY {sort_col} DESC
        LIMIT :limit
    """
    df = pd.read_sql(query, engine, params={"limit": limit})
    return df.to_dict(orient="records")


def get_worst_products(engine, limit=15):
    """Bottom sellers by revenue -- helpful for spotting dead stock
    candidates or products that should maybe be discontinued/discounted."""
    query = """
        SELECT p.product_id, p.product_name, c.category_name,
               COALESCE(SUM(oi.line_total), 0) as revenue,
               COALESCE(SUM(oi.quantity), 0) as units_sold
        FROM products p
        JOIN categories c ON p.category_id = c.category_id
        LEFT JOIN order_items oi ON p.product_id = oi.product_id
        LEFT JOIN orders o ON oi.order_id = o.order_id AND o.is_returned = 0
        GROUP BY p.product_id
        ORDER BY revenue ASC
        LIMIT :limit
    """
    df = pd.read_sql(query, engine, params={"limit": limit})
    return df.to_dict(orient="records")


def get_category_performance(engine):
    query = """
        SELECT c.category_name,
               SUM(oi.line_total) as revenue,
               SUM(oi.line_total - oi.line_cost) as profit,
               ROUND(SUM(oi.line_total - oi.line_cost) * 100.0 / NULLIF(SUM(oi.line_total), 0), 2) as margin_pct,
               SUM(oi.quantity) as units_sold,
               COUNT(DISTINCT oi.order_id) as order_count
        FROM order_items oi
        JOIN products p ON oi.product_id = p.product_id
        JOIN categories c ON p.category_id = c.category_id
        JOIN orders o ON oi.order_id = o.order_id
        WHERE o.is_returned = 0
        GROUP BY c.category_name
        ORDER BY revenue DESC
    """
    df = pd.read_sql(query, engine)
    return df.to_dict(orient="records")


def get_category_monthly_trend(engine, top_n_categories=6):
    """
    Used to spot categories with declining sales -- one of the specific
    business questions this whole platform is supposed to answer.
    Returns monthly revenue per category for the top N categories by
    total revenue, so the trend chart doesn't get cluttered with 15 lines.
    """
    query = """
        SELECT c.category_name, o.order_date,
               oi.line_total
        FROM order_items oi
        JOIN products p ON oi.product_id = p.product_id
        JOIN categories c ON p.category_id = c.category_id
        JOIN orders o ON oi.order_id = o.order_id
        WHERE o.is_returned = 0
    """
    df = pd.read_sql(query, engine, parse_dates=["order_date"])
    if df.empty:
        return []

    top_categories = df.groupby("category_name")["line_total"].sum().nlargest(top_n_categories).index
    df = df[df["category_name"].isin(top_categories)]

    df["month_period"] = df["order_date"].dt.to_period("M")
    monthly = df.groupby(["category_name", "month_period"])["line_total"].sum().reset_index()
    monthly["month_period"] = monthly["month_period"].astype(str)
    monthly.columns = ["category_name", "month", "revenue"]

    return monthly.to_dict(orient="records")


def detect_declining_categories(engine, lookback_months=3):
    """
    Flags categories where revenue in the most recent `lookback_months`
    is meaningfully lower than the `lookback_months` before that.
    Simple period-over-period comparison, not a statistical trend test --
    good enough to surface candidates for a human to look into further.
    """
    query = """
        SELECT c.category_name, o.order_date, oi.line_total
        FROM order_items oi
        JOIN products p ON oi.product_id = p.product_id
        JOIN categories c ON p.category_id = c.category_id
        JOIN orders o ON oi.order_id = o.order_id
        WHERE o.is_returned = 0
    """
    df = pd.read_sql(query, engine, parse_dates=["order_date"])
    if df.empty:
        return []

    df["month_period"] = df["order_date"].dt.to_period("M")
    all_months = sorted(df["month_period"].unique())
    if len(all_months) < lookback_months * 2:
        return []  # not enough history to compare fairly

    recent_months = all_months[-lookback_months:]
    prior_months = all_months[-lookback_months * 2:-lookback_months]

    recent_rev = df[df["month_period"].isin(recent_months)].groupby("category_name")["line_total"].sum()
    prior_rev = df[df["month_period"].isin(prior_months)].groupby("category_name")["line_total"].sum()

    comparison = pd.DataFrame({"recent_revenue": recent_rev, "prior_revenue": prior_rev}).fillna(0)
    comparison["change_pct"] = ((comparison["recent_revenue"] - comparison["prior_revenue"])
                                 / comparison["prior_revenue"].replace(0, pd.NA)) * 100
    comparison = comparison.dropna(subset=["change_pct"])
    declining = comparison[comparison["change_pct"] < -5].sort_values("change_pct")

    return declining.reset_index().rename(columns={"index": "category_name"}).to_dict(orient="records")
