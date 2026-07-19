from flask import Blueprint, render_template
from flask_login import login_required

from app.models import Recommendation

recommendation_bp = Blueprint("recommendation", __name__)


@recommendation_bp.route("/")
@login_required
def index():
    """
    Reads mined association rules from the DB (populated by running
    `python -m app.recommendation.market_basket`). Shows the top rules
    by lift for the "frequently bought together" report.
    """
    rules = (
        Recommendation.query.order_by(Recommendation.lift.desc()).limit(40).all()
    )

    rule_data = [
        {
            "antecedent": r.antecedent_product.product_name if r.antecedent_product else "?",
            "consequent": r.consequent_product.product_name if r.consequent_product else "?",
            "support": round(r.support, 4) if r.support else 0,
            "confidence": round(r.confidence, 4) if r.confidence else 0,
            "lift": round(r.lift, 2) if r.lift else 0,
        }
        for r in rules
    ]

    return render_template("recommendations/index.html", rules=rule_data, has_rules=len(rule_data) > 0)
