from flask import Flask, jsonify, request, session, redirect
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from mysql.connector.errors import IntegrityError, Error
from datetime import date
from functools import wraps
from password_reset import password_reset_bp
import re
import json

from authlib.integrations.flask_client import OAuth
from config import (
    SESSION_CONFIG,
    GOOGLE_CLIENT_ID,
    GOOGLE_CLIENT_SECRET,
    GOOGLE_REDIRECT_URI,
    FRONTEND_URL,
    IS_PRODUCTION
)
from urllib.parse import urlencode
from db import get_db_connection, test_db_connection

import os

FRONTEND_URL = os.getenv(
    "FRONTEND_URL",
    "https://studyos-um0z.onrender.com"
).rstrip("/")

app = Flask(__name__)
app.config.update(SESSION_CONFIG)

app.register_blueprint(password_reset_bp)

# ==========================================
# GOOGLE OAUTH CONFIGURATION
# ==========================================

oauth = OAuth(app)

if GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET:
    oauth.register(
        name="google",
        client_id=GOOGLE_CLIENT_ID,
        client_secret=GOOGLE_CLIENT_SECRET,
        server_metadata_url=(
            "https://accounts.google.com/.well-known/openid-configuration"
        ),
        client_kwargs={
            "scope": "openid email profile"
        }
    )
else:
    print("Google OAuth credentials are not configured.")

allowed_origins = [FRONTEND_URL.rstrip("/")]

if not IS_PRODUCTION:
    allowed_origins.extend([
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ])

CORS(
    app,
    supports_credentials=True,
    origins=list(set(allowed_origins))
)

SUBJECTS = [
    "Physics", "Chemistry", "Mathematics", "Biology",
    "Computer Science", "History", "Geography",
    "English Literature", "Economics", "Psychology", "Other"
]

DIFFICULTIES = ["Easy", "Medium", "Hard"]

DEFAULT_SETTINGS = {
    "theme": "light",
    "browser_notifications": True
}


# ==========================================
# DATABASE HELPER
# ==========================================

def database_error():
    return jsonify({
        "success": False,
        "message": "A database error occurred."
    }), 500


# ==========================================
# SETTINGS HELPERS
# ==========================================

def normalize_settings(raw_settings):
    """
    Convert settings stored in MySQL into a safe,
    predictable Python dictionary.
    """

    if isinstance(raw_settings, str):
        try:
            raw_settings = json.loads(raw_settings)
        except (json.JSONDecodeError, TypeError):
            raw_settings = {}

    if not isinstance(raw_settings, dict):
        raw_settings = {}

    theme = raw_settings.get("theme", "light")

    if theme not in ("light", "dark"):
        theme = "light"

    notifications = raw_settings.get(
        "browser_notifications", True
    )

    if not isinstance(notifications, bool):
        notifications = True

    return {
        "theme": theme,
        "browser_notifications": notifications
    }


# ==========================================
# AUTHENTICATION HELPER
# ==========================================

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            return jsonify({
                "success": False,
                "message": "Please log in first."
            }), 401

        return function(*args, **kwargs)

    return wrapper


# ==========================================
# HOME AND HEALTH
# ==========================================

@app.route("/")
def home():
    return jsonify({
        "application": "StudyOS",
        "message": "StudyOS backend is running!",
        "status": "online"
    })


@app.route("/api/health")
def health():
    return jsonify({
        "application": "StudyOS",
        "status": "healthy"
    })


@app.route("/api/health/db")
def database_health():
    result = test_db_connection()

    if result["success"]:
        return jsonify(result)

    return jsonify(result), 503


# ==========================================
# REGISTER
# ==========================================

@app.route("/api/register", methods=["POST"])
def register():

    data = request.get_json(silent=True) or {}

    username = str(data.get("username", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = data.get("password", "")

    if not isinstance(password, str):
        return jsonify({
            "success": False,
            "message": "Invalid password."
        }), 400

    if not 3 <= len(username) <= 50:
        return jsonify({
            "success": False,
            "message": "Username must contain 3–50 characters."
        }), 400

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify({
            "success": False,
            "message": "Enter a valid email address."
        }), 400

    if len(password) < 8:
        return jsonify({
            "success": False,
            "message": "Password must contain at least 8 characters."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        password_hash = generate_password_hash(password)

        cursor.execute(
            """
            INSERT INTO users
                (username, email, password_hash, settings)
            VALUES (%s, %s, %s, %s)
            """,
            (
                username,
                email,
                password_hash,
                json.dumps(DEFAULT_SETTINGS)
            )
        )

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Account created successfully."
        }), 201

    except IntegrityError:
        return jsonify({
            "success": False,
            "message": "Username or email already exists."
        }), 409

    except Error as error:
        print("Registration error:", error)
        return database_error()

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# LOGIN
# ==========================================

@app.route("/api/login", methods=["POST"])
def login():

    data = request.get_json(silent=True) or {}

    identifier = str(data.get("identifier", "")).strip()
    password = data.get("password", "")

    if not identifier or not isinstance(password, str) or not password:
        return jsonify({
            "success": False,
            "message": "Enter your username/email and password."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT user_id, username, email, password_hash
            FROM users
            WHERE username = %s OR email = %s
            """,
            (identifier, identifier.lower())
        )

        user = cursor.fetchone()

        if (
            not user
            or not user["password_hash"]
            or not check_password_hash(user["password_hash"], password)
        ):
            return jsonify({
                "success": False,
                "message": "Invalid login credentials."
            }), 401

        session.clear()
        session["user_id"] = user["user_id"]
        session.permanent = True

        return jsonify({
            "success": True,
            "message": "Login successful.",
            "user": {
                "user_id": user["user_id"],
                "username": user["username"],
                "email": user["email"]
            }
        })

    except Error as error:
        print("Login error:", error)
        return database_error()

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# GOOGLE LOGIN
# ==========================================


@app.route("/api/auth/google")
def google_login():

    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        return jsonify({
            "success": False,
            "message": "Google login is not configured."
        }), 503

    return oauth.google.authorize_redirect(
        GOOGLE_REDIRECT_URI
    )


@app.route("/api/auth/google/callback")
def google_callback():

    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        return "Google login is not configured.", 503

    connection = None
    cursor = None

    try:
        token = oauth.google.authorize_access_token()
        user_info = token.get("userinfo")

        if not user_info:
            return "Unable to verify your Google account.", 401

        google_sub = user_info.get("sub")
        email = str(user_info.get("email", "")).strip().lower()
        email_verified = user_info.get("email_verified")

        if (
            not google_sub
            or not email
            or email_verified is not True
        ):
            return "Google account verification failed.", 401

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Look for an existing Google-linked account.
        cursor.execute(
            """
            SELECT user_id
            FROM users
            WHERE google_sub = %s
            """,
            (google_sub,)
        )

        user = cursor.fetchone()

        if not user:

            # Never silently link an existing password account.
            cursor.execute(
                """
                SELECT user_id
                FROM users
                WHERE email = %s
                """,
                (email,)
            )

            existing_account = cursor.fetchone()

            if existing_account:
                return (
                    "An account with this email already exists. "
                    "Please sign in using your existing StudyOS login."
                ), 409

            # Generate an available username.
            name = str(
                user_info.get("given_name")
                or email.split("@")[0]
            )

            base_username = re.sub(
                r"[^a-zA-Z0-9_]",
                "",
                name
            )[:40]

            if len(base_username) < 3:
                base_username = "googleuser"

            username = base_username
            suffix = 1

            while True:
                cursor.execute(
                    "SELECT user_id FROM users WHERE username = %s",
                    (username,)
                )

                if not cursor.fetchone():
                    break

                username = f"{base_username[:44]}{suffix}"
                suffix += 1

            cursor.execute(
                """
                INSERT INTO users
                    (username, email, google_sub,
                     password_hash, settings)
                VALUES (%s, %s, %s, NULL, %s)
                """,
                (
                    username,
                    email,
                    google_sub,
                    json.dumps(DEFAULT_SETTINGS)
                )
            )

            connection.commit()
            user_id = cursor.lastrowid

        else:
            user_id = user["user_id"]

        # Establish a fresh authenticated session.
        session.clear()
        session["user_id"] = user_id
        session.permanent = True

        return redirect(FRONTEND_URL.rstrip("/") + "/index.html")

    except IntegrityError as error:
        print("Google account conflict:", error)
        return "This Google account could not be registered.", 409

    except Exception as error:
        print("Google authentication error:", error)
        return "Google authentication failed. Please try again.", 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# CURRENT USER
# ==========================================

@app.route("/api/me")
@login_required
def current_user():

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT user_id, username, email, created_at
            FROM users
            WHERE user_id = %s
            """,
            (session["user_id"],)
        )

        user = cursor.fetchone()

        if not user:
            session.clear()

            return jsonify({
                "success": False,
                "message": "Account not found."
            }), 401

        user["created_at"] = (
            user["created_at"].isoformat()
            if user["created_at"] else None
        )

        return jsonify({
            "success": True,
            "user": user
        })

    except Error as error:
        print("User lookup error:", error)
        return database_error()

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()



# ==========================================
# UPDATE USERNAME
# ==========================================

@app.route("/api/profile/username", methods=["PUT"])
@login_required
def update_username():

    data = request.get_json(silent=True) or {}

    username = data.get("username")

    if not isinstance(username, str):
        return jsonify({
            "success": False,
            "message": "Enter a valid username."
        }), 400

    username = username.strip()

    if not 3 <= len(username) <= 50:
        return jsonify({
            "success": False,
            "message": "Username must contain 3–50 characters."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Check whether another account uses this username.
        cursor.execute(
            """
            SELECT user_id
            FROM users
            WHERE username = %s AND user_id != %s
            """,
            (username, session["user_id"])
        )

        if cursor.fetchone():
            return jsonify({
                "success": False,
                "message": "That username is already taken."
            }), 409

        cursor.execute(
            """
            UPDATE users
            SET username = %s
            WHERE user_id = %s
            """,
            (username, session["user_id"])
        )

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Username updated successfully.",
            "username": username
        })

    except IntegrityError:
        return jsonify({
            "success": False,
            "message": "That username is already taken."
        }), 409

    except Error as error:
        print("Username update error:", error)
        return database_error()

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# LOGOUT
# ==========================================

@app.route("/api/logout", methods=["POST"])
def logout():

    session.clear()

    return jsonify({
        "success": True,
        "message": "Logged out successfully."
    })


# ==========================================
# SETTINGS - GET USER PREFERENCES
# ==========================================

@app.route("/api/settings", methods=["GET"])
@login_required
def get_settings():

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT settings
            FROM users
            WHERE user_id = %s
            """,
            (session["user_id"],)
        )

        user = cursor.fetchone()

        if not user:
            return jsonify({
                "success": False,
                "message": "Account not found."
            }), 404

        settings = normalize_settings(user["settings"])

        # Save defaults for accounts with NULL settings.
        if user["settings"] is None:
            cursor.execute(
                """
                UPDATE users
                SET settings = %s
                WHERE user_id = %s
                """,
                (json.dumps(settings), session["user_id"])
            )
            connection.commit()

        return jsonify({
            "success": True,
            "settings": settings
        })

    except Error as error:
        print("Settings retrieval error:", error)
        return database_error()

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# SETTINGS - UPDATE USER PREFERENCES
# ==========================================

@app.route("/api/settings", methods=["PUT"])
@login_required
def update_settings():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "message": "Invalid settings information."
        }), 400

    # Only accept the two supported settings.
    if set(data.keys()) - {"theme", "browser_notifications"}:
        return jsonify({
            "success": False,
            "message": "Unsupported settings were provided."
        }), 400

    if not data:
        return jsonify({
            "success": False,
            "message": "No settings were provided."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT settings
            FROM users
            WHERE user_id = %s
            """,
            (session["user_id"],)
        )

        user = cursor.fetchone()

        if not user:
            return jsonify({
                "success": False,
                "message": "Account not found."
            }), 404

        current_settings = normalize_settings(user["settings"])

        # Validate theme.
        if "theme" in data:
            if data["theme"] not in ("light", "dark"):
                return jsonify({
                    "success": False,
                    "message": "Theme must be light or dark."
                }), 400

            current_settings["theme"] = data["theme"]

        # Validate browser notification preference.
        if "browser_notifications" in data:
            if not isinstance(data["browser_notifications"], bool):
                return jsonify({
                    "success": False,
                    "message": "Notification preference must be true or false."
                }), 400

            current_settings["browser_notifications"] = (
                data["browser_notifications"]
            )

        cursor.execute(
            """
            UPDATE users
            SET settings = %s
            WHERE user_id = %s
            """,
            (
                json.dumps(current_settings),
                session["user_id"]
            )
        )

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Settings saved successfully.",
            "settings": current_settings
        })

    except Error as error:
        print("Settings update error:", error)
        return database_error()

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# VALIDATE TASK DATA
# ==========================================

def validate_task(data):

    task_name = data.get("task_name")
    subject = data.get("subject")
    difficulty = data.get("difficulty")
    estimated_time = data.get("estimated_time")
    deadline = data.get("deadline")

    if not isinstance(task_name, str):
        return None

    task_name = task_name.strip()

    if not task_name or len(task_name) > 255:
        return None

    if subject not in SUBJECTS:
        return None

    if difficulty not in DIFFICULTIES:
        return None

    if (
        isinstance(estimated_time, bool)
        or not isinstance(estimated_time, int)
        or estimated_time <= 0
    ):
        return None

    if deadline in ("", None):
        deadline = None

    elif isinstance(deadline, str):
        try:
            deadline = date.fromisoformat(deadline)
        except ValueError:
            return None

    else:
        return None

    return (
        task_name,
        subject,
        difficulty,
        estimated_time,
        deadline
    )


# ==========================================
# GET ALL TASKS
# ==========================================

@app.route("/api/tasks", methods=["GET"])
@login_required
def get_tasks():

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT task_id, task_name, subject, difficulty,
                   estimated_time, deadline, completed, created_at
            FROM tasks
            WHERE user_id = %s
            ORDER BY created_at DESC
            """,
            (session["user_id"],)
        )

        tasks = cursor.fetchall()

        for task in tasks:
            task["deadline"] = (
                task["deadline"].isoformat()
                if task["deadline"] else None
            )

            task["created_at"] = (
                task["created_at"].isoformat()
                if task["created_at"] else None
            )

            task["completed"] = bool(task["completed"])

        return jsonify({
            "success": True,
            "tasks": tasks
        })

    except Error as error:
        print("Task retrieval error:", error)
        return database_error()

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# ADD TASK
# ==========================================

@app.route("/api/tasks", methods=["POST"])
@login_required
def add_task():

    data = request.get_json(silent=True) or {}
    task = validate_task(data)

    if not task:
        return jsonify({
            "success": False,
            "message": "Invalid task information."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO tasks
            (user_id, task_name, subject, difficulty,
             estimated_time, deadline)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (session["user_id"], *task)
        )

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Task added successfully.",
            "task_id": cursor.lastrowid
        }), 201

    except Error as error:
        print("Task creation error:", error)
        return database_error()

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# UPDATE TASK
# ==========================================

@app.route("/api/tasks/<int:task_id>", methods=["PUT"])
@login_required
def update_task(task_id):

    data = request.get_json(silent=True) or {}
    task = validate_task(data)

    if not task:
        return jsonify({
            "success": False,
            "message": "Invalid task information."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE tasks
            SET task_name = %s,
                subject = %s,
                difficulty = %s,
                estimated_time = %s,
                deadline = %s
            WHERE task_id = %s AND user_id = %s
            """,
            (*task, task_id, session["user_id"])
        )

        connection.commit()

        if cursor.rowcount == 0:
            cursor.execute(
                """
                SELECT task_id FROM tasks
                WHERE task_id = %s AND user_id = %s
                """,
                (task_id, session["user_id"])
            )

            if not cursor.fetchone():
                return jsonify({
                    "success": False,
                    "message": "Task not found."
                }), 404

        return jsonify({
            "success": True,
            "message": "Task updated successfully."
        })

    except Error as error:
        print("Task update error:", error)
        return database_error()

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# MARK TASK COMPLETED / PENDING
# ==========================================

@app.route("/api/tasks/<int:task_id>/complete", methods=["PATCH"])
@login_required
def complete_task(task_id):

    data = request.get_json(silent=True) or {}
    completed = data.get("completed")

    if not isinstance(completed, bool):
        return jsonify({
            "success": False,
            "message": "A valid completion status is required."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE tasks
            SET completed = %s
            WHERE task_id = %s AND user_id = %s
            """,
            (completed, task_id, session["user_id"])
        )

        connection.commit()

        if cursor.rowcount == 0:
            cursor.execute(
                """
                SELECT task_id FROM tasks
                WHERE task_id = %s AND user_id = %s
                """,
                (task_id, session["user_id"])
            )

            if not cursor.fetchone():
                return jsonify({
                    "success": False,
                    "message": "Task not found."
                }), 404

        return jsonify({
            "success": True,
            "message": "Task status updated."
        })

    except Error as error:
        print("Task completion error:", error)
        return database_error()

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# DELETE TASK
# ==========================================

@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
@login_required
def delete_task(task_id):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            DELETE FROM tasks
            WHERE task_id = %s AND user_id = %s
            """,
            (task_id, session["user_id"])
        )

        connection.commit()

        if cursor.rowcount == 0:
            return jsonify({
                "success": False,
                "message": "Task not found."
            }), 404

        return jsonify({
            "success": True,
            "message": "Task deleted successfully."
        })

    except Error as error:
        print("Task deletion error:", error)
        return database_error()

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# DASHBOARD STATISTICS AND ANALYTICS
# ==========================================

@app.route("/api/dashboard")
@login_required
def dashboard():

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        user_id = session["user_id"]

        # --------------------------------------
        # OVERALL STATISTICS
        # --------------------------------------

        cursor.execute(
            """
            SELECT
                COUNT(*) AS total_tasks,
                COALESCE(SUM(completed = TRUE), 0)
                    AS completed_tasks,
                COALESCE(SUM(completed = FALSE), 0)
                    AS pending_tasks,
                COALESCE(SUM(estimated_time), 0)
                    AS total_minutes
            FROM tasks
            WHERE user_id = %s
            """,
            (user_id,)
        )

        statistics = cursor.fetchone()

        total = int(statistics["total_tasks"])
        completed = int(statistics["completed_tasks"])
        pending = int(statistics["pending_tasks"])
        total_minutes = int(statistics["total_minutes"])

        progress = (
            round((completed / total) * 100, 2)
            if total else 0
        )

        # --------------------------------------
        # SUBJECT-WISE DISTRIBUTION
        # --------------------------------------

        cursor.execute(
            """
            SELECT
                subject,
                COUNT(*) AS total_tasks,
                COALESCE(SUM(completed = TRUE), 0)
                    AS completed_tasks,
                COALESCE(SUM(completed = FALSE), 0)
                    AS pending_tasks,
                COALESCE(SUM(estimated_time), 0)
                    AS total_minutes
            FROM tasks
            WHERE user_id = %s
            GROUP BY subject
            ORDER BY total_tasks DESC, subject ASC
            """,
            (user_id,)
        )

        subject_distribution = [
            {
                "subject": row["subject"],
                "total_tasks": int(row["total_tasks"]),
                "completed_tasks": int(row["completed_tasks"]),
                "pending_tasks": int(row["pending_tasks"]),
                "total_minutes": int(row["total_minutes"])
            }
            for row in cursor.fetchall()
        ]

        # --------------------------------------
        # DIFFICULTY DISTRIBUTION
        # --------------------------------------

        cursor.execute(
            """
            SELECT
                difficulty,
                COUNT(*) AS total_tasks
            FROM tasks
            WHERE user_id = %s
            GROUP BY difficulty
            """,
            (user_id,)
        )

        difficulty_rows = cursor.fetchall()

        difficulty_counts = {
            "Easy": 0,
            "Medium": 0,
            "Hard": 0
        }

        for row in difficulty_rows:
            difficulty_counts[row["difficulty"]] = int(
                row["total_tasks"]
            )

        # --------------------------------------
        # FINAL RESPONSE
        # --------------------------------------

        return jsonify({
            "success": True,

            "statistics": {
                "total_tasks": total,
                "completed_tasks": completed,
                "pending_tasks": pending,
                "total_minutes": total_minutes,
                "total_hours": round(total_minutes / 60, 2),
                "progress": progress
            },

            "completion": {
                "completed": completed,
                "pending": pending
            },

            "subject_distribution": subject_distribution,

            "difficulty_distribution": difficulty_counts
        })

    except Error as error:
        print("Dashboard analytics error:", error)
        return database_error()

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# START SERVER
# ==========================================

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
