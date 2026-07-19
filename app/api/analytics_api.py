from flask import Blueprint, jsonify
from flask_login import login_required

from app.extensions import db
from app.analytics.product_analytics import get_category_performance, get_category_monthly_trend
from app.analytics.store_analytics import get_store_performance

analytics_api_bp = Blueprint("analytics_api", __name__)


@analytics_api_bp.route("/category-performance")
@login_required
def category_performance():
    data = get_category_performance(db.engine)
    return jsonify(data)


@analytics_api_bp.route("/category-trend")
@login_required
def category_trend():
    data = get_category_monthly_trend(db.engine)
    return jsonify(data)


@analytics_api_bp.route("/store-performance")
@login_required
def store_performance():
    data = get_store_performance(db.engine)
    return jsonify(data)
