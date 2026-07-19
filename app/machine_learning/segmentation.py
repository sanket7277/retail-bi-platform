"""
segmentation.py

K-Means clustering on RFM features to group customers into business-
friendly segments (Premium / Regular / Discount Lovers / Inactive / etc).

Flow:
    1. Pull RFM features from customer_analytics.compute_rfm()
    2. Scale features (K-Means is distance-based, unscaled monetary
       values would completely dominate the distance metric otherwise)
    3. Run K-Means across a range of k values, track inertia (elbow) and
       silhouette score, pick the best k automatically
    4. Fit final model at chosen k, map cluster centers to human labels
    5. Persist model + scaler to disk so we don't need to retrain on
       every dashboard page load. Recommend re-running this monthly.

This can be run standalone: `python -m app.machine_learning.segmentation`
"""

import os
import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score

from app.analytics.customer_analytics import compute_rfm

ARTIFACT_DIR = os.path.join(os.path.dirname(__file__), "artifacts")
MODEL_PATH = os.path.join(ARTIFACT_DIR, "kmeans_segmentation.pkl")
SCALER_PATH = os.path.join(ARTIFACT_DIR, "rfm_scaler.pkl")


def find_optimal_k(features_scaled, k_range=range(2, 9)):
    """
    Runs K-Means for each k in k_range, returns inertia + silhouette
    scores for each so we can eyeball the elbow plot, plus picks a
    recommended k.

    Honest note on how this picks k: pure silhouette-maximization on
    this kind of RFM data almost always wants to collapse to k=2 or 3,
    because there's usually one dominant split (frequent/high-spend vs
    everyone else) that dwarfs finer distinctions. That's mathematically
    correct but not that useful for a business team that wants to run
    different campaigns for, say, "at risk" vs "dormant" vs "discount
    shoppers" separately. So instead of taking argmax(silhouette)
    blindly, this looks for the smallest k whose silhouette score is
    still within a small tolerance of the best score achieved anywhere
    in the range -- i.e. "give me the most granular segmentation that
    doesn't meaningfully sacrifice cluster quality." This is a fairly
    standard practical compromise, not a novel technique.
    """
    inertias = []
    silhouettes = []

    for k in k_range:
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = km.fit_predict(features_scaled)
        inertias.append(km.inertia_)
        sil = silhouette_score(features_scaled, labels) if k > 1 else 0
        silhouettes.append(sil)

    k_list = list(k_range)
    best_score = max(silhouettes)
    tolerance = 0.05  # accept up to 5% relative drop in silhouette for a more granular k

    # smallest k that's within tolerance of the best score, but require
    # at least k=4 if the data supports it (>=0.35 silhouette is still a
    # reasonably well-separated clustering) so segments map to something
    # actionable for a marketing team
    candidates = [k for k, s in zip(k_list, silhouettes) if s >= best_score * (1 - tolerance)]
    recommended_k = max(candidates) if len(candidates) > 1 else k_list[int(np.argmax(silhouettes))]

    # don't recommend something silly if even k=4 tanks quality badly
    k4_index = k_list.index(4) if 4 in k_list else None
    if k4_index is not None and silhouettes[k4_index] < 0.35:
        recommended_k = k_list[int(np.argmax(silhouettes))]
    elif k4_index is not None:
        recommended_k = max(recommended_k, 4)

    return {
        "k_values": k_list,
        "inertias": inertias,
        "silhouette_scores": silhouettes,
        "recommended_k": recommended_k,
    }


def _label_clusters(cluster_summary):
    """
    Takes the per-cluster mean RFM values and assigns a human-readable
    business label based on relative recency/frequency/monetary values.
    This is rule-based on top of the cluster centers rather than fixed
    cluster indices, because cluster index order from K-Means isn't
    stable/meaningful (cluster 0 one run might be cluster 3 next run).
    """
    labels = {}

    # normalize each metric's rank across clusters (0 = worst, 1 = best)
    freq_rank = cluster_summary["frequency"].rank(pct=True)
    monetary_rank = cluster_summary["monetary"].rank(pct=True)
    recency_rank = cluster_summary["recency_days"].rank(pct=True, ascending=False)  # lower recency_days = better rank

    combined_score = (freq_rank + monetary_rank + recency_rank) / 3

    for cluster_id in cluster_summary.index:
        score = combined_score[cluster_id]
        freq_r = freq_rank[cluster_id]
        rec_r = recency_rank[cluster_id]
        mon_r = monetary_rank[cluster_id]

        if score >= 0.85:
            labels[cluster_id] = "Premium Customers"
        elif rec_r <= 0.3 and freq_r <= 0.3:
            labels[cluster_id] = "Inactive Customers"
        elif score >= 0.6:
            labels[cluster_id] = "High Value Customers"
        elif mon_r >= 0.6 and freq_r <= 0.4:
            labels[cluster_id] = "High Value - Infrequent"
        elif freq_r >= 0.6 and mon_r <= 0.4:
            labels[cluster_id] = "Discount Lovers"
        elif score >= 0.4:
            labels[cluster_id] = "Regular Customers"
        else:
            labels[cluster_id] = "Low Value Customers"

    return labels


def run_segmentation(engine, k=None, persist=True):
    """
    Main entry point. If k is None, automatically determines optimal k
    via silhouette score. Returns a dict with the fitted results,
    including a customer-level DataFrame with assigned segment labels.
    """
    rfm = compute_rfm(engine)
    if rfm.empty or len(rfm) < 10:
        raise ValueError("Not enough customer order history to run segmentation")

    features = rfm[["recency_days", "frequency", "monetary"]].copy()

    scaler = StandardScaler()
    features_scaled = scaler.fit_transform(features)

    elbow_results = find_optimal_k(features_scaled)
    chosen_k = k or elbow_results["recommended_k"]

    kmeans = KMeans(n_clusters=chosen_k, random_state=42, n_init=10)
    cluster_ids = kmeans.fit_predict(features_scaled)

    rfm = rfm.copy()
    rfm["cluster_id"] = cluster_ids

    cluster_summary = rfm.groupby("cluster_id")[["recency_days", "frequency", "monetary"]].mean()
    cluster_label_map = _label_clusters(cluster_summary)
    rfm["segment_label"] = rfm["cluster_id"].map(cluster_label_map)

    if persist:
        os.makedirs(ARTIFACT_DIR, exist_ok=True)
        joblib.dump(kmeans, MODEL_PATH)
        joblib.dump(scaler, SCALER_PATH)

    return {
        "customer_segments": rfm,  # customer_id, recency_days, frequency, monetary, cluster_id, segment_label, ...
        "cluster_summary": cluster_summary.assign(
            segment_label=[cluster_label_map[c] for c in cluster_summary.index]
        ),
        "elbow_results": elbow_results,
        "chosen_k": chosen_k,
    }


def persist_segments_to_db(db_session, segmentation_result, run_date=None):
    """
    Writes the segmentation output into the customers.current_segment
    column (fast lookup cache) and appends full history rows to the
    segments table. Import models lazily here to dodge circular imports
    with app/__init__.py.
    """
    from datetime import date as date_cls
    from app.models import Customer, Segment

    run_date = run_date or date_cls.today()
    df = segmentation_result["customer_segments"]

    for row in df.itertuples():
        # update the fast-lookup column
        customer = db_session.get(Customer, row.customer_id)
        if customer:
            customer.current_segment = row.segment_label

        db_session.add(Segment(
            customer_id=row.customer_id,
            segment_label=row.segment_label,
            recency_score=int(row.r_score) if hasattr(row, "r_score") else None,
            frequency_score=int(row.f_score) if hasattr(row, "f_score") else None,
            monetary_score=int(row.m_score) if hasattr(row, "m_score") else None,
            cluster_id=int(row.cluster_id),
            run_date=run_date,
        ))

    db_session.commit()


if __name__ == "__main__":
    # standalone run: `python -m app.machine_learning.segmentation`
    import sys
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
    from app import create_app
    from app.extensions import db

    app = create_app()
    with app.app_context():
        result = run_segmentation(db.engine)
        print(f"Chosen k = {result['chosen_k']}")
        print(result["cluster_summary"])
        persist_segments_to_db(db.session, result)
        print("Segments written to database.")
