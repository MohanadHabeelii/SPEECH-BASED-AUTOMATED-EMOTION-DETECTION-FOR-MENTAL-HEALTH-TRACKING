# app/models.py
from datetime import datetime
from flask import current_app
from itsdangerous import URLSafeTimedSerializer
from flask_login import UserMixin

from .extensions import db, login_manager


# ─────────────────────────────────────────────────────────────────────────────
#  USER
# ─────────────────────────────────────────────────────────────────────────────
class User(UserMixin, db.Model):
    __tablename__ = "users"

    id            = db.Column(db.Integer, primary_key=True)
    username      = db.Column(db.String(64),  nullable=False, unique=True)
    email         = db.Column(db.String(120), nullable=False, unique=True)
    password_hash = db.Column(db.String(128), nullable=False)

    # 3 roles now:  user | admin | doctor
    role          = db.Column(db.String(10), nullable=False, default="user")

    is_active     = db.Column(db.Boolean,  nullable=False, default=True)
    last_login    = db.Column(db.DateTime)
    created_at    = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at    = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    # ── relationships ───────────────────────────────────────────────────────
    # emotion logs written by this user
    logs = db.relationship(
        "EmotionLog",
        backref="user",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    # bookings where this user is the *patient*
    bookings = db.relationship(
        "Booking",
        backref="patient",                 # gives Booking.patient
        foreign_keys="Booking.user_id",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    # bookings where this user is the *doctor*
    doctor_appointments = db.relationship(
        "Booking",
        backref="doctor",                  # gives Booking.doctor
        foreign_keys="Booking.doctor_id",
        lazy="dynamic",
    )

    reset_tokens = db.relationship(
        "PasswordResetToken",
        backref="user",
        lazy="dynamic",
    )

    # ── password-reset helpers ──────────────────────────────────────────────
    def get_reset_token(self, expires_sec: int = 3600) -> str:
        s = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
        return s.dumps({"user_id": self.id})

    @staticmethod
    def verify_reset_token(token: str, max_age: int = 3600):
        s = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
        try:
            data = s.loads(token, max_age=max_age)
        except Exception:
            return None
        return User.query.get(data.get("user_id"))


@login_manager.user_loader
def load_user(user_id: int):
    return User.query.get(int(user_id))


# ─────────────────────────────────────────────────────────────────────────────
#  EMOTION LOG  (has new “treated” flag)
# ─────────────────────────────────────────────────────────────────────────────
class EmotionLog(db.Model):
    __tablename__ = "emotion_logs"

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    emotion    = db.Column(db.String(20), nullable=False)
    confidence = db.Column(db.Float)
    timestamp  = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    # NEW  ➟  gets flipped to True by the doctor after the booking
    treated    = db.Column(db.Boolean, nullable=False, default=False)


# ─────────────────────────────────────────────────────────────────────────────
#  BOOKING  (new table)
# ─────────────────────────────────────────────────────────────────────────────
class Booking(db.Model):
    __tablename__ = "bookings"

    id         = db.Column(db.Integer, primary_key=True)

    # links to patient & doctor
    user_id    = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    doctor_id  = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    start_at   = db.Column(db.DateTime, nullable=False)
    end_at     = db.Column(db.DateTime, nullable=False)

    confirmed  = db.Column(db.Boolean, nullable=False, default=False)

    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    # -----------------------------------------------------------------------
    # extra relationship so routes/templates can use `booking.user`
    # (equivalent to `booking.patient`)
    user = db.relationship(
        "User",
        foreign_keys=[user_id],
        viewonly=True,        # avoids duplicate writes – relationship is read-only
        lazy="joined",
    )


# ─────────────────────────────────────────────────────────────────────────────
#  PASSWORD-RESET TOKEN (unchanged)
# ─────────────────────────────────────────────────────────────────────────────
class PasswordResetToken(db.Model):
    __tablename__ = "password_reset_tokens"

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    token      = db.Column(db.String(128), unique=True, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
