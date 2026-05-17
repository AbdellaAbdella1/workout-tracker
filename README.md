# WorkoutTracker

# WorkoutTracker

![WorkoutTracker Homepage](./static/images/screenshot.jpg)

A full-stack web application for logging workout sessions, tracking exercises,
and monitoring fitness progress over time.

---

## Table of Contents

1. [Purpose and Value](#purpose-and-value)
2. [Features](#features)
3. [Data Schema](#data-schema)
4. [Technologies Used](#technologies-used)
5. [Security Features](#security-features)
6. [Local Development Setup](#local-development-setup)
7. [Testing](#testing)
8. [Deployment to Heroku](#deployment-to-heroku)
9. [Known Bugs](#known-bugs)
10. [Credits](#credits)

---

## Purpose and Value

WorkoutTracker solves the problem of scattered, paper-based gym notes by giving users
a single, secure, mobile-friendly place to log every workout session. The target audience
is anyone who trains regularly and wants to track progress over time — from beginners
counting reps to experienced lifters monitoring weight progression.

**Value to users:**
- Quickly log a workout session with multiple exercises.
- See sets, reps, weight, and calculated volume in one table.
- Edit or delete any record at any time (full CRUD).
- All data is private — only the owning user can view their workouts.

---

## Features

- User registration, login, and logout with secure password hashing.
- Create, view, edit, and delete workout sessions.
- Add, edit, and delete individual exercises within each workout.
- Responsive layout — works on mobile, tablet, and desktop.
- Flash messages confirming every user action.
- Custom 403 and 404 error pages.
- CSRF protection on every form.

---

## Data Schema

Three related tables implement a one-to-many chain:

```
users
  id          INTEGER  PRIMARY KEY
  username    TEXT     NOT NULL UNIQUE
  email       TEXT     NOT NULL UNIQUE
  password_hash TEXT   NOT NULL
  created_at  DATETIME

workouts
  id          INTEGER  PRIMARY KEY
  title       TEXT     NOT NULL
  description TEXT
  date        DATETIME
  user_id     INTEGER  FOREIGN KEY → users.id   (CASCADE DELETE)

exercises
  id          INTEGER  PRIMARY KEY
  name        TEXT     NOT NULL
  sets        INTEGER  NOT NULL
  reps        INTEGER  NOT NULL
  weight_kg   FLOAT    (nullable — bodyweight exercises)
  notes       TEXT
  workout_id  INTEGER  FOREIGN KEY → workouts.id (CASCADE DELETE)
```

Relationships:
- One **User** has many **Workouts** (one-to-many).
- One **Workout** has many **Exercises** (one-to-many).
- Deleting a workout cascades and removes all its exercises.

Full ER diagram: see `/docs/er_diagram.png` (if present).

---

## Technologies Used

| Layer      | Technology                |
|------------|---------------------------|
| Backend    | Python 3.11, Flask 3.0    |
| ORM        | Flask-SQLAlchemy 3.1      |
| Auth       | Flask-Login 0.6           |
| Forms      | Flask-WTF / WTForms 3.1   |
| Database   | SQLite (dev), PostgreSQL (prod) |
| Frontend   | Bootstrap 5.3, Bootstrap Icons |
| Deployment | Gunicorn, Heroku          |
| Tests      | pytest                    |

---

## Security Features

| Criterion | Implementation |
|-----------|---------------|
| 5.1 | Git + GitHub with descriptive commit messages throughout development. |
| 5.2 | No passwords or API keys in the repository; all in `.env` (gitignored). |
| 5.3 | `python-dotenv` loads `SECRET_KEY` and `DATABASE_URL` from environment variables. |
| 5.4 | `DEBUG` is read from the environment variable and defaults to `False`. |
| Extra | CSRF tokens on every form via Flask-WTF. |
| Extra | Passwords stored as bcrypt hashes via Werkzeug `generate_password_hash`. |
| Extra | All workout/exercise routes check `user_id` ownership; return 403 on mismatch. |

---

## Local Development Setup

### Prerequisites

- Python 3.10 or higher
- pip
- VS Code (recommended)

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/YOUR_USERNAME/workout-tracker.git
cd workout-tracker

# 2. Create and activate a virtual environment
python -m venv venv

# On Windows:
venv\Scripts\activate
# On macOS / Linux:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create your .env file
cp .env.example .env
# Edit .env and set a strong SECRET_KEY

# 5. Run the application
python app.py
```

Open your browser at `http://127.0.0.1:5000`.

The SQLite database (`workout_tracker.db`) is created automatically on first run.

---

## Testing

```bash
# Install pytest if not already installed
pip install pytest

# Run all tests
pytest test_app.py -v
```

Tests cover:
- User registration and login/logout.
- Full CRUD for workouts and exercises.
- Ownership security (403 when another user tries to access a workout).
- Password hashing (hash ≠ plain text; correct password verifies; wrong does not).
- Exercise volume calculation.

---

## Deployment to Heroku

### Prerequisites

- [Heroku CLI](https://devcenter.heroku.com/articles/heroku-cli) installed.
- A Heroku account.

### Steps

```bash
# 1. Login to Heroku
heroku login

# 2. Create a new Heroku app
heroku create your-app-name

# 3. Add PostgreSQL add-on (free tier)
heroku addons:create heroku-postgresql:essential-0

# 4. Set environment variables on Heroku
heroku config:set SECRET_KEY="your-production-secret-key"
heroku config:set DEBUG=False

# 5. Push to Heroku
git push heroku main

# 6. Open the live app
heroku open
```

Heroku automatically sets `DATABASE_URL`; Flask-SQLAlchemy picks it up
from the environment variable configured in `app.py`.

**Important:** Ensure `DEBUG=False` is set in production (criteria 5.4).

---

## Known Bugs

| Bug | Status |
|-----|--------|
| None currently identified. | — |

If you find a bug, please open a GitHub issue with steps to reproduce.

---

## Credits

- Bootstrap 5 — [getbootstrap.com](https://getbootstrap.com)
- Bootstrap Icons — [icons.getbootstrap.com](https://icons.getbootstrap.com)
- Flask documentation — [flask.palletsprojects.com](https://flask.palletsprojects.com)
- Flask-Login documentation — [flask-login.readthedocs.io](https://flask-login.readthedocs.io)
