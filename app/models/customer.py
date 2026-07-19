from app.extensions import db


class Customer(db.Model):
    __tablename__ = "customers"

    customer_id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True)
    phone = db.Column(db.String(20))
    city = db.Column(db.String(100), index=True)
    state = db.Column(db.String(100))
    gender = db.Column(db.String(20))
    age = db.Column(db.Integer)
    signup_date = db.Column(db.Date)

    orders = db.relationship("Order", back_populates="customer", lazy="dynamic")

    # segment gets written by the K-Means job in app/machine_learning/segmentation.py
    # kept separate from Segment table below -- this column is just a fast-lookup
    # cache of "what segment is this customer in right now" so dashboard pages
    # don't need to join against the full segmentation history every time.
    current_segment = db.Column(db.String(50), index=True)

    def __repr__(self):
        return f"<Customer {self.customer_id} - {self.full_name}>"


class Segment(db.Model):
    """
    Historical record of segmentation runs. Every time we re-run K-Means
    (say, monthly) we snapshot the assignment here instead of overwriting,
    so we can look back and see how segments have shifted over time.
    """
    __tablename__ = "segments"

    segment_id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.customer_id"), nullable=False, index=True)
    segment_label = db.Column(db.String(50), nullable=False)
    recency_score = db.Column(db.Integer)
    frequency_score = db.Column(db.Integer)
    monetary_score = db.Column(db.Integer)
    cluster_id = db.Column(db.Integer)
    run_date = db.Column(db.Date, nullable=False)

    def __repr__(self):
        return f"<Segment cust={self.customer_id} label={self.segment_label}>"
