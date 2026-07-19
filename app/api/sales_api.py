"""
sales_api.py

JSON endpoints for sales data -- mainly used by the AJAX chart refreshes
on the dashboard, but exposed generally enough that they could be
consumed by an external tool (Power BI, a mobile app, whatever) too.
"""

from flask import Blueprint, jsonify, request
from flask_login import login_required

from app.extensions import db
from app.analytics import kpi_service

sales_api_bp = Blueprint("sales_api", __name__)


@sales_api_bp.route("/monthly-trend")
@login_required
def monthly_trend():
    months_back = request.args.get("months", default=18, type=int)
    data = kpi_service.get_monthly_revenue_trend(db.engine, months_back=months_back)
    return jsonify(data)


@sales_api_bp.route("/daily-trend")
@login_required
def daily_trend():
    days_back = request.args.get("days", default=90, type=int)
    data = kpi_service.get_daily_orders_trend(db.engine, days_back=days_back)
    return jsonify(data)


@sales_api_bp.route("/payment-breakdown")
@login_required
def payment_breakdown():
    data = kpi_service.get_payment_mode_breakdown(db.engine)
    return jsonify(data)


@sales_api_bp.route("/top-stores")
@login_required
def top_stores():
    limit = request.args.get("limit", default=10, type=int)
    data = kpi_service.get_top_stores(db.engine, limit=limit)
    return jsonify(data)
