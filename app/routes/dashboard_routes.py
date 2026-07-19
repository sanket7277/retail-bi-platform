from flask import Blueprint, render_template
from flask_login import login_required

from app.extensions import db
from app.analytics import kpi_service
from app.analytics.product_analytics import get_top_products, detect_declining_categories

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@login_required
def index():
    engine = db.engine

    headline = kpi_service.get_headline_kpis(engine)
    growth = kpi_service.get_revenue_growth(engine)
    repeat_rate = kpi_service.get_repeat_customer_rate(engine)
    inventory_value = kpi_service.get_inventory_value(engine)

    monthly_trend = kpi_service.get_monthly_revenue_trend(engine, months_back=18)
    top_categories = kpi_service.get_top_categories(engine, limit=8)
    top_stores = kpi_service.get_top_stores(engine, limit=6)
    payment_breakdown = kpi_service.get_payment_mode_breakdown(engine)
    top_products = get_top_products(engine, limit=8)
    declining = detect_declining_categories(engine)

    return render_template(
        "dashboard/index.html",
        headline=headline,
        growth=growth,
        repeat_rate=repeat_rate,
        inventory_value=inventory_value,
        monthly_trend=monthly_trend,
        top_categories=top_categories,
        top_stores=top_stores,
        payment_breakdown=payment_breakdown,
        top_products=top_products,
        declining_categories=declining,
    )
