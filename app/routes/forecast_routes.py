from flask import Blueprint, render_template
from flask_login import login_required

from app.extensions import db
from app.models import Forecast

forecast_bp = Blueprint("forecast", __name__)


@forecast_bp.route("/")
@login_required
def index():
    """
    Reads whatever forecast is currently persisted in the DB (populated
    by running `python -m app.forecasting.sales_forecast`). Doesn't
    retrain on every page load -- that'd make the dashboard sluggish
    for no real benefit, forecasts don't need to update that often.
    """
    forecasts = (
        Forecast.query.filter_by(granularity="daily")
        .order_by(Forecast.forecast_date.asc())
        .all()
    )

    has_forecast = len(forecasts) > 0
    model_used = forecasts[0].model_name if has_forecast else None

    forecast_data = [
        {
            "date": f.forecast_date.strftime("%Y-%m-%d"),
            "predicted_revenue": f.predicted_revenue,
            "lower_bound": f.lower_bound,
            "upper_bound": f.upper_bound,
        }
        for f in forecasts
    ]

    return render_template(
        "forecast/index.html",
        forecast_data=forecast_data,
        has_forecast=has_forecast,
        model_used=model_used,
    )
