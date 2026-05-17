"""
forms.py - WTForms form definitions for the Workout Tracker.

Each form maps to a user-facing HTML form and handles
server-side validation, satisfying criteria 1.2 and 1.7.
"""

from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    PasswordField,
    TextAreaField,
    IntegerField,
    FloatField,
    DateTimeLocalField,
    SubmitField,
)
from wtforms.validators import (
    DataRequired,
    Email,
    EqualTo,
    Length,
    NumberRange,
    Optional,
    ValidationError,
)
from models import User


# ---------------------------------------------------------------------------
# Authentication forms
# ---------------------------------------------------------------------------

class RegistrationForm(FlaskForm):
    """User sign-up form with duplicate-username/email checks."""

    username = StringField(
        "Username",
        validators=[
            DataRequired(),
            Length(min=3, max=80, message="Username must be 3–80 characters."),
        ],
    )
    email = StringField(
        "Email",
        validators=[DataRequired(), Email()],
    )
    password = PasswordField(
        "Password",
        validators=[
            DataRequired(),
            Length(min=6, message="Password must be at least 6 characters."),
        ],
    )
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[DataRequired(), EqualTo("password", message="Passwords must match.")],
    )
    submit = SubmitField("Register")

    # Custom validators: WTForms calls validate_<fieldname> automatically
    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError("That username is already taken.")

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError("An account with that email already exists.")


class LoginForm(FlaskForm):
    """User login form."""

    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Login")


# ---------------------------------------------------------------------------
# Workout forms
# ---------------------------------------------------------------------------

class WorkoutForm(FlaskForm):
    """Create / edit a workout session."""

    title = StringField(
        "Workout Title",
        validators=[
            DataRequired(),
            Length(max=100, message="Title must be under 100 characters."),
        ],
    )
    description = TextAreaField(
        "Description (optional)",
        validators=[Optional(), Length(max=500)],
    )
    submit = SubmitField("Save Workout")


# ---------------------------------------------------------------------------
# Exercise forms
# ---------------------------------------------------------------------------

class ExerciseForm(FlaskForm):
    """Add / edit a single exercise within a workout."""

    name = StringField(
        "Exercise Name",
        validators=[
            DataRequired(),
            Length(max=100, message="Name must be under 100 characters."),
        ],
    )
    sets = IntegerField(
        "Sets",
        validators=[
            DataRequired(),
            NumberRange(min=1, max=100, message="Sets must be between 1 and 100."),
        ],
    )
    reps = IntegerField(
        "Reps",
        validators=[
            DataRequired(),
            NumberRange(min=1, max=1000, message="Reps must be between 1 and 1000."),
        ],
    )
    weight_kg = FloatField(
        "Weight (kg) — leave blank for bodyweight",
        validators=[
            Optional(),
            NumberRange(min=0, max=1000, message="Weight must be 0–1000 kg."),
        ],
    )
    notes = TextAreaField(
        "Notes (optional)",
        validators=[Optional(), Length(max=300)],
    )
    submit = SubmitField("Save Exercise")
