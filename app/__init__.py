import os

from flask import Flask

from app.config import Config
from app.extensions import db, login_manager


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db_uri = app.config["SQLALCHEMY_DATABASE_URI"]
    if db_uri.startswith("sqlite:///") and db_uri != "sqlite:///:memory:":
        os.makedirs(os.path.dirname(db_uri.replace("sqlite:///", "")), exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)

    from app.models.user import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.employees import employees_bp
    from app.routes.masters import masters_bp
    from app.routes.uploads import uploads_bp
    from app.routes.calculation import calculation_bp
    from app.routes.exceptions import exceptions_bp
    from app.routes.reports import reports_bp
    from app.routes.users import users_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(employees_bp)
    app.register_blueprint(masters_bp)
    app.register_blueprint(uploads_bp)
    app.register_blueprint(calculation_bp)
    app.register_blueprint(exceptions_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(users_bp)

    @app.template_filter("aed")
    def aed_filter(value):
        try:
            return f"{float(value):,.2f}"
        except (TypeError, ValueError):
            return value

    return app
