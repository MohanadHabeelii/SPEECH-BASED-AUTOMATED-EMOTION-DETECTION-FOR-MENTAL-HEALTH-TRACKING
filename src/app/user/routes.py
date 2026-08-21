# app/user/routes.py
import os
import io
import shutil
import subprocess
from collections import defaultdict, OrderedDict
from datetime import date, datetime, timezone, time as time_cls, timedelta

import numpy as np
import librosa
from flask import (
    render_template,
    request,
    jsonify,
    current_app,
    abort,
    flash,
    redirect,
    url_for,
)
from flask_login import login_required, current_user
from sqlalchemy import func, and_
from werkzeug.security import generate_password_hash, check_password_hash

from .               import user_bp
from .forms          import ProfileForm, ChangePasswordForm
from ..booking.forms import BookingForm                      # ── NEW
from ..extensions    import db, csrf                         # ← ADDED csrf import
from ..models        import EmotionLog, Booking, User        # ── NEW
from ..ml_model      import model, label_encoder

# Fallback path if neither PATH nor FFMPEG_BIN finds ffmpeg.exe
FFMPEG_DEFAULT = r"C:\ffmpeg-7.1.1-essentials_build\bin\ffmpeg.exe"


# ─────────────────────────────────────────────────────────────────────────────
#  BASIC PAGES
# ─────────────────────────────────────────────────────────────────────────────
@user_bp.route("/")
@login_required
def home():
    return render_template("user/home.html")


# ─────────────────────────────────────────────────────────────────────────────
#  NEW : BOOKING  (patient side)
# ─────────────────────────────────────────────────────────────────────────────
def _slot_taken(start_at: datetime, end_at: datetime, doctor_id: int) -> bool:
    """Return True if any booking overlaps the given time span."""
    clash = (
        Booking.query.filter_by(doctor_id=doctor_id)
        .filter(
            and_(
                Booking.start_at < end_at,
                Booking.end_at   > start_at,
            )
        )
        .first()
    )
    return bool(clash)


@user_bp.route("/book", methods=["GET", "POST"])
@login_required
def book():
    # Only normal users should reach this page
    if current_user.role != "user":
        abort(403)

    form = BookingForm()

    if form.validate_on_submit():
        # combine local date+time -> UTC naive datetime
        start_local = datetime.combine(form.date.data, form.time.data)
        start_at    = start_local  # store as naive local time
        end_at      = start_at + timedelta(minutes=30)  # fixed 30-min slot

        # pick the first available doctor (simplest rule)
        doctor = User.query.filter_by(role="doctor", is_active=True).first()
        if doctor is None:
            flash("No doctor account exists yet.", "danger")
            return redirect(url_for("user.book"))

        if _slot_taken(start_at, end_at, doctor.id):
            flash("That time slot is already booked. Choose another.", "warning")
            return redirect(url_for("user.book"))

        b = Booking(
            user_id=current_user.id,
            doctor_id=doctor.id,
            start_at=start_at,
            end_at=end_at,
            confirmed=False,
        )
        db.session.add(b)
        db.session.commit()
        flash("Appointment booked successfully!", "success")
        return redirect(url_for("user.home"))

    return render_template("user/book.html", form=form)


# ─────────────────────────────────────────────────────────────────────────────
#  EMOTION HISTORY
# ─────────────────────────────────────────────────────────────────────────────
@user_bp.route("/history")
@login_required
def history():
    # ... (UNCHANGED) ...
    # [existing code kept exactly as you had it]
    # ------------------------------------------------------------------------
    all_logs = (
        EmotionLog.query.filter_by(user_id=current_user.id)
        .order_by(EmotionLog.timestamp.desc())
        .all()
    )
    grouped = defaultdict(list)
    for log in all_logs:
        ts_utc = log.timestamp.replace(tzinfo=timezone.utc)
        local_date = ts_utc.astimezone().date()
        grouped[local_date].append(log)

    summary = []
    for day, logs in sorted(grouped.items(), reverse=True):
        counts = defaultdict(int)
        for l in logs:
            counts[l.emotion] += 1
        summary.append(
            {
                "day": day,
                "counts": {
                    "Angry": counts["Angry"],
                    "Calm": counts["Calm"],
                    "Happy": counts["Happy"],
                    "Sad": counts["Sad"],
                },
            }
        )

    today = date.today()
    this_month, last_month = [], []
    older_months = OrderedDict()
    for item in summary:
        d = item["day"]
        if d.year == today.year and d.month == today.month:
            this_month.append(item)
        elif d.year == today.year and d.month == today.month - 1:
            last_month.append(item)
        else:
            key = d.strftime("%B %Y")
            older_months.setdefault(key, []).append(item)

    emotions = ["Angry", "Calm", "Happy", "Sad"]
    month_totals = {e: 0 for e in emotions}
    for item in this_month:
        for e in emotions:
            month_totals[e] += item["counts"][e]
    month_labels = emotions
    month_data = [month_totals[e] for e in emotions]

    return render_template(
        "user/history.html",
        this_month=this_month,
        last_month=last_month,
        older_months=older_months,
        month_labels=month_labels,
        month_data=month_data,
    )


@user_bp.route("/history/<day>")
@login_required
def history_detail(day):
    # ... (UNCHANGED) ...
    try:
        target = datetime.strptime(day, "%Y-%m-%d").date()
    except ValueError:
        abort(404)

    logs = (
        EmotionLog.query.filter_by(user_id=current_user.id)
        .filter(func.date(EmotionLog.timestamp) == target)
        .order_by(EmotionLog.timestamp.desc())
        .all()
    )
    if not logs:
        abort(404)

    for log in logs:
        ts_utc = log.timestamp.replace(tzinfo=timezone.utc)
        local_dt = ts_utc.astimezone()
        log.local_time = local_dt.strftime("%H:%M:%S")

    return render_template("user/history_detail.html", day=target, logs=logs)


# ─────────────────────────────────────────────────────────────────────────────
#  PROFILE + PASSWORD  (UNCHANGED)
# ─────────────────────────────────────────────────────────────────────────────
@user_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    profile_form = ProfileForm(obj=current_user)
    password_form = ChangePasswordForm()

    if profile_form.validate_on_submit():
        current_user.username = profile_form.username.data
        current_user.email = profile_form.email.data
        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("user.profile"))

    return render_template(
        "user/profile.html",
        profile_form=profile_form,
        password_form=password_form,
    )


@user_bp.route("/change_password", methods=["POST"])
@login_required
def change_password():
    password_form = ChangePasswordForm()

    if password_form.validate_on_submit():
        if not check_password_hash(
            current_user.password_hash, password_form.old_password.data
        ):
            flash("Current password is incorrect.", "danger")
        else:
            current_user.password_hash = generate_password_hash(
                password_form.new_password.data
            )
            db.session.commit()
            flash("Password successfully changed.", "success")
    else:
        for field, errors in password_form.errors.items():
            for err in errors:
                flash(err, "danger")

    return redirect(url_for("user.profile"))


# ─────────────────────────────────────────────────────────────────────────────
#  EMOTION PREDICTION  (UNCHANGED except CSRF exemption + treated flag logic)
# ─────────────────────────────────────────────────────────────────────────────
@csrf.exempt                       # ← ADDED to bypass CSRF for binary upload
@user_bp.route("/predict", methods=["POST"])
@login_required
def predict():
    # ... entire audio-processing block is exactly the same as before ...
    # ------------------------------------------------------------------------
    if "audio" not in request.files:
        return jsonify({"error": "No audio file provided"}), 400

    uploaded = request.files["audio"]
    filename = (uploaded.filename or "").lower()

    try:
        if filename.endswith(".wav"):
            y, _ = librosa.load(uploaded, sr=22050, mono=True, duration=3.0)
        else:
            blob = uploaded.read()
            ffmpeg_bin = (
                os.environ.get("FFMPEG_BIN")
                or shutil.which("ffmpeg")
                or FFMPEG_DEFAULT
            )
            if not os.path.isfile(ffmpeg_bin):
                current_app.logger.error(f"ffmpeg not found at {ffmpeg_bin}")
                return jsonify({"error": "ffmpeg not installed"}), 500

            cmd = [
                ffmpeg_bin,
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "webm",
                "-i",
                "pipe:0",
                "-ar",
                "22050",
                "-ac",
                "1",
                "-f",
                "wav",
                "pipe:1",
            ]
            proc = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            wav_bytes, ff_err = proc.communicate(input=blob)
            if proc.returncode != 0:
                raise RuntimeError(ff_err.decode().strip())

            y, _ = librosa.load(
                io.BytesIO(wav_bytes), sr=22050, mono=True, duration=3.0
            )

    except Exception as e:
        current_app.logger.error(f"Audio conversion failed: {e}")
        return jsonify({"error": "Failed to decode audio"}), 500

    S = librosa.feature.melspectrogram(
        y=y, sr=22050, n_mels=128, n_fft=1024, hop_length=512
    )
    melspec = librosa.power_to_db(S).T
    time_steps, _ = model.input_shape[1], model.input_shape[2]

    if melspec.shape[0] < time_steps:
        pad_amt = time_steps - melspec.shape[0]
        melspec = np.pad(melspec, ((0, pad_amt), (0, 0)), mode="constant")
    else:
        melspec = melspec[:time_steps, :]

    inp = np.expand_dims(melspec, axis=0)
    preds = model.predict(inp)
    idx = int(np.argmax(preds, axis=1)[0])
    label = label_encoder.inverse_transform([idx])[0]
    conf = float(preds[0][idx])

    # ── NEW  : once treated → always treated ───────────────────────────────
    latest_log = (
        EmotionLog.query.filter_by(user_id=current_user.id)
        .order_by(EmotionLog.timestamp.desc())
        .first()
    )
    treated_flag = latest_log.treated if latest_log else False

    log = EmotionLog(
        user_id   = current_user.id,
        emotion   = label,
        confidence= conf,
        treated   = treated_flag           # <<< key line
    )
    db.session.add(log)
    db.session.commit()

    return jsonify({"emotion": label, "confidence": conf}), 200
