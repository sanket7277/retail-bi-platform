from flask import Blueprint, jsonify
from flask_login import login_required

from app.extensions import db
from app.analytics.customer_analytics import compute_rfm, get_segment_summary

customer_api_bp = Blueprint("customer_api", __name__)


@customer_api_bp.route("/rfm-summary")
@login_required
def rfm_summary():
    rfm = compute_rfm(db.engine)
    if rfm.empty:
        return jsonify([])
    counts = rfm["rfm_segment"].value_counts().to_dict()
    return jsonify(counts)


@customer_api_bp.route("/segments")
@login_required
def segments():
    data = get_segment_summary(db.engine)
    return jsonify(data)


@customer_api_bp.route("/run-segmentation", methods=["POST"])
@login_required
def run_segmentation_job():
    """
    Kicks off the K-Means segmentation job synchronously and returns the
    elbow/silhouette curve plus chosen k. In a bigger production system
    this would go on a background worker queue (Celery/RQ) since it can
    take a few seconds -- fine to run inline here given the dataset size.
    """
    from app.machine_learning.segmentation import run_segmentation, persist_segments_to_db

    try:
        result = run_segmentation(db.engine)
        persist_segments_to_db(db.session, result)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    return jsonify({
        "chosen_k": result["chosen_k"],
        "elbow_results": result["elbow_results"],
        "cluster_summary": result["cluster_summary"].reset_index().to_dict(orient="records"),
    })
