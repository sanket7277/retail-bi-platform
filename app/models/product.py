from app.extensions import db


class Product(db.Model):
    __tablename__ = "products"

    product_id = db.Column(db.Integer, primary_key=True)
    product_name = db.Column(db.String(150), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.category_id"), nullable=False, index=True)
    cost_price = db.Column(db.Float, nullable=False)
    selling_price = db.Column(db.Float, nullable=False)
    brand = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, default=True)

    category = db.relationship("Category", back_populates="products")
    order_items = db.relationship("OrderItem", back_populates="product", lazy="dynamic")
    inventory_rows = db.relationship("Inventory", back_populates="product", lazy="dynamic")

    @property
    def margin_pct(self):
        # guard against div by zero on bad data, better than crashing a report page
        if not self.cost_price:
            return 0
        return round((self.selling_price - self.cost_price) / self.cost_price, 4)

    def __repr__(self):
        return f"<Product {self.product_id} - {self.product_name}>"
