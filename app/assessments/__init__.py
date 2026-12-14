from flask import Blueprint

assessments_bp = Blueprint("assessments", __name__, url_prefix="/assessments")

from app.assessments import routes  # noqa: E402, F401