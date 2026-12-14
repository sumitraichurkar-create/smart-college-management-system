from flask import Blueprint

ml_bp = Blueprint("ml", __name__, url_prefix="/ml")

from app.ml import routes  # noqa: E402, F401