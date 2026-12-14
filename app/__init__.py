import os
from flask import Flask, render_template
from config import Config
from app.extensions import db, login_manager, csrf
from app.models import User

AI_DISCLAIMER_TEXT = (
    "Decision-Support Notice: AI predictions are advisory indicators based strictly on "
    "pre-examination data (previous exam marks, internal assessments, assignment scores, "
    "and attendance percentage). They do NOT automatically determine final grades, "
    "examination eligibility, or disciplinary actions. Faculty must manually review "
    "flagged students and independently decide whether any academic support is needed."
)


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    os.makedirs(os.path.dirname(app.config["MODEL_PATH"]), exist_ok=True)
    os.makedirs(os.path.dirname(app.config["DATA_PATH"]), exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please sign in to access this page."
    login_manager.login_message_category = "warning"

    @login_manager.user_loader
    def load_user(user_id):
        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None

    from app.auth import auth_bp
    from app.students import students_bp
    from app.attendance import attendance_bp
    from app.assessments import assessments_bp
    from app.reports import reports_bp
    from app.ml import ml_bp
    from app.dashboard import dashboard_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(students_bp)
    app.register_blueprint(attendance_bp)
    app.register_blueprint(assessments_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(ml_bp)
    app.register_blueprint(dashboard_bp)

    @app.context_processor
    def inject_globals():
        return {"ai_disclaimer": AI_DISCLAIMER_TEXT}

    register_error_handlers(app)
    register_cli_commands(app)

    return app


def register_error_handlers(app):
    @app.errorhandler(400)
    def bad_request(error):
        return render_template("errors/400.html"), 400

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def page_not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_server_error(error):
        db.session.rollback()
        return render_template("errors/500.html"), 500


def register_cli_commands(app):
    @app.cli.command("init-db")
    def init_db_command():
        """Create all database tables."""
        db.create_all()
        print("Database initialized successfully.")