# app/doctor/routes.py
from datetime import date, datetime, time as time_cls, timedelta

from flask import (
    render_template, redirect, url_for, flash,
    abort, request, jsonify
)
from flask_login import login_required, current_user
from sqlalchemy import and_
from sqlalchemy.orm import joinedload

from . import doctor_bp
from ..extensions import db
from ..models import Booking, EmotionLog


# ─────────────────────────────────────────────────────────────────────────────
#  ACCESS–CONTROL
# ─────────────────────────────────────────────────────────────────────────────
@doctor_bp.before_request
@login_required
def require_doctor_role() -> None:
    """
    Every doctor route requires an authenticated user whose role == 'doctor'.
    An unauthorised role gets a 403.
    """
    if current_user.role != "doctor":
        abort(403)


# ─────────────────────────────────────────────────────────────────────────────
#  ROUTES
# ─────────────────────────────────────────────────────────────────────────────
@doctor_bp.route("/")
def landing() -> str:
    """
    Simple convenience redirect so `/doctor/` lands on the dashboard.
    """
    return redirect(url_for("doctor.dashboard"))


@doctor_bp.route("/dashboard")
def dashboard() -> str:
    """List *today’s* bookings for the logged-in doctor."""
    today  = date.today()
    start  = datetime.combine(today, time_cls.min)
    end    = start + timedelta(days=1)

    bookings = (
        Booking.query.options(joinedload(Booking.user))      # eager-load patient
        .filter_by(doctor_id=current_user.id)
        .filter(and_(Booking.start_at >= start,
                     Booking.start_at <  end))
        .order_by(Booking.start_at)
        .all()
    )

    return render_template("doctor/dashboard.html", bookings=bookings)


@doctor_bp.route("/booking/<int:booking_id>/confirm", methods=["POST"])
def confirm_booking(booking_id: int):
    """
    Doctor confirms that the patient actually came.

    • sets Booking.confirmed = True
    • marks the patient’s most recent EmotionLog as treated = True
    """
    booking = (
        Booking.query.filter_by(id=booking_id, doctor_id=current_user.id)
        .with_for_update()
        .first_or_404()
    )

    # already confirmed ────────────────────────────────────────────────────
    if booking.confirmed:
        msg = "Booking already confirmed."
        if request.accept_mimetypes.accept_json and not request.accept_mimetypes.accept_html:
            return jsonify({"status": "error", "message": msg}), 400
        flash(msg, "info")
        return redirect(url_for("doctor.dashboard"))

    # set flags / commit ───────────────────────────────────────────────────
    booking.confirmed = True

    latest_log = (
        EmotionLog.query
        .filter_by(user_id=booking.user_id)
        .order_by(EmotionLog.timestamp.desc())
        .first()
    )
    if latest_log:
        latest_log.treated = True

    db.session.commit()

    # JSON vs HTML response ────────────────────────────────────────────────
    if request.accept_mimetypes.accept_json and not request.accept_mimetypes.accept_html:
        return jsonify({"status": "ok"})

    flash("Booking confirmed and treatment recorded.", "success")
    return redirect(url_for("doctor.dashboard"))
