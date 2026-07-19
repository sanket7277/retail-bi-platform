from flask import Blueprint, render_template, jsonify
from flask_login import login_required

from app.extensions import db
from app.analytics.customer_analytics import (
    compute_rfm, get_customer_lifetime_value, get_segment_summary, get_city_wise_customers
)

customer_bp = Blueprint("customer", __name__)


@customer_bp.route("/")
@login_required
def index():
    engine = db.engine

    rfm = compute_rfm(engine)
    segment_summary = get_segment_summary(engine)
    city_data = get_city_wise_customers(engine, limit=12)

    rfm_segment_counts = rfm["rfm_segment"].value_counts().to_dict() if not rfm.empty else {}

    clv_df = get_customer_lifetime_value(engine)
    top_clv_customers = clv_df.head(15).to_dict(orient="records") if not clv_df.empty else []

    return render_template(
        "customers/index.html",
        segment_summary=segment_summary,
        rfm_segment_counts=rfm_segment_counts,
        city_data=city_data,
        top_clv_customers=top_clv_customers,
        total_customers=len(rfm),
    )


@customer_bp.route("/segmentation")
@login_required
def segmentation_view():
    """Shows the K-Means clustering results -- elbow chart, cluster
    scatter, and business labels. Reads from whatever was last persisted
    by running `python -m app.machine_learning.segmentation`."""
    from app.models import Customer, Segment
    from sqlalchemy import func

    segment_counts = (
        db.session.query(Customer.current_segment, func.count(Customer.customer_id))
        .filter(Customer.current_segment.isnot(None))
        .group_by(Customer.current_segment)
        .all()
    )

    has_run = len(segment_counts) > 0

    # pull a scatter sample (frequency vs monetary, colored by segment) --
    # capped at 400 points so the chart doesn't choke on 2500+ dots.
    # Converting to plain tuples since raw SQLAlchemy Row objects aren't
    # JSON serializable through Jinja's |tojson filter.
    scatter_query = (
        db.session.query(Segment.frequency_score, Segment.monetary_score, Segment.segment_label)
        .filter(Segment.segment_label.isnot(None))
        .limit(400)
        .all()
    )
    scatter_rows = [list(row) for row in scatter_query]

    return render_template(
        "customers/segmentation.html",
        segment_counts=segment_counts,
        has_run=has_run,
        scatter_rows=scatter_rows,
    )
