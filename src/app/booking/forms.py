# app/booking/forms.py
from datetime import date, time as time_cls

from flask_wtf import FlaskForm
from wtforms import DateField, TimeField, SubmitField
from wtforms.validators import DataRequired, ValidationError


class BookingForm(FlaskForm):
    """User selects a date & start-time for an appointment."""

    date = DateField("Date", validators=[DataRequired()])
    time = TimeField("Time", validators=[DataRequired()])
    submit = SubmitField("Book Appointment")

    # ── custom validators ────────────────────────────────────────────────────
    def validate_date(self, field):
        if field.data < date.today():
            raise ValidationError("Date cannot be in the past.")

    def validate_time(self, field):
        if not time_cls(8, 0) <= field.data <= time_cls(22, 0):
            raise ValidationError("Time must be between 08:00 and 22:00.")
