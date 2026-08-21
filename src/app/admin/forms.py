from flask_wtf import FlaskForm
from wtforms import SelectField, PasswordField, SubmitField
from wtforms.validators import Optional, DataRequired, Length, EqualTo

class UserFilterForm(FlaskForm):
    is_active = SelectField(
        'Status',
        choices=[('', 'All'), ('1', 'Active'), ('0', 'Inactive')],
        default='', validators=[Optional()]
    )
    role = SelectField(
        'Role',
        choices=[('', 'All'), ('user', 'User'), ('admin', 'Admin')],
        default='', validators=[Optional()]
    )
    submit = SubmitField('Filter')


class ResetUserPasswordForm(FlaskForm):
    new_password = PasswordField(
        'New Password',
        validators=[
            DataRequired(message='Please enter a new password.'),
            Length(min=6, max=128, message='Password must be 6–128 chars.')
        ]
    )
    confirm_password = PasswordField(
        'Confirm Password',
        validators=[
            DataRequired(message='Please confirm the new password.'),
            EqualTo('new_password', message='Passwords must match.')
        ]
    )
    submit = SubmitField('Reset Password')
