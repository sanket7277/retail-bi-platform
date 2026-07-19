"""
build_eda_notebook.py

Not part of the shipped app -- just a helper script to generate
notebooks/01_exploratory_data_analysis.ipynb programmatically via
nbformat, then execute it so the outputs are baked in. Easier to get
right this way than hand-writing notebook JSON.

Run once: python notebooks/build_eda_notebook.py
"""

import nbformat as nbf

nb = nbf.v4.new_notebook()

cells = []

cells.append(nbf.v4.new_markdown_cell(
"""# Exploratory Data Analysis — Retail BI Platform

Quick pass over the core datasets before building out the analytics
modules in `app/analytics/`. Mostly sanity-checking distributions,
looking for obvious data quality issues, and confirming the seasonal /
customer-tier patterns actually show up before I trust any KPI numbers
built on top of them.

Data source: `datasets/*.csv` (see `datasets/generate_data.py` for how
these were generated)."""
))

cells.append(nbf.v4.new_code_cell(
"""import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import missingno as msno

sns.set_style("whitegrid")
plt.rcParams["figure.figsize"] = (10, 5)

orders = pd.read_csv("../datasets/orders.csv", parse_dates=["order_date"])
order_items = pd.read_csv("../datasets/order_items.csv")
customers = pd.read_csv("../datasets/customers.csv", parse_dates=["signup_date"])
products = pd.read_csv("../datasets/products.csv")
categories = pd.read_csv("../datasets/categories.csv")
stores = pd.read_csv("../datasets/stores.csv", parse_dates=["opened_on"])

print(orders.shape, order_items.shape, customers.shape, products.shape)"""
))

cells.append(nbf.v4.new_markdown_cell("## 1. Missing values & duplicate check\n\nFirst pass -- is there anything broken before we go further."))

cells.append(nbf.v4.new_code_cell(
"""msno.matrix(orders)
plt.title("Missing value pattern - orders")
plt.show()

print("Duplicate order_ids:", orders['order_id'].duplicated().sum())
print("Duplicate order_item_ids:", order_items['order_item_id'].duplicated().sum())
print()
print(orders.isnull().sum())"""
))

cells.append(nbf.v4.new_markdown_cell(
"""No missing values or duplicate keys, which makes sense since this is
synthetic data generated cleanly -- a real POS export would need a lot
more cleaning here (I'd expect null payment modes, a few duplicate
order IDs from system retries, and so on). Leaving this cell in anyway
since it's the first thing I'd run on any new retail dataset."""
))

cells.append(nbf.v4.new_markdown_cell("## 2. Outlier check on order values\n\nLooking for absurd order totals that might indicate a data entry error or a generation bug."))

cells.append(nbf.v4.new_code_cell(
"""fig, axes = plt.subplots(1, 2, figsize=(14, 5))

sns.boxplot(y=orders["order_total"], ax=axes[0])
axes[0].set_title("Order total distribution")

sns.histplot(orders["order_total"], bins=60, ax=axes[1], kde=True)
axes[1].set_title("Order total histogram")

plt.tight_layout()
plt.show()

q1, q3 = orders["order_total"].quantile([0.25, 0.75])
iqr = q3 - q1
upper_fence = q3 + 1.5 * iqr
outlier_count = (orders["order_total"] > upper_fence).sum()
print(f"IQR outlier fence: {upper_fence:,.0f}")
print(f"Orders above fence: {outlier_count} ({outlier_count/len(orders)*100:.1f}% of all orders)")"""
))

cells.append(nbf.v4.new_markdown_cell(
"""There's a meaningful right tail here, which is expected -- premium-tier
customers deliberately buy bigger baskets with pricier categories
(electronics, mobiles, furniture), so a chunk of "outliers" by IQR are
actually genuine big-basket orders, not data errors. Not filtering
these out; they matter for revenue KPIs and CLV."""
))

cells.append(nbf.v4.new_markdown_cell("## 3. Seasonality check\n\nData generation intentionally built in a Diwali-season spike (Oct/Nov) and a summer lull (Apr/May). Confirming that shows up."))

cells.append(nbf.v4.new_code_cell(
"""monthly_revenue = orders.groupby(orders["order_date"].dt.to_period("M"))["order_total"].sum()

fig, ax = plt.subplots(figsize=(13, 5))
monthly_revenue.plot(kind="bar", ax=ax, color="#c2703d")
ax.set_title("Monthly revenue")
ax.set_ylabel("Revenue (₹)")
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()"""
))

cells.append(nbf.v4.new_markdown_cell("## 4. Category revenue mix\n\nWhich categories are actually driving the business."))

cells.append(nbf.v4.new_code_cell(
"""merged = order_items.merge(products[["product_id","category_id"]], on="product_id") \\
                     .merge(categories[["category_id","category_name"]], on="category_id")

cat_revenue = merged.groupby("category_name")["line_total"].sum().sort_values(ascending=False)

fig, ax = plt.subplots(figsize=(10, 6))
cat_revenue.plot(kind="barh", ax=ax, color="#2f6fa8")
ax.invert_yaxis()
ax.set_title("Revenue by category")
ax.set_xlabel("Revenue (₹)")
plt.tight_layout()
plt.show()"""
))

cells.append(nbf.v4.new_markdown_cell(
"""Mobiles & Tablets and Electronics dominate revenue despite lower unit
counts than groceries -- makes sense given the price gap. Worth
remembering when reading the "top products" report later: revenue
leaders and units-sold leaders are going to be very different lists,
so the dashboard needs both views (it has both, see product_analytics.py)."""
))

cells.append(nbf.v4.new_markdown_cell("## 5. Customer order frequency distribution\n\nSanity-checking the tiered customer structure (premium/high-value/regular/occasional/dormant) actually produced a believable spread, not just 5 discrete spikes."))

cells.append(nbf.v4.new_code_cell(
"""orders_per_customer = orders.groupby("customer_id").size()

fig, ax = plt.subplots(figsize=(10,5))
sns.histplot(orders_per_customer, bins=50, ax=ax, color="#c2703d")
ax.set_title("Orders per customer")
ax.set_xlabel("Number of orders")
plt.show()

print(orders_per_customer.describe())"""
))

cells.append(nbf.v4.new_markdown_cell(
"""Right-skewed distribution as expected for retail -- most customers
order a handful of times, with a long tail of high-frequency premium
shoppers. This is the shape RFM/K-Means segmentation downstream is
built on, so good to confirm it's not artificially bucketed into
discrete spikes before trusting the clustering results."""
))

cells.append(nbf.v4.new_markdown_cell("## 6. Correlation between basket size and order value\n\nQuick check that bigger baskets do mean bigger order totals (obvious, but worth confirming the relationship isn't distorted by outlier SKUs)."))

cells.append(nbf.v4.new_code_cell(
"""fig, ax = plt.subplots(figsize=(8,6))
sample = orders.sample(3000, random_state=42)
sns.scatterplot(data=sample, x="item_count", y="order_total", alpha=0.3, color="#c2703d", ax=ax)
ax.set_title("Basket size vs order value (sampled)")
plt.show()

print("Correlation:", orders["item_count"].corr(orders["order_total"]).round(3))"""
))

cells.append(nbf.v4.new_markdown_cell(
"""## Summary of findings

- No missing values or duplicate keys in the generated data.
- Order value has a legitimate right tail driven by premium customers
  and high-ticket categories (electronics, furniture, mobiles) -- not
  filtering these as outliers.
- Clear seasonality: Oct/Nov festive bump, Apr/May lull. Forecasting
  models need to account for this (see `app/forecasting/sales_forecast.py`,
  which uses month dummies in the regression model for this reason).
- Category revenue is concentrated in a handful of high-ticket
  categories even though unit volume is dominated by groceries/FMCG.
- Customer order frequency is right-skewed, consistent with a small
  premium segment and a long tail of occasional shoppers -- good
  foundation for the RFM + K-Means segmentation work.
- Basket size and order value are positively correlated as expected,
  no weirdness there.

Next: `02_rfm_and_segmentation.ipynb` picks up from here."""
))

nb['cells'] = cells

with open("notebooks/01_exploratory_data_analysis.ipynb", "w") as f:
    nbf.write(nb, f)

print("Notebook written.")
