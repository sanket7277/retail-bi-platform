from app.extensions import db


class Order(db.Model):
    __tablename__ = "orders"

    order_id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.customer_id"), nullable=False, index=True)
    store_id = db.Column(db.Integer, db.ForeignKey("stores.store_id"), nullable=False, index=True)
    order_date = db.Column(db.Date, nullable=False, index=True)
    payment_mode = db.Column(db.String(30))
    order_total = db.Column(db.Float, nullable=False)
    order_profit = db.Column(db.Float, nullable=False)
    is_returned = db.Column(db.Boolean, default=False)
    item_count = db.Column(db.Integer)

    customer = db.relationship("Customer", back_populates="orders")
    store = db.relationship("Store", back_populates="orders")
    items = db.relationship("OrderItem", back_populates="order", lazy="dynamic", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Order {self.order_id} cust={self.customer_id} total={self.order_total}>"


class OrderItem(db.Model):
    """Line items within an order. This is the table market_basket.py
    reads from to build the transaction x product matrix for Apriori."""
    __tablename__ = "order_items"

    order_item_id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.order_id"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.product_id"), nullable=False, index=True)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    line_total = db.Column(db.Float, nullable=False)
    line_cost = db.Column(db.Float, nullable=False)

    order = db.relationship("Order", back_populates="items")
    product = db.relationship("Product", back_populates="order_items")

    def __repr__(self):
        return f"<OrderItem order={self.order_id} product={self.product_id} qty={self.quantity}>"
