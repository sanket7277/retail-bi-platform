"""
app/__init__.py

Application factory pattern. Kept it simple -- register extensions,
register blueprints, done. Didn't bother with a full "environment"
system (dev/staging/prod configs) since this is a single-environment
portfolio project, but the Config class is separated out so that's an
easy add later if needed.
"""

from flask import Flask
from config import Config
from app.extensions import db, login_manager, migrate


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)

    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "info"

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # --- register blueprints ---
    from app.routes.dashboard_routes import dashboard_bp
    from app.routes.auth_routes import auth_bp
    from app.routes.customer_routes import customer_bp
    from app.routes.product_routes import product_bp
    from app.routes.store_routes import store_bp
    from app.routes.forecast_routes import forecast_bp
    from app.routes.recommendation_routes import recommendation_bp

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(customer_bp, url_prefix="/customers")
    app.register_blueprint(product_bp, url_prefix="/products")
    app.register_blueprint(store_bp, url_prefix="/stores")
    app.register_blueprint(forecast_bp, url_prefix="/forecast")
    app.register_blueprint(recommendation_bp, url_prefix="/recommendations")

    from app.api.sales_api import sales_api_bp
    from app.api.customer_api import customer_api_bp
    from app.api.analytics_api import analytics_api_bp

    app.register_blueprint(sales_api_bp, url_prefix="/api/sales")
    app.register_blueprint(customer_api_bp, url_prefix="/api/customers")
    app.register_blueprint(analytics_api_bp, url_prefix="/api/analytics")

    # a couple of small filters used in templates
    from app.utils.formatters import register_template_filters
    register_template_filters(app)

    # Create database tables if they don't exist
    with app.app_context():
        db.create_all()

    return app
