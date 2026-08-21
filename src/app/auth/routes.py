# app/auth/routes.py
import os
from datetime import datetime
from urllib.parse import urlparse, urljoin

from flask import (
    Blueprint, render_template, redirect, url_for,
    flash, request
)
from flask_login import (
    login_user, logout_user,
    login_required, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from flask_mail import Message
from itsdangerous import URLSafeTimedSerializer

from .forms import (
    RegistrationForm, LoginForm,
    RequestResetForm, ResetPasswordForm
)
from ..extensions import db, mail
from ..models import User, PasswordResetToken

# --------------------------------------------------------------------------- #
#  Blueprint
# --------------------------------------------------------------------------- #
auth_bp = Blueprint("auth", __name__)


# --------------------------------------------------------------------------- #
#  helpers
# --------------------------------------------------------------------------- #
def _is_safe_url(target: str) -> bool:
    """
    Return **True** if *target* is a local URL – prevents open redirects.
    """
    ref_url  = urlparse(request.host_url)
    test_url = urlparse(urljoin(request.host_url, target))
    return (test_url.scheme in ("http", "https")
            and ref_url.netloc == test_url.netloc)


def _role_home(user: User):
    """
    Centralised “where should this role land?” logic.
    """
    if user.role == "admin":
        return redirect(url_for("admin.dashboard"))
    if user.role == "doctor":
        return redirect(url_for("doctor.dashboard"))
    # default → normal user
    return redirect(url_for("user.home"))


def send_reset_email(user: User, token: str):
    reset_url = url_for("auth.reset_token", token=token, _external=True)
    msg = Message(
        subject="Password Reset Request",
        recipients=[user.email],
        body=(
            f"To reset your password, visit the following link:\n{reset_url}\n\n"
            "If you did not make this request, simply ignore this email."
        ),
    )
    mail.send(msg)


# --------------------------------------------------------------------------- #
#  ROUTES
# --------------------------------------------------------------------------- #
@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return _role_home(current_user)

    form = RegistrationForm()
    if form.validate_on_submit():
        hashed_pw = generate_password_hash(form.password.data)
        user = User(
            username=form.username.data,
            email=form.email.data,
            password_hash=hashed_pw,
        )
        db.session.add(user)
        db.session.commit()
        flash("Account created! You can now log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    # already authenticated → straight to the correct dashboard
    if current_user.is_authenticated:
        return _role_home(current_user)

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()

        if user and check_password_hash(user.password_hash, form.password.data):
            if not user.is_active:
                flash("Account is deactivated.", "danger")
                return redirect(url_for("auth.login"))

            login_user(user, remember=form.remember.data)
            user.last_login = datetime.utcnow()
            db.session.commit()

            # honour a safe ?next=… parameter (e.g. @login_required redirect)
            next_url = request.args.get("next")
            if next_url and _is_safe_url(next_url):
                return redirect(next_url)

            # otherwise land on the proper dashboard for this role
            return _role_home(user)

        flash("Login unsuccessful. Check username and password.", "danger")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
