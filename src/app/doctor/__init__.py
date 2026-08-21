# app/doctor/__init__.py
from flask import Blueprint

# Blueprint for all doctor-only pages
doctor_bp = Blueprint(
    "doctor",
    __name__,
    template_folder="templates",
    static_folder="static",
)

# keep at bottom to avoid circular import
from . import routes  # noqa: E402
