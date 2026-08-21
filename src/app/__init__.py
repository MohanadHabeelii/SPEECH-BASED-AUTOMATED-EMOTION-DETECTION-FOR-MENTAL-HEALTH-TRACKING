# app/__init__.py
import os
from flask import Flask

from .config     import Config
from .extensions import db, migrate, login_manager, mail, csrf   # ← import csrf

# blueprints
from .auth.routes   import auth_bp
from .admin.routes  import admin_bp
from .user.routes   import user_bp
from .doctor        import doctor_bp


def create_app(config_class: type = Config) -> Flask:
    """Flask application factory."""
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    # ensure the instance folder exists
    os.makedirs(app.instance_path, exist_ok=True)

    # ── initialise extensions ─────────────────────────────────────────────
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    mail.init_app(app)
    csrf.init_app(app)            # ← NEW (provides {{ csrf_token() }})

    # Flask-Login defaults
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "warning"

    # ── register blueprints ───────────────────────────────────────────────
    app.register_blueprint(auth_bp,   url_prefix="/auth")
    app.register_blueprint(admin_bp,  url_prefix="/admin")
    app.register_blueprint(doctor_bp, url_prefix="/doctor")
    app.register_blueprint(user_bp)   # “/”, “/home”, etc.

    return app
