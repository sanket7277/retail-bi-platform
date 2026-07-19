"""
extensions.py

Keeping the Flask extension objects (db, login manager, migrate) here in
their own file instead of inside __init__.py. Learned this the hard way
on a previous project -- if you initialize SQLAlchemy directly inside
create_app() and then try to import `db` from models.py you end up with
circular import hell. This pattern avoids that.
"""

from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate

db = SQLAlchemy()
login_manager = LoginManager()
migrate = Migrate()
