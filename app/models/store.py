from app.extensions import db


class Store(db.Model):
    """
    A physical retail outlet. Nothing fancy here, just the basic stuff
    we'd need to slice sales/profit by location and compare store
    performance later in store_analytics.py
    """
    __tablename__ = "stores"

    store_id = db.Column(db.Integer, primary_key=True)
    store_name = db.Column(db.String(150), nullable=False)
    city = db.Column(db.String(100), nullable=False, index=True)
    state = db.Column(db.String(100), nullable=False)
    store_type = db.Column(db.String(50))
    square_footage = db.Column(db.Integer)
    opened_on = db.Column(db.Date)
    staff_count = db.Column(db.Integer)
    is_flagship = db.Column(db.Boolean, default=False)

    orders = db.relationship("Order", back_populates="store", lazy="dynamic")
    inventory_items = db.relationship("Inventory", back_populates="store", lazy="dynamic")

    def __repr__(self):
        return f"<Store {self.store_id} - {self.store_name}>"


class Category(db.Model):
    """Product category. Kept the avg_margin_pct here as a convenience
    field even though technically margin should be derived from
    cost_price/selling_price per product -- keeping it at category level
    too makes some of the KPI queries a lot simpler to write."""
    __tablename__ = "categories"

    category_id = db.Column(db.Integer, primary_key=True)
    category_name = db.Column(db.String(100), nullable=False, unique=True)
    avg_margin_pct = db.Column(db.Float)

    products = db.relationship("Product", back_populates="category", lazy="dynamic")

    def __repr__(self):
        return f"<Category {self.category_name}>"
