"""
config.py

Basic config class. Only one environment for now (dev) since this is a
portfolio project, but structured it so adding ProductionConfig later
(swap SQLite -> Postgres connection string) is a one-line change.
"""

import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-this-before-deploying")

    # NOTE: for production this connection string just gets swapped to a
    # postgres:// URL, everything else (models, queries) stays the same
    # since we've kept the schema portable (no SQLite-specific types used).
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'database', 'retail_bi.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # where the trained model pickles live
    MODEL_ARTIFACT_DIR = os.path.join(BASE_DIR, "app", "machine_learning", "artifacts")
