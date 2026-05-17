"""
models.py - Database models for the Workout Tracker application.

Defines three related entities:
  - User       (one-to-many → Workout)
  - Workout    (one-to-many → Exercise)
  - Exercise   (belongs to Workout)

Relationships satisfy criteria 1.4 and 2.1.
"""

from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

# Single SQLAlchemy instance — imported by app.py (criteria M-8)
db = SQLAlchemy()


class User(UserMixin, db.Model):
    """Represents a registered user. Passwords are hashed; never stored plain."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    # Store only the hash — satisfies criteria 5.2
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc)
    )

    # One user → many workouts (cascade delete keeps DB clean)
    workouts = db.relationship(
        "Workout", backref="user", lazy=True, cascade="all, delete-orphan"
    )

    def set_password(self, password):
        """Hash and store the user's password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Return True if the supplied password matches the stored hash."""
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.username}>"


class Workout(db.Model):
    """
    Represents a single workout session (e.g. 'Push Day', 'Leg Day').
    Linked to a User (many-to-one) and contains many Exercises (one-to-many).
    """

    __tablename__ = "workouts"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    date = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc)
    )
    # Foreign key links each workout to exactly one user
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    # One workout → many exercises
    exercises = db.relationship(
        "Exercise",
        backref="workout",
        lazy=True,
        cascade="all, delete-orphan",
    )

    @property
    def exercise_count(self):
        """Convenience property used in templates."""
        return len(self.exercises)

    def __repr__(self):
        return f"<Workout {self.title} on {self.date.strftime('%Y-%m-%d')}>"


class Exercise(db.Model):
    """
    Represents a single exercise within a workout
    (e.g. Bench Press: 3 sets × 10 reps @ 60 kg).
    """

    __tablename__ = "exercises"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    sets = db.Column(db.Integer, nullable=False)
    reps = db.Column(db.Integer, nullable=False)
    weight_kg = db.Column(db.Float, nullable=True)   # optional — bodyweight moves
    notes = db.Column(db.Text, nullable=True)
    # Foreign key back to the parent workout
    workout_id = db.Column(
        db.Integer, db.ForeignKey("workouts.id"), nullable=False
    )

    @property
    def volume(self):
        """Total volume = sets × reps × weight (if weight recorded)."""
        if self.weight_kg:
            return self.sets * self.reps * self.weight_kg
        return self.sets * self.reps

    def __repr__(self):
        return (
            f"<Exercise {self.name}: {self.sets}x{self.reps} "
            f"@ {self.weight_kg}kg>"
        )
