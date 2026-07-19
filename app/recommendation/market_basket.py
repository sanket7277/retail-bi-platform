"""
market_basket.py

Association rule mining over order_items using mlxtend's Apriori
implementation. Goal: find "people who bought X also bought Y" patterns
to power the recommendation engine and the "frequently bought together"
widgets on product pages.

Note on scale: with 150 products and ~25k orders this runs fine on a
single machine in a few seconds. If this dataset ever grew to the size
of a real retailer's (millions of SKUs) we'd need FP-Growth or a
distributed approach instead -- Apriori's candidate generation step
gets brutal fast. Leaving a note here since this came up when I was
first researching which algorithm to use.
"""

import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules
from mlxtend.preprocessing import TransactionEncoder


def build_basket_matrix(engine, min_order_items=2):
    """
    Builds a one-hot encoded transaction matrix: rows = orders,
    columns = products, values = True/False whether that product was
    in that order. Apriori needs this shape.

    Filtering out single-item orders since they contribute nothing to
    "bought together" patterns and just slow things down.
    """
    query = """
        SELECT oi.order_id, p.product_name
        FROM order_items oi
        JOIN products p ON oi.product_id = p.product_id
        JOIN orders o ON oi.order_id = o.order_id
        WHERE o.item_count >= :min_items AND o.is_returned = 0
    """
    df = pd.read_sql(query, engine, params={"min_items": min_order_items})

    transactions = df.groupby("order_id")["product_name"].apply(list).tolist()

    te = TransactionEncoder()
    te_array = te.fit(transactions).transform(transactions)
    basket_df = pd.DataFrame(te_array, columns=te.columns_)

    return basket_df


def mine_association_rules(engine, min_support=0.003, min_confidence=0.15, min_lift=1.0):
    """
    Runs Apriori + association_rules and returns a cleaned up rules
    DataFrame sorted by lift (lift is generally the more useful ranking
    metric than confidence alone, since confidence can be misleadingly
    high just because a product is popular overall).

    On min_support: with 150 SKUs and baskets averaging ~3-4 items,
    individual product support already sits around 2-4%, so joint
    support for any specific pair naturally lands well under 1%.
    Started at min_support=0.05 (way too strict, returned nothing),
    tried 0.01 (still returned zero pair rules -- checked manually and
    even the strongest known bundle, Laptop+Mouse, only hits ~0.5% joint
    support), and settled on 0.003 after confirming that's where the
    intentionally-seeded bundle pairs actually clear the bar. If this
    dataset scales up to more orders per SKU, this threshold should move
    back up -- it's tuned for this specific catalog size, not a magic
    constant.
    """
    basket_df = build_basket_matrix(engine)

    frequent_itemsets = apriori(basket_df, min_support=min_support, use_colnames=True)
    if frequent_itemsets.empty:
        return pd.DataFrame(), frequent_itemsets

    rules = association_rules(frequent_itemsets, metric="confidence", min_threshold=min_confidence)
    rules = rules[rules["lift"] >= min_lift].copy()

    # mlxtend gives frozensets for antecedents/consequents -- convert to
    # readable strings for display and DB storage
    rules["antecedents_str"] = rules["antecedents"].apply(lambda s: ", ".join(sorted(s)))
    rules["consequents_str"] = rules["consequents"].apply(lambda s: ", ".join(sorted(s)))

    # only keep single-item -> single-item rules for the recommendation
    # engine (multi-item antecedents are interesting analytically but
    # awkward to turn into a simple "if X then recommend Y" widget)
    simple_rules = rules[
        (rules["antecedents"].apply(len) == 1) & (rules["consequents"].apply(len) == 1)
    ].copy()

    simple_rules = simple_rules.sort_values("lift", ascending=False)

    return simple_rules[[
        "antecedents_str", "consequents_str", "support", "confidence", "lift"
    ]].rename(columns={"antecedents_str": "antecedent", "consequents_str": "consequent"}), frequent_itemsets


def get_recommendations_for_product(engine, product_name, top_n=5, min_confidence=0.1):
    """Convenience wrapper for the product detail page: given a product
    name, return the top N "frequently bought with" products."""
    rules, _ = mine_association_rules(engine, min_confidence=min_confidence)
    if rules.empty:
        return []

    matches = rules[rules["antecedent"] == product_name].sort_values("lift", ascending=False)
    return matches.head(top_n).to_dict(orient="records")


def persist_rules_to_db(db_session, rules_df):
    """Writes mined rules into the recommendations table. Called after
    mine_association_rules(). Clears out old rules first since we only
    want to show the latest run's recommendations."""
    from app.models import Recommendation, Product

    # build a name -> id lookup so we can store product_id FKs
    products = db_session.query(Product.product_id, Product.product_name).all()
    name_to_id = {name: pid for pid, name in products}

    db_session.query(Recommendation).delete()

    for row in rules_df.itertuples():
        ant_id = name_to_id.get(row.antecedent)
        con_id = name_to_id.get(row.consequent)
        if ant_id is None or con_id is None:
            continue
        db_session.add(Recommendation(
            antecedent_product_id=ant_id,
            consequent_product_id=con_id,
            support=float(row.support),
            confidence=float(row.confidence),
            lift=float(row.lift),
        ))

    db_session.commit()


if __name__ == "__main__":
    import os
    import sys
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
    from app import create_app
    from app.extensions import db

    app = create_app()
    with app.app_context():
        rules_df, itemsets = mine_association_rules(db.engine)
        print(f"Found {len(itemsets)} frequent itemsets, {len(rules_df)} usable 1-to-1 rules")
        print(rules_df.head(15))
        persist_rules_to_db(db.session, rules_df)
        print("Rules written to database.")
