"""
customer_analytics.py

RFM (Recency, Frequency, Monetary) analysis. This feeds both the
customer analytics page directly (as a table) and the K-Means
segmentation model in app/machine_learning/segmentation.py (as features).

I'm using quintile-based scoring (1-5) for each of R/F/M, which is the
standard textbook approach -- not reinventing anything here, just
implementing it cleanly.
"""

import pandas as pd
from datetime import date


def compute_rfm(engine, reference_date=None):
    """
    Returns a DataFrame with one row per customer:
    customer_id, recency_days, frequency, monetary, r_score, f_score, m_score, rfm_segment
    """
    if reference_date is None:
        reference_date = date.today()

    query = """
        SELECT customer_id, order_date, order_total
        FROM orders
        WHERE is_returned = 0
    """
    orders = pd.read_sql(query, engine, parse_dates=["order_date"])

    if orders.empty:
        return pd.DataFrame(columns=[
            "customer_id", "recency_days", "frequency", "monetary",
            "r_score", "f_score", "m_score", "rfm_segment"
        ])

    ref_ts = pd.Timestamp(reference_date)

    rfm = orders.groupby("customer_id").agg(
        last_order_date=("order_date", "max"),
        frequency=("order_date", "count"),
        monetary=("order_total", "sum"),
    ).reset_index()

    rfm["recency_days"] = (ref_ts - rfm["last_order_date"]).dt.days

    # quintile scoring -- lower recency is better (more recent = higher score)
    # qcut can throw errors when there aren't enough unique values to make 5
    # bins, so falling back to rank-based cut if that happens
    def safe_qcut_score(series, ascending_is_good, bins=5):
        try:
            if ascending_is_good:
                return pd.qcut(series.rank(method="first"), bins, labels=range(1, bins + 1)).astype(int)
            else:
                return pd.qcut(series.rank(method="first", ascending=False), bins, labels=range(1, bins + 1)).astype(int)
        except ValueError:
            # not enough distinct values -- just give everyone a mid score
            return pd.Series([3] * len(series), index=series.index)

    rfm["r_score"] = safe_qcut_score(rfm["recency_days"], ascending_is_good=False)  # low recency_days = good
    rfm["f_score"] = safe_qcut_score(rfm["frequency"], ascending_is_good=True)
    rfm["m_score"] = safe_qcut_score(rfm["monetary"], ascending_is_good=True)

    rfm["rfm_total"] = rfm["r_score"] + rfm["f_score"] + rfm["m_score"]

    def label_segment(row):
        # simple rule-based labeling on top of the scores, separate from
        # the K-Means clusters (that's a different, more data-driven cut)
        if row["r_score"] >= 4 and row["f_score"] >= 4 and row["m_score"] >= 4:
            return "Champions"
        if row["f_score"] >= 4 and row["m_score"] >= 3:
            return "Loyal Customers"
        if row["r_score"] <= 2 and row["f_score"] <= 2:
            return "At Risk"
        if row["r_score"] >= 4 and row["f_score"] <= 2:
            return "New Customers"
        if row["r_score"] <= 2:
            return "Inactive / Churned"
        return "Regular Customers"

    rfm["rfm_segment"] = rfm.apply(label_segment, axis=1)

    return rfm[[
        "customer_id", "recency_days", "frequency", "monetary",
        "r_score", "f_score", "m_score", "rfm_total", "rfm_segment"
    ]]


def get_customer_lifetime_value(engine):
    """
    Simple historical CLV (sum of all spend to date) rather than a
    predictive CLV model. A predictive version would need churn
    probability modeling which felt like overkill for this project --
    happy to extend later if needed.
    """
    query = """
        SELECT customer_id, SUM(order_total) as total_spent, COUNT(*) as total_orders,
               AVG(order_total) as avg_order_value
        FROM orders
        WHERE is_returned = 0
        GROUP BY customer_id
        ORDER BY total_spent DESC
    """
    return pd.read_sql(query, engine)


def get_segment_summary(engine):
    """Aggregates by whatever segment label is currently stored on the
    customers table (populated by the K-Means job)."""
    query = """
        SELECT current_segment,
               COUNT(*) as customer_count
        FROM customers
        WHERE current_segment IS NOT NULL
        GROUP BY current_segment
    """
    df = pd.read_sql(query, engine)

    # join in revenue per segment
    revenue_query = """
        SELECT c.current_segment, SUM(o.order_total) as total_revenue,
               AVG(o.order_total) as avg_order_value
        FROM orders o
        JOIN customers c ON o.customer_id = c.customer_id
        WHERE o.is_returned = 0 AND c.current_segment IS NOT NULL
        GROUP BY c.current_segment
    """
    rev_df = pd.read_sql(revenue_query, engine)

    merged = df.merge(rev_df, on="current_segment", how="left")
    return merged.to_dict(orient="records")


def get_city_wise_customers(engine, limit=15):
    query = """
        SELECT c.city,
               COUNT(DISTINCT c.customer_id) as customer_count,
               SUM(o.order_total) as revenue
        FROM customers c
        JOIN orders o ON c.customer_id = o.customer_id
        WHERE o.is_returned = 0
        GROUP BY c.city
        ORDER BY revenue DESC
        LIMIT :limit
    """
    df = pd.read_sql(query, engine, params={"limit": limit})
    return df.to_dict(orient="records")
