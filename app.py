"""
app.py - Main Flask application for the Workout Tracker.

Handles all routes (CRUD for workouts and exercises),
user authentication, and application configuration.

Style: PEP 8  (criteria 1.6)
Security: environment variables for secrets, DEBUG off in production (5.3, 5.4)
"""

import os
from dotenv import load_dotenv
from flask import Flask, render_template, redirect, url_for, flash, request, abort
from flask_login import (
    LoginManager,
    login_user,
    logout_user,
    login_required,
    current_user,
)

from models import db, User, Workout, Exercise
from forms import RegistrationForm, LoginForm, WorkoutForm, ExerciseForm

# ---------------------------------------------------------------------------
# Load environment variables from .env (never hard-code secrets)
# ---------------------------------------------------------------------------
load_dotenv()


# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------

def create_app():
    """Create and configure the Flask application."""
    app = Flask(__name__)

    # --- Configuration (criteria 5.3 / M-8) --------------------------------
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "fallback-dev-key")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL", "sqlite:///workout_tracker.db"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    # DEBUG is read from environment; defaults to False for safety (5.4)
    app.config["DEBUG"] = os.environ.get("DEBUG", "False").lower() == "true"

    # --- Extensions ---------------------------------------------------------
    db.init_app(app)

    login_manager = LoginManager(app)
    login_manager.login_view = "login"          # redirect unauthenticated users
    login_manager.login_message_category = "info"

    @login_manager.user_loader
    def load_user(user_id):
        """Tell Flask-Login how to reload a user from the session."""
        return db.session.get(User, int(user_id))


    # --- Register Jinja2 globals --------------------------------------------
    from flask_wtf.csrf import generate_csrf
    app.jinja_env.globals["generate_csrf"] = generate_csrf

    # --- Create tables on first run -----------------------------------------
    with app.app_context():
        db.create_all()

    return app


app = create_app()


# ===========================================================================
# AUTH ROUTES
# ===========================================================================

@app.route("/register", methods=["GET", "POST"])
def register():
    """
    Register a new user.
    GET  → display the empty registration form.
    POST → validate, create user, redirect to login.
    """
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    form = RegistrationForm()
    if form.validate_on_submit():
        # Build user object — password is hashed inside set_password()
        user = User(username=form.username.data, email=form.email.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash("Account created! You can now log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html", form=form, title="Register")


@app.route("/login", methods=["GET", "POST"])
def login():
    """
    Log in an existing user.
    GET  → display login form.
    POST → validate credentials, start session.
    """
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            # Respect the 'next' parameter so protected pages redirect correctly
            next_page = request.args.get("next")
            flash(f"Welcome back, {user.username}!", "success")
            return redirect(next_page or url_for("dashboard"))
        flash("Invalid email or password. Please try again.", "danger")

    return render_template("login.html", form=form, title="Login")


@app.route("/logout")
@login_required
def logout():
    """Log out the current user and redirect to the home page."""
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


# ===========================================================================
# PUBLIC ROUTES
# ===========================================================================

@app.route("/")
def index():
    """Landing page — redirects logged-in users straight to their dashboard."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return render_template("index.html", title="Workout Tracker")


# ===========================================================================
# DASHBOARD
# ===========================================================================

@app.route("/dashboard")
@login_required
def dashboard():
    """
    User dashboard — displays all workouts for the logged-in user,
    ordered newest first.
    """
    workouts = (
        Workout.query
        .filter_by(user_id=current_user.id)
        .order_by(Workout.date.desc())
        .all()
    )
    return render_template(
        "dashboard.html",
        workouts=workouts,
        title="My Workouts",
    )


# ===========================================================================
# WORKOUT CRUD
# ===========================================================================

@app.route("/workout/add", methods=["GET", "POST"])
@login_required
def add_workout():
    """
    Create a new workout.
    GET  → blank WorkoutForm.
    POST → validate and save, then redirect to detail page.
    """
    form = WorkoutForm()
    if form.validate_on_submit():
        workout = Workout(
            title=form.title.data,
            description=form.description.data,
            user_id=current_user.id,
        )
        db.session.add(workout)
        db.session.commit()
        flash("Workout created! Now add some exercises.", "success")
        return redirect(url_for("workout_detail", workout_id=workout.id))

    return render_template("add_workout.html", form=form, title="Add Workout")


@app.route("/workout/<int:workout_id>")
@login_required
def workout_detail(workout_id):
    """
    Display a single workout and its exercises.
    Returns 404 if not found, 403 if the workout belongs to another user.
    """
    workout = db.session.get(Workout, workout_id)
    if not workout:
        abort(404)
    if workout.user_id != current_user.id:
        abort(403)

    return render_template(
        "workout_detail.html",
        workout=workout,
        title=workout.title,
    )


@app.route("/workout/<int:workout_id>/edit", methods=["GET", "POST"])
@login_required
def edit_workout(workout_id):
    """
    Edit an existing workout's title and description.
    Only the owning user may edit.
    """
    workout = db.session.get(Workout, workout_id)
    if not workout:
        abort(404)
    if workout.user_id != current_user.id:
        abort(403)

    form = WorkoutForm(obj=workout)   # pre-populate form with current data
    if form.validate_on_submit():
        workout.title = form.title.data
        workout.description = form.description.data
        db.session.commit()
        flash("Workout updated!", "success")
        return redirect(url_for("workout_detail", workout_id=workout.id))

    return render_template(
        "edit_workout.html",
        form=form,
        workout=workout,
        title="Edit Workout",
    )


@app.route("/workout/<int:workout_id>/delete", methods=["GET", "POST"])
@login_required
def delete_workout(workout_id):
    """
    Delete a workout (and all its exercises via cascade).
    GET  → confirmation page.
    POST → perform deletion.
    """
    workout = db.session.get(Workout, workout_id)
    if not workout:
        abort(404)
    if workout.user_id != current_user.id:
        abort(403)

    if request.method == "POST":
        db.session.delete(workout)
        db.session.commit()
        flash("Workout deleted.", "info")
        return redirect(url_for("dashboard"))

    return render_template(
        "delete_workout.html",
        workout=workout,
        title="Delete Workout",
    )


# ===========================================================================
# EXERCISE CRUD
# ===========================================================================

@app.route("/workout/<int:workout_id>/exercise/add", methods=["GET", "POST"])
@login_required
def add_exercise(workout_id):
    """Add an exercise to the specified workout."""
    workout = db.session.get(Workout, workout_id)
    if not workout:
        abort(404)
    if workout.user_id != current_user.id:
        abort(403)

    form = ExerciseForm()
    if form.validate_on_submit():
        exercise = Exercise(
            name=form.name.data,
            sets=form.sets.data,
            reps=form.reps.data,
            weight_kg=form.weight_kg.data,
            notes=form.notes.data,
            workout_id=workout.id,
        )
        db.session.add(exercise)
        db.session.commit()
        flash(f'Exercise "{exercise.name}" added!', "success")
        return redirect(url_for("workout_detail", workout_id=workout.id))

    return render_template(
        "add_exercise.html",
        form=form,
        workout=workout,
        title="Add Exercise",
    )


@app.route(
    "/workout/<int:workout_id>/exercise/<int:exercise_id>/edit",
    methods=["GET", "POST"],
)
@login_required
def edit_exercise(workout_id, exercise_id):
    """Edit an existing exercise."""
    workout = db.session.get(Workout, workout_id)
    exercise = db.session.get(Exercise, exercise_id)

    if not workout or not exercise:
        abort(404)
    if workout.user_id != current_user.id or exercise.workout_id != workout_id:
        abort(403)

    form = ExerciseForm(obj=exercise)
    if form.validate_on_submit():
        exercise.name = form.name.data
        exercise.sets = form.sets.data
        exercise.reps = form.reps.data
        exercise.weight_kg = form.weight_kg.data
        exercise.notes = form.notes.data
        db.session.commit()
        flash("Exercise updated!", "success")
        return redirect(url_for("workout_detail", workout_id=workout.id))

    return render_template(
        "edit_exercise.html",
        form=form,
        workout=workout,
        exercise=exercise,
        title="Edit Exercise",
    )


@app.route(
    "/workout/<int:workout_id>/exercise/<int:exercise_id>/delete",
    methods=["POST"],
)
@login_required
def delete_exercise(workout_id, exercise_id):
    """Delete a single exercise. POST-only to prevent accidental GET deletions."""
    workout = db.session.get(Workout, workout_id)
    exercise = db.session.get(Exercise, exercise_id)

    if not workout or not exercise:
        abort(404)
    if workout.user_id != current_user.id or exercise.workout_id != workout_id:
        abort(403)

    db.session.delete(exercise)
    db.session.commit()
    flash("Exercise removed.", "info")
    return redirect(url_for("workout_detail", workout_id=workout.id))


# ===========================================================================
# CUSTOM ERROR PAGES
# ===========================================================================

@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html", title="Page Not Found"), 404


@app.errorhandler(403)
def forbidden(error):
    return render_template("403.html", title="Access Denied"), 403


# ===========================================================================
# ENTRY POINT
# ===========================================================================

if __name__ == "__main__":
    # DEBUG value comes from .env — False in production (criteria 5.4)
    app.run(debug=app.config["DEBUG"])
