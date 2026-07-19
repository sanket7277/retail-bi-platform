from flask import Blueprint, render_template, request
from flask_login import login_required

from app.extensions import db
from app.analytics.product_analytics import (
    get_top_products, get_worst_products, get_category_performance,
    get_category_monthly_trend, detect_declining_categories
)

product_bp = Blueprint("product", __name__)


@product_bp.route("/")
@login_required
def index():
    engine = db.engine
    sort_by = request.args.get("sort", "revenue")

    top_products = get_top_products(engine, limit=20, by=sort_by)
    worst_products = get_worst_products(engine, limit=10)
    category_performance = get_category_performance(engine)
    category_trend = get_category_monthly_trend(engine)
    declining = detect_declining_categories(engine)

    return render_template(
        "products/index.html",
        top_products=top_products,
        worst_products=worst_products,
        category_performance=category_performance,
        category_trend=category_trend,
        declining_categories=declining,
        sort_by=sort_by,
    )
