from flask import Blueprint, render_template
from flask_login import login_required

from app.extensions import db
from app.analytics.store_analytics import (
    get_store_performance, get_low_stock_items, get_dead_stock, get_inventory_turnover
)

store_bp = Blueprint("store", __name__)


@store_bp.route("/")
@login_required
def index():
    engine = db.engine
    stores = get_store_performance(engine)

    return render_template("stores/index.html", stores=stores)


@store_bp.route("/inventory")
@login_required
def inventory_view():
    engine = db.engine
    low_stock = get_low_stock_items(engine, limit=30)
    dead_stock = get_dead_stock(engine)
    turnover = get_inventory_turnover(engine)

    return render_template(
        "stores/inventory.html",
        low_stock=low_stock,
        dead_stock=dead_stock,
        turnover=turnover,
    )
