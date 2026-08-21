# app/admin/routes.py
import io
import csv
from datetime import datetime
from collections import OrderedDict

from flask import (
    render_template, request, flash,
    redirect, url_for, make_response, abort
)
from flask_login import login_required, current_user
from werkzeug.security import generate_password_hash
from sqlalchemy import func, desc, extract

from . import admin_bp
from .forms import UserFilterForm, ResetUserPasswordForm
from ..extensions import db
from ..models import User, EmotionLog


# ──────────────────────────────────────────────────────────────
#  ACCESS CONTROL
# ──────────────────────────────────────────────────────────────
@admin_bp.before_request
@login_required
def require_admin():
    if current_user.role != "admin":
        flash("Access denied.", "danger")
        return redirect(url_for("user.home"))


# ──────────────────────────────────────────────────────────────
#  HELPERS
# ──────────────────────────────────────────────────────────────
EMOTIONS = ["Angry", "Calm", "Happy", "Sad"]


def _emotion_counts(filters):
    """
    Return counts in fixed order [Angry, Calm, Happy, Sad]
    for rows that satisfy *all* filters.
    """
    rows = (
        db.session
        .query(EmotionLog.emotion, func.count(EmotionLog.emotion))
        .filter(*filters)
        .group_by(EmotionLog.emotion)
        .all()
    )
    data = {e: 0 for e in EMOTIONS}
    for emo, cnt in rows:
        data[emo] = cnt
    return [data[e] for e in EMOTIONS]


# ──────────────────────────────────────────────────────────────
#  DASHBOARD
# ──────────────────────────────────────────────────────────────
@admin_bp.route("/")
def dashboard():
    # always use **UTC** so the date math matches the stored timestamps
    now_utc   = datetime.utcnow()
    today     = now_utc.date()
    this_year = now_utc.year
    this_mon  = now_utc.month

    # ---------- DATA FOR PIE-CHARTS ----------
    chart_data_pre = {
        "today": _emotion_counts([
            EmotionLog.treated.is_(False),
            func.date(EmotionLog.timestamp) == today
        ]),
        "month": _emotion_counts([
            EmotionLog.treated.is_(False),
            extract("year",  EmotionLog.timestamp) == this_year,
            extract("month", EmotionLog.timestamp) == this_mon
        ]),
        "year": _emotion_counts([
            EmotionLog.treated.is_(False),
            extract("year", EmotionLog.timestamp) == this_year
        ])
    }

    chart_data_post = {
        "today": _emotion_counts([
            EmotionLog.treated.is_(True),
            func.date(EmotionLog.timestamp) == today
        ]),
        "month": _emotion_counts([
            EmotionLog.treated.is_(True),
            extract("year",  EmotionLog.timestamp) == this_year,
            extract("month", EmotionLog.timestamp) == this_mon
        ]),
        "year": _emotion_counts([
            EmotionLog.treated.is_(True),
            extract("year", EmotionLog.timestamp) == this_year
        ])
    }

    # ---------- SUMMARY CARDS ----------
    total_users        = User.query.count()
    total_before_preds = EmotionLog.query.filter_by(treated=False).count()
    total_after_preds  = EmotionLog.query.filter_by(treated=True).count()
    total_predictions  = total_before_preds + total_after_preds

    most_frequent = (
        db.session.query(
            EmotionLog.emotion,
            func.count(EmotionLog.emotion).label("cnt")
        )
        .group_by(EmotionLog.emotion)
        .order_by(desc("cnt"))
        .first()
    )

    # ---------- RECENT LOGS TABLE ----------
    recent_logs = (
        EmotionLog.query
        .order_by(EmotionLog.timestamp.desc())
        .limit(10)
        .all()
    )

    return render_template(
        "admin/dashboard.html",
        # cards
        total_users=total_users,
        total_predictions=total_predictions,
        total_before_preds=total_before_preds,
        total_after_preds=total_after_preds,
        most_frequent=most_frequent,
        # pies
        chart_labels=EMOTIONS,
        chart_data_pre=chart_data_pre,
        chart_data_post=chart_data_post,
        # table
        recent_logs=recent_logs,
    )


# ──────────────────────────────────────────────────────────────
#  USER MANAGEMENT (unchanged)
# ──────────────────────────────────────────────────────────────
@admin_bp.route("/users", methods=["GET", "POST"])
def user_list():
    form  = UserFilterForm(request.form)
    query = User.query

    if request.method == "POST" and form.validate():
        if form.is_active.data != "":
            query = query.filter_by(is_active=bool(int(form.is_active.data)))
        if form.role.data:
            query = query.filter_by(role=form.role.data)

    users = query.order_by(User.created_at.desc()).all()
    return render_template("admin/user_list.html", users=users, form=form)


@admin_bp.route("/users/toggle/<int:user_id>")
def toggle_user(user_id):
    user = User.query.get_or_404(user_id)
    user.is_active = not user.is_active
    db.session.commit()
    flash("User status updated.", "success")
    return redirect(url_for("admin.user_list"))


@admin_bp.route("/users/reset_password/<int:user_id>", methods=["GET", "POST"])
def reset_user_password(user_id):
    user = User.query.get_or_404(user_id)
    form = ResetUserPasswordForm()
    if form.validate_on_submit():
        user.password_hash = generate_password_hash(form.new_password.data)
        db.session.commit()
        flash(f"Password for {user.username} has been reset.", "info")
        return redirect(url_for("admin.user_list"))
    return render_template("admin/reset_password.html", user=user, form=form)


@admin_bp.route("/users/delete/<int:user_id>", methods=["POST"])
@login_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You cannot delete your own account.", "danger")
    else:
        db.session.delete(user)
        db.session.commit()
        flash(f"User '{user.username}' has been deleted.", "info")
    return redirect(url_for("admin.user_list"))


# ──────────────────────────────────────────────────────────────
#  INDIVIDUAL USER EMOTION LOGS (unchanged)
# ──────────────────────────────────────────────────────────────
@admin_bp.route("/users/records/<int:user_id>")
def user_records(user_id):
    user = User.query.get_or_404(user_id)
    logs = (
        EmotionLog.query
        .filter_by(user_id=user.id)
        .order_by(EmotionLog.timestamp.desc())
        .all()
    )

    groups = OrderedDict()
    for log in logs:
        day = log.timestamp.date()
        groups.setdefault(day, []).append(log)

    summary = []
    for day, day_logs in groups.items():
        counts = {e: 0 for e in EMOTIONS}
        for l in day_logs:
            counts[l.emotion] += 1
        summary.append({"day": day, "counts": counts})

    return render_template(
        "admin/user_records.html",
        user=user,
        summary=sorted(summary, key=lambda x: x["day"], reverse=True),
    )


@admin_bp.route("/users/records/<int:user_id>/<date>")
def user_records_detail(user_id, date):
    user = User.query.get_or_404(user_id)
    try:
        day = datetime.strptime(date, "%Y-%m-%d").date()
    except ValueError:
        abort(404)

    logs = (
        EmotionLog.query
        .filter_by(user_id=user.id)
        .filter(func.date(EmotionLog.timestamp) == day)
        .order_by(EmotionLog.timestamp.desc())
        .all()
    )
    return render_template(
        "admin/user_records_detail.html", user=user, day=day, logs=logs
    )


# ──────────────────────────────────────────────────────────────
#  CSV EXPORT (unchanged)
# ──────────────────────────────────────────────────────────────
@admin_bp.route("/export/csv")
def export_csv():
    rows = (
        db.session
        .query(
            User.username,
            EmotionLog.emotion,
            EmotionLog.confidence,
            EmotionLog.timestamp,
            EmotionLog.treated,
        )
        .join(EmotionLog, EmotionLog.user_id == User.id)
        .all()
    )

    si = io.StringIO()
    cw = csv.writer(si)
    cw.writerow(
        ["Username", "Emotion", "Confidence", "Timestamp", "After_Treatment"]
    )
    for username, emotion, confidence, timestamp, treated in rows:
        cw.writerow(
            [
                username,
                emotion,
                f"{confidence:.2f}" if confidence is not None else "",
                timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                int(treated),
            ]
        )

    resp = make_response(si.getvalue())
    resp.headers["Content-Disposition"] = "attachment; filename=emotion_logs.csv"
    resp.headers["Content-Type"] = "text/csv"
    return resp
