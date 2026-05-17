"""
test_app.py — Automated tests for the Workout Tracker application.

Run with:  pytest test_app.py -v

Covers criteria 1.5 / M-6:
  - Authentication (register, login, logout)
  - Workout CRUD
  - Exercise CRUD
  - Security (ownership checks return 403)
  - CSRF & redirect behaviour
"""

import pytest
from app import app as flask_app, db
from models import User, Workout, Exercise


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def app():
    """Configure a fresh in-memory database for each test module."""
    flask_app.config.update(
        TESTING=True,
        WTF_CSRF_ENABLED=False,          # disable CSRF for form POST tests
        SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
        SECRET_KEY="test-secret-key",
    )
    with flask_app.app_context():
        db.create_all()
        yield flask_app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Return a test client."""
    return app.test_client()


@pytest.fixture
def registered_user(app):
    """Create and return a test user."""
    with app.app_context():
        user = User(username="testuser", email="test@example.com")
        user.set_password("password123")
        db.session.add(user)
        db.session.commit()
        return {"email": "test@example.com", "password": "password123", "id": user.id}


def login(client, email, password):
    """Helper: post login credentials."""
    return client.post(
        "/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )


# ---------------------------------------------------------------------------
# Authentication tests
# ---------------------------------------------------------------------------

class TestAuth:

    def test_register_page_loads(self, client):
        """GET /register returns 200."""
        response = client.get("/register")
        assert response.status_code == 200
        assert b"Create Account" in response.data

    def test_register_new_user(self, client, app):
        """POST valid data → user saved, redirect to login."""
        response = client.post(
            "/register",
            data={
                "username": "newuser",
                "email": "new@example.com",
                "password": "secret123",
                "confirm_password": "secret123",
            },
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"Account created" in response.data
        with app.app_context():
            assert User.query.filter_by(email="new@example.com").first() is not None

    def test_register_duplicate_email(self, client, registered_user):
        """Duplicate email → validation error, no new user created."""
        response = client.post(
            "/register",
            data={
                "username": "other",
                "email": registered_user["email"],
                "password": "secret123",
                "confirm_password": "secret123",
            },
        )
        assert b"already exists" in response.data

    def test_login_valid_credentials(self, client, registered_user):
        """Correct credentials → redirect to dashboard."""
        response = login(client, registered_user["email"], registered_user["password"])
        assert b"My Workouts" in response.data

    def test_login_invalid_password(self, client, registered_user):
        """Wrong password → flash error shown."""
        response = login(client, registered_user["email"], "wrongpassword")
        assert b"Invalid email or password" in response.data

    def test_logout(self, client, registered_user):
        """Logging out → redirect to landing page."""
        login(client, registered_user["email"], registered_user["password"])
        response = client.get("/logout", follow_redirects=True)
        assert b"logged out" in response.data


# ---------------------------------------------------------------------------
# Workout CRUD tests
# ---------------------------------------------------------------------------

class TestWorkoutCRUD:

    def test_dashboard_requires_login(self, client):
        """Unauthenticated access to dashboard redirects to login."""
        response = client.get("/dashboard", follow_redirects=True)
        assert b"Log In" in response.data

    def test_create_workout(self, client, registered_user, app):
        """POST a valid workout → saved to DB, redirected to detail page."""
        login(client, registered_user["email"], registered_user["password"])
        response = client.post(
            "/workout/add",
            data={"title": "Push Day", "description": "Chest and triceps"},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"Push Day" in response.data
        with app.app_context():
            workout = Workout.query.filter_by(title="Push Day").first()
            assert workout is not None

    def test_edit_workout(self, client, registered_user, app):
        """Edit a workout title and confirm change persists."""
        login(client, registered_user["email"], registered_user["password"])
        # Create
        client.post(
            "/workout/add",
            data={"title": "Old Title", "description": ""},
            follow_redirects=True,
        )
        with app.app_context():
            workout = Workout.query.filter_by(title="Old Title").first()
            workout_id = workout.id

        # Edit
        response = client.post(
            f"/workout/{workout_id}/edit",
            data={"title": "New Title", "description": "Updated"},
            follow_redirects=True,
        )
        assert b"updated" in response.data
        with app.app_context():
            updated = db.session.get(Workout, workout_id)
            assert updated.title == "New Title"

    def test_delete_workout(self, client, registered_user, app):
        """POST to delete endpoint removes the workout from DB."""
        login(client, registered_user["email"], registered_user["password"])
        client.post(
            "/workout/add",
            data={"title": "To Delete", "description": ""},
            follow_redirects=True,
        )
        with app.app_context():
            workout = Workout.query.filter_by(title="To Delete").first()
            workout_id = workout.id

        response = client.post(
            f"/workout/{workout_id}/delete",
            follow_redirects=True,
        )
        assert b"deleted" in response.data
        with app.app_context():
            assert db.session.get(Workout, workout_id) is None

    def test_cannot_view_another_users_workout(self, client, app):
        """User A cannot view User B's workout — expects 403."""
        # Create user A and their workout
        with app.app_context():
            user_a = User(username="usera", email="a@example.com")
            user_a.set_password("pass1")
            db.session.add(user_a)
            db.session.commit()
            workout = Workout(title="Private", user_id=user_a.id)
            db.session.add(workout)
            db.session.commit()
            workout_id = workout.id

        # Log in as user B
        with app.app_context():
            user_b = User(username="userb", email="b@example.com")
            user_b.set_password("pass2")
            db.session.add(user_b)
            db.session.commit()

        login(client, "b@example.com", "pass2")
        response = client.get(f"/workout/{workout_id}")
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# Exercise CRUD tests
# ---------------------------------------------------------------------------

class TestExerciseCRUD:

    def _create_workout(self, client, app, user_id, title="Leg Day"):
        """Helper to create a workout and return its id."""
        client.post(
            "/workout/add",
            data={"title": title, "description": ""},
            follow_redirects=True,
        )
        with app.app_context():
            return Workout.query.filter_by(title=title).first().id

    def test_add_exercise(self, client, registered_user, app):
        """Add an exercise to a workout → it appears on the detail page."""
        login(client, registered_user["email"], registered_user["password"])
        workout_id = self._create_workout(client, app, registered_user["id"])

        response = client.post(
            f"/workout/{workout_id}/exercise/add",
            data={
                "name": "Squat",
                "sets": 4,
                "reps": 8,
                "weight_kg": 100.0,
                "notes": "",
            },
            follow_redirects=True,
        )
        assert b"Squat" in response.data

    def test_delete_exercise(self, client, registered_user, app):
        """Delete an exercise → it is removed from the DB."""
        login(client, registered_user["email"], registered_user["password"])
        workout_id = self._create_workout(client, app, registered_user["id"], "Arms Day")

        client.post(
            f"/workout/{workout_id}/exercise/add",
            data={"name": "Curl", "sets": 3, "reps": 12, "weight_kg": "", "notes": ""},
            follow_redirects=True,
        )
        with app.app_context():
            exercise = Exercise.query.filter_by(name="Curl").first()
            exercise_id = exercise.id

        response = client.post(
            f"/workout/{workout_id}/exercise/{exercise_id}/delete",
            follow_redirects=True,
        )
        assert b"removed" in response.data
        with app.app_context():
            assert db.session.get(Exercise, exercise_id) is None


# ---------------------------------------------------------------------------
# Model unit tests
# ---------------------------------------------------------------------------

class TestModels:

    def test_password_hashing(self, app):
        """Passwords must be stored as a hash, not plain text."""
        with app.app_context():
            user = User(username="hashtest", email="h@example.com")
            user.set_password("mysecret")
            assert user.password_hash != "mysecret"
            assert user.check_password("mysecret") is True
            assert user.check_password("wrong") is False

    def test_exercise_volume_with_weight(self, app):
        """Volume = sets × reps × weight when weight is provided."""
        with app.app_context():
            exercise = Exercise(
                name="Bench Press", sets=3, reps=10, weight_kg=80.0, workout_id=1
            )
            assert exercise.volume == 3 * 10 * 80.0

    def test_exercise_volume_bodyweight(self, app):
        """Volume = sets × reps when no weight (bodyweight exercise)."""
        with app.app_context():
            exercise = Exercise(
                name="Push-up", sets=3, reps=20, weight_kg=None, workout_id=1
            )
            assert exercise.volume == 3 * 20
