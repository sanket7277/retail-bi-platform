"""
misc.py

A few smaller models that didn't really need their own file each --
Inventory, Forecast (ML output), Recommendation (basket analysis output),
and the User model for login. Might split these out later if they grow.
"""

from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db


def _utcnow():
    return datetime.now(timezone.utc)


class Inventory(db.Model):
    __tablename__ = "inventory"

    inventory_id = db.Column(db.Integer, primary_key=True)
    store_id = db.Column(db.Integer, db.ForeignKey("stores.store_id"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.product_id"), nullable=False, index=True)
    stock_quantity = db.Column(db.Integer, nullable=False)
    reorder_level = db.Column(db.Integer, nullable=False)
    last_restocked = db.Column(db.Date)

    store = db.relationship("Store", back_populates="inventory_items")
    product = db.relationship("Product", back_populates="inventory_rows")

    @property
    def is_low_stock(self):
        return self.stock_quantity <= self.reorder_level

    def __repr__(self):
        return f"<Inventory store={self.store_id} product={self.product_id} qty={self.stock_quantity}>"


class Forecast(db.Model):
    """Stores output from the forecasting models so the dashboard doesn't
    have to re-run ARIMA/regression on every single page load. We re-run
    forecasting_pipeline.py on a schedule (or manually) and this table
    just holds the latest predictions."""
    __tablename__ = "forecasts"

    forecast_id = db.Column(db.Integer, primary_key=True)
    forecast_date = db.Column(db.Date, nullable=False, index=True)
    granularity = db.Column(db.String(20))  # daily / weekly / monthly
    model_name = db.Column(db.String(50))   # e.g. 'linear_regression', 'arima', 'moving_average'
    predicted_revenue = db.Column(db.Float)
    lower_bound = db.Column(db.Float)
    upper_bound = db.Column(db.Float)
    generated_on = db.Column(db.DateTime, default=_utcnow)

    def __repr__(self):
        return f"<Forecast {self.forecast_date} model={self.model_name} pred={self.predicted_revenue}>"


class Recommendation(db.Model):
    """Output of the Apriori / association rule mining job. One row per
    rule: antecedent -> consequent, with support/confidence/lift."""
    __tablename__ = "recommendations"

    recommendation_id = db.Column(db.Integer, primary_key=True)
    antecedent_product_id = db.Column(db.Integer, db.ForeignKey("products.product_id"), nullable=False)
    consequent_product_id = db.Column(db.Integer, db.ForeignKey("products.product_id"), nullable=False)
    support = db.Column(db.Float)
    confidence = db.Column(db.Float)
    lift = db.Column(db.Float)
    generated_on = db.Column(db.DateTime, default=_utcnow)

    antecedent_product = db.relationship("Product", foreign_keys=[antecedent_product_id])
    consequent_product = db.relationship("Product", foreign_keys=[consequent_product_id])

    def __repr__(self):
        return f"<Rule {self.antecedent_product_id} -> {self.consequent_product_id} lift={self.lift}>"


class User(UserMixin, db.Model):
    """Login for the dashboard itself (not a retail customer -- this is
    for the analysts/managers using the BI tool)."""
    __tablename__ = "users"

    user_id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), default="analyst")  # admin / analyst / store_manager / sales_manager
    created_on = db.Column(db.DateTime, default=_utcnow)

    def set_password(self, raw_password):
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password_hash, raw_password)

    def get_id(self):
        # flask-login wants a string
        return str(self.user_id)

    def __repr__(self):
        return f"<User {self.username} ({self.role})>"
