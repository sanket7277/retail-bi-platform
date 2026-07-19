# RetailIQ — Retail Business Intelligence & Predictive Analytics Platform

An internal-style analytics tool for a multi-store retail chain, built to
demonstrate the kind of data science and analytics engineering work you'd
actually do at a company like a D-Mart, Reliance Retail, or BigBasket:
KPI reporting, customer segmentation, market basket analysis, and sales
forecasting, all sitting behind a real Flask app with a proper database
schema.

This is a portfolio project — the data is synthetic (see
[Dataset](#dataset) below) but generated with deliberate business logic
(seasonality, customer tiers, underperforming stores, product bundles)
so the analytics have real patterns to find rather than pure noise.

---

## Screenshots

The dashboard, customer segmentation, and market basket pages are the
best starting points if you're skimming this repo — see
`/reports/screenshots` (or run the app locally, it takes about 2 minutes
to get running).

---

## Why this exists

Most "retail analytics dashboard" portfolio projects are a single Kaggle
CSV thrown into a generic Plotly Dash template. This one instead tries
to look like what actually ships internally at a mid-size retailer:

- A normalized relational schema (not one giant denormalized CSV)
- A real backend (Flask, blueprints, SQLAlchemy models) instead of a
  notebook-only "dashboard"
- Multiple forecasting models actually compared against each other with
  real error metrics, not just "here's a chart that goes up and to the
  right"
- Segmentation and market basket analysis that surface things you can
  act on (which stores are underperforming, which products to bundle,
  which categories are declining)

---

## Architecture

```
Browser (Bootstrap 5 + Chart.js, server-rendered Jinja templates)
        │
        ▼
Flask app (blueprints per feature area)
        │
        ├── routes/         → page controllers, call into analytics/ml layers
        ├── api/             → JSON endpoints for AJAX chart refreshes
        ├── analytics/       → SQL + pandas business logic (KPIs, RFM, etc.)
        ├── machine_learning/→ K-Means customer segmentation
        ├── forecasting/     → moving average / linear regression / ARIMA
        ├── recommendation/  → Apriori market basket analysis
        └── models/          → SQLAlchemy ORM models
        │
        ▼
SQLite (dev) — swappable for Postgres/MySQL, see Database section
```

The analytics/ML/forecasting layers are plain Python modules that take
a SQLAlchemy engine as an argument. That means every analysis function
can be:
- called from a Flask route (for the dashboard)
- called from a notebook (for exploration)
- run standalone from the command line (`python -m app.machine_learning.segmentation`)

without any code duplication.

---

## Folder structure

```
retail-bi-platform/
├── app/
│   ├── __init__.py           # Flask app factory
│   ├── extensions.py         # db, login_manager, migrate singletons
│   ├── models/                # SQLAlchemy models (one file per domain area)
│   ├── routes/                 # page controllers (blueprints)
│   ├── api/                    # JSON REST endpoints
│   ├── analytics/               # KPI / customer / product / store SQL+pandas logic
│   ├── machine_learning/         # K-Means segmentation
│   ├── forecasting/               # sales forecasting (3 models compared)
│   ├── recommendation/             # Apriori market basket analysis
│   ├── utils/                       # Jinja filters (currency/number formatting)
│   ├── templates/                    # Jinja templates
│   └── static/                        # CSS / JS
├── database/
│   └── load_data.py           # CSV → SQLite loader
├── datasets/
│   ├── generate_data.py       # synthetic data generator
│   └── *.csv                  # generated datasets
├── notebooks/
│   └── 01_exploratory_data_analysis.ipynb
├── config.py
├── requirements.txt
└── run.py
```

---

## Features

### Executive Dashboard
Total revenue/profit, gross margin, AOV, basket size, repeat customer
rate, inventory value, MoM/YoY growth, monthly revenue+profit trend,
top categories/stores/products, payment mode split, declining category
alerts.

### Customer Analytics
RFM (Recency/Frequency/Monetary) segmentation with rule-based labels
(Champions, Loyal, At Risk, New, Inactive, Regular), lifetime value
ranking, city-wise revenue breakdown.

### Customer Segmentation (Machine Learning)
K-Means clustering on RFM features, with:
- Elbow method + silhouette score across k=2 to k=8
- A practical k-selection rule (see the docstring in
  `app/machine_learning/segmentation.py` for why pure silhouette-maximization
  isn't always the right call for business segmentation)
- Automatic business labeling of clusters (Premium / High Value / Regular /
  Inactive, etc.) based on relative cluster characteristics, not hardcoded
  cluster indices
- An in-app "Run segmentation" button that retrains the model on demand

### Product Analytics
Top/bottom sellers by revenue, profit, or units; category performance
and margin; category revenue trend over time; automatic detection of
declining categories (period-over-period comparison).

### Store Performance
Revenue/profit/orders/customers per store, revenue-per-sqft efficiency,
automatic flagging of underperforming stores (below 50% of median
revenue).

### Inventory Analytics
Low stock alerts (at/below reorder level), dead stock detection (high
stock + near-zero recent sales), inventory turnover ratio by category.

### Sales Forecasting
Three forecasting approaches, evaluated head-to-head on a 30-day
holdout with MAE/RMSE/MAPE:
- Moving average (baseline)
- Linear regression with day-of-week + month seasonality features
- ARIMA(5,1,1)

The best-performing model (by MAPE) is used to generate the forward
30-day forecast shown on the dashboard, with an 80% confidence band.

### Market Basket Analysis
Apriori algorithm (via `mlxtend`) over order line items, producing
association rules ranked by lift. Tuned specifically for this catalog
size — see the comments in `app/recommendation/market_basket.py` for
why `min_support` needed to be much lower than the "textbook default."

---

## Dataset

Real POS data isn't publicly available at the fidelity this project
needed, so `datasets/generate_data.py` builds a synthetic dataset with
intentional business patterns baked in (not just random noise):

| Pattern | What's simulated |
|---|---|
| Seasonality | Diwali-season revenue spike (Oct/Nov), summer lull (Apr/May), weekend order bump |
| Customer tiers | 5 tiers (premium → dormant) driving order frequency, basket size, and RFM spread |
| Store performance gap | 3 of 12 stores deliberately underpowered (smaller footprint, less staff, lower foot traffic weighting) so store analytics has something real to flag |
| Product bundles | Hardcoded co-purchase tendencies (e.g. laptop → mouse/bag/cooling stand) so market basket analysis finds genuine lift, not coincidence |
| Returns | ~4.5% return rate applied at the order level |
| Category margins | Groceries run thin (8-12%), electronics accessories run fat (35%), so profit KPIs actually vary by category |

Regenerate the dataset any time with:
```bash
python datasets/generate_data.py
```

---

## Installation

```bash
# 1. clone and enter the project
git clone <this-repo>
cd retail-bi-platform

# 2. create a virtual environment
python3 -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate

# 3. install dependencies
pip install -r requirements.txt

# 4. generate the synthetic dataset (creates datasets/*.csv)
python datasets/generate_data.py

# 5. load it into the database (creates database/retail_bi.db)
python database/load_data.py --reset

# 6. create a login user
python -c "
from app import create_app
from app.extensions import db
from app.models import User
app = create_app()
with app.app_context():
    u = User(username='admin', email='admin@retailiq.local', role='admin')
    u.set_password('admin123')
    db.session.add(u); db.session.commit()
    print('created admin/admin123')
"

# 7. run the pre-computation pipelines (these populate segments,
#    forecasts, and market basket rules -- the dashboard just reads
#    from these, it doesn't retrain on every page load)
python -m app.machine_learning.segmentation
python -m app.forecasting.sales_forecast
python -m app.recommendation.market_basket

# 8. run the app
python run.py
```

Then open `http://localhost:5000` and log in with `admin` / `admin123`.

---

## Database

Development uses SQLite (`database/retail_bi.db`) for zero-setup local
running. The schema is intentionally kept portable:

- No SQLite-specific column types
- All FKs and relationships defined through SQLAlchemy, not raw SQL
- Migrating to Postgres/MySQL is a one-line change in `config.py`:

```python
SQLALCHEMY_DATABASE_URI = "postgresql://user:pass@localhost/retail_bi"
```

### Core tables
`stores`, `categories`, `products`, `customers`, `orders`, `order_items`,
`inventory`, `segments`, `forecasts`, `recommendations`, `users`

All monetary aggregation is done through pandas + raw SQL (via
`pd.read_sql`) rather than chained ORM queries — for reporting-style
GROUP BY / JOIN queries this is both faster to write correctly and
easier to sanity-check by reading the SQL directly.

---

## Machine learning models

| Task | Approach | Where |
|---|---|---|
| Customer segmentation | K-Means (scikit-learn), StandardScaler-normalized RFM features | `app/machine_learning/segmentation.py` |
| Sales forecasting | Moving average, Linear Regression (w/ seasonal dummies), ARIMA(5,1,1) | `app/forecasting/sales_forecast.py` |
| Market basket / recommendations | Apriori + association rule mining (mlxtend) | `app/recommendation/market_basket.py` |

All three are designed to be re-run periodically as a batch job (cron,
Airflow, whatever) rather than on every page load — the dashboard just
reads the latest persisted results from the database. This is a
deliberate simplification versus "real-time ML," but it's also how most
retail BI tools actually work in practice: segments and forecasts don't
need to update every time someone opens the dashboard.

---

## Analytics modules (SQL + pandas)

Business KPIs, RFM analysis, product/category performance, store
performance, and inventory health checks all live in `app/analytics/`.
These are plain functions that take a SQLAlchemy engine and return
either a dict (single KPI set) or a list of dicts (tabular data ready
for a template or JSON response) — no ORM query chaining, just SQL you
can read top to bottom.

---

## Notebooks

`notebooks/01_exploratory_data_analysis.ipynb` — missing value checks,
outlier analysis on order values, seasonality confirmation, category
revenue mix, customer order frequency distribution, and basket
size/order value correlation. This is the "does the data actually make
sense before I build dashboards on it" pass that happened before any
of the analytics modules were written.

---

## Known limitations / things I'd do differently with more time

- No Celery/background job queue — the ML pipelines are run manually via
  CLI (`python -m app.machine_learning.segmentation` etc.) rather than on
  a schedule. Fine for a portfolio project, would need a proper task
  queue in production.
- ARIMA order (5,1,1) was picked via quick manual comparison, not a full
  grid search over (p,d,q). Worth revisiting with `pmdarima.auto_arima`
  if this were a real production forecasting system.
- Prophet was intentionally left out (see comment in
  `sales_forecast.py`) to avoid a heavy dependency for what ARIMA +
  regression already cover in the "compare multiple approaches"
  requirement.
- CLV is historical (sum of past spend), not predictive. A proper
  predictive CLV would need churn probability modeling on top of this.
- No multi-tenant/row-level security — all logged-in users see the same
  data regardless of role. Role field exists on the User model but isn't
  enforced anywhere yet.

---

## Tech stack

**Backend:** Flask, Flask-SQLAlchemy, Flask-Login, Flask-Migrate
**Database:** SQLite (dev), portable to PostgreSQL/MySQL
**Data science:** pandas, NumPy, scikit-learn, statsmodels, mlxtend, SciPy
**Frontend:** Bootstrap 5, Chart.js, vanilla JS (no build step)
**Fonts:** IBM Plex Sans (UI), IBM Plex Mono (numeric data)
