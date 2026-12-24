import os
from dotenv import load_dotenv
load_dotenv()
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session
)
import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash, check_password_hash


# -------------------- FLASK CONFIGURATION --------------------

app = Flask(__name__)


app.secret_key = os.getenv("SECRET_KEY")


# -------------------- DATABASE CONNECTION --------------------


def get_db_connection():
    required = [
        "TIDB_HOST",
        "TIDB_USER",
        "TIDB_PASSWORD",
        "TIDB_DB_NAME",
        "CA_PATH"
    ]

    missing = [
        key for key in required
        if not os.getenv(key)
    ]

    if missing:
        raise RuntimeError(
            "Missing database environment variables: "
            + ", ".join(missing)
        )

    return mysql.connector.connect(
        host=os.getenv("TIDB_HOST"),
        user=os.getenv("TIDB_USER"),
        password=os.getenv("TIDB_PASSWORD"),
        database=os.getenv("TIDB_DB_NAME"),
        port=int(os.getenv("TIDB_PORT", "4000")),
        use_pure=True,
        ssl_ca=os.getenv("CA_PATH"),
        ssl_verify_cert=True,
        ssl_verify_identity=True
    )




# -------------------- HOME PAGE --------------------

@app.route("/")
def index():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    return render_template("index.html"))


# -------------------- REGISTER --------------------

@app.route("/register",methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        # Check required fields
        if not username or not email or not password:
            flash("Please fill in all required fields.", "error")
            return redirect(url_for("register"))

        # Check password confirmation
        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for("register"))

        # Check password length
        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return redirect(url_for("register"))

        db = None
        cursor = None

        try:
            db = get_db_connection()
            cursor = db.cursor()

            # Check whether username or email already exists
            cursor.execute(
                """
                SELECT id
                FROM users
                WHERE username = %s OR email = %s
                """,
                (username, email)
            )

            if cursor.fetchone():
                flash("Username or email already exists.", "error")
                return redirect(url_for("register"))

            # Hash the password before saving
            hashed_password = generate_password_hash(password)

            # Save new user
            cursor.execute(
                """
                INSERT INTO users (username, email, password)
                VALUES (%s, %s, %s)
                """,
                (username, email, hashed_password)
            )

            db.commit()

            flash("Registration successful! Please log in.", "success")
            return redirect(url_for("login"))

        except Error:
            app.logger.exception("Registration database error")

            if db is not None and db.is_connected():
                db.rollback()

            flash(
                "Registration failed. Check the VS Code terminal.",
                "error"
            )
            return redirect(url_for("register"))

        except Exception:
            app.logger.exception("Unexpected registration error")

            if db is not None and db.is_connected():
                db.rollback()

            flash("Something went wrong. Check the terminal.", "error")
            return redirect(url_for("register"))

        finally:
            if cursor is not None:
                cursor.close()

            if db is not None and db.is_connected():
                db.close()

    return render_template("register.html")


# -------------------- LOGIN --------------------

@app.route("/login",methods=["GET", "POST"])
def login():

    if request.method == "POST":

        # Supports a login form with name="email"
        # or name="username".
        login_id = (
            request.form.get("email", "").strip()
            or request.form.get("username", "").strip()
        )

        password = request.form.get("password", "")

        if not login_id or not password:
            flash("Please enter your email/username and password.", "error")
            return redirect(url_for("login"))

        db = None
        cursor = None

        try:
            db = get_db_connection()
            cursor = db.cursor(dictionary=True)

            # Login using username or email
            cursor.execute(
                """
                SELECT id, username, email, password
                FROM users
                WHERE username = %s OR email = %s
                """,
                (login_id, login_id)
            )

            user = cursor.fetchone()

            if user is None:
                flash("Invalid email/username or password.", "error")
                return redirect(url_for("login"))

            # Check hashed password
            if not check_password_hash(user["password"], password):
                flash("Invalid email/username or password.", "error")
                return redirect(url_for("login"))

            # Save login session
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]

            flash("Login successful!", "success")
            return redirect(url_for("dashboard"))

        except Error:
            app.logger.exception("Login database error")
            flash("Login failed. Check the VS Code terminal.", "error")
            return redirect(url_for("login"))

        finally:
            if cursor is not None:
                cursor.close()

            if db is not None and db.is_connected():
                db.close()

    return render_template("login.html")


# -------------------- LOGOUT --------------------

@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out.", "success")
    return redirect(url_for("login"))


# -------------------- DASHBOARD --------------------

@app.route("/dashboard")
def dashboard():

    # Check login
    if not session.get("user_id"):
        flash("Please log in first.", "error")
        return redirect(url_for("login"))

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    # Calculate total study time
    cursor.execute(
        """
        SELECT COALESCE(
            SUM(TIME_TO_SEC(TIMEDIFF(end_time, start_time))) / 3600,
            0
        ) AS total_hours
        FROM study_sessions
        WHERE user_id = %s
        """,
        (session["user_id"],)
    )

    result = cursor.fetchone()
    total_study_time = round(float(result["total_hours"]), 2)

    # Get today's saved study sessions
    cursor.execute(
        """
        SELECT
            subjects.subject_name,
            study_sessions.study_date,
            study_sessions.start_time,
            study_sessions.end_time
        FROM study_sessions
        JOIN subjects
            ON study_sessions.subject_id = subjects.id
        WHERE study_sessions.user_id = %s
          AND study_sessions.study_date >= CURDATE()
        ORDER BY 
        study_sessions.study_date,
        study_sessions.start_time
        """,
        (session["user_id"],)
    )

    today_sessions = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "dashboard.html",
        total_study_time=total_study_time,
        today_sessions=today_sessions
    )

@app.route("/settings")
def settings():
    return "Settings page is working!"

# -------------------- SUBJECTS --------------------

@app.route("/subjects", methods=["GET", "POST"])
def subjects():

    if not session.get("user_id"):
        return redirect(url_for("login"))

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":
        action = request.form.get("action")

        # Delete Subject
        if action == "delete":
            subject_id = request.form.get("subject_id")

            cursor.execute(
                "DELETE FROM subjects WHERE id = %s AND user_id = %s",
                (subject_id, session["user_id"])
            )
            db.commit()

        # Add Subject with Duplicate Prevention
        elif action == "add":
            subject_name = request.form.get("subject_name", "").strip()
            weekly_hours = request.form.get("weekly_hours", "").strip()

            if subject_name and weekly_hours:
                # Check whether this subject already exists
                cursor.execute(
                    """
                    SELECT id FROM subjects
                    WHERE user_id = %s
                    AND LOWER(subject_name) = LOWER(%s)
                    """,
                    (session["user_id"], subject_name)
                )

                existing_subject = cursor.fetchone()

                # Insert only if it is not a duplicate
                if existing_subject:
                    print("DUPLICATE SUBJECT DETECTED")
                    flash("This subject already exists!", "error")
                else:    
                    cursor.execute(
                        """
                        INSERT INTO subjects
                        (user_id, subject_name, weekly_hours)
                        VALUES (%s, %s, %s)
                        """,
                        (session["user_id"], subject_name, weekly_hours)
                    )
                    db.commit()

    # Fetch subjects for the logged-in user
    cursor.execute(
        """
        SELECT id, subject_name, weekly_hours
        FROM subjects
        WHERE user_id = %s
        """,
        (session["user_id"],)
    )

    subjects_list = cursor.fetchall()
    
    cursor.close()
    db.close()

    return render_template("subjects.html", subjects=subjects_list)

# -------------------- STUDY PLAN --------------------
@app.route("/study-plan", methods=["GET", "POST"])
def study_plan():

    # Check login
    if not session.get("user_id"):
        return redirect(url_for("login"))

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    # Add Study Session
    if request.method == "POST":

        subject_id = request.form.get("subject_id")
        study_date = request.form.get("study_date")
        start_time = request.form.get("start_time")
        end_time = request.form.get("end_time")

        if subject_id and study_date and start_time and end_time:

            # Verify that the subject belongs to this user
            cursor.execute(
                """
                SELECT id FROM subjects
                WHERE id = %s AND user_id = %s
                """,
                (subject_id, session["user_id"])
            )

            subject = cursor.fetchone()

            if subject:
                cursor.execute(
                    """
                    INSERT INTO study_sessions
                    (user_id, subject_id, study_date, start_time, end_time)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        session["user_id"],
                        subject_id,
                        study_date,
                        start_time,
                        end_time
                    )
                )

                db.commit()

    # Load saved subjects
    cursor.execute(
        """
        SELECT id, subject_name
        FROM subjects
        WHERE user_id = %s
        """,
        (session["user_id"],)
    )

    subjects = cursor.fetchall()
    print("SUBJECTS:", subjects)
    print("CURRENT USER ID:", session.get("user_id"))
    cursor.execute(
    """
    SELECT study_sessions.id,
           subjects.subject_name,
           study_sessions.study_date,
           study_sessions.start_time,
           study_sessions.end_time
    FROM study_sessions
    JOIN subjects
      ON study_sessions.subject_id = subjects.id
    WHERE study_sessions.user_id = %s
    ORDER BY study_sessions.study_date,
             study_sessions.start_time
    """,
    (session["user_id"],)
)
    study_sessions = cursor.fetchall()
    cursor.close()
    db.close()
    return render_template("study_plan.html", subjects=subjects, study_sessions=study_sessions)

# -------------------- TASKS --------------------

@app.route("/tasks")
def tasks():

    if not session.get("user_id"):
        return redirect(url_for("login"))

    return render_template("tasks.html")


# -------------------- GOALS --------------------

@app.route("/goals", methods=["GET", "POST"])
def goals():

    if not session.get("user_id"):
        return redirect(url_for("login"))

    if request.method == "POST":

        goal_name = request.form.get("goal-name", "").strip()
        target_hours = request.form.get("goal-target", "").strip()
        deadline = request.form.get("goal-deadline", "").strip()

        if not goal_name or not target_hours or not deadline:
            flash("Please fill in all goal fields.", "error")
            return redirect(url_for("goals"))

        # Temporary confirmation.
        # Goal saving to MySQL will be added separately.
        flash("Goal details received.", "success")
        app.logger.info(
            "Goal received: %s, target: %s, deadline: %s",
            goal_name,
            target_hours,
            deadline
        )

        return redirect(url_for("goals"))

    return render_template("goals.html")
# Database connection test
try:
    conn = get_db_connection()
    print("TiDB Cloud connected successfully!")
    conn.close()
except Exception as e:
    print("Database connection failed:", e)
# -------------------- START APPLICATION --------------------

if __name__ == "__main__":
    print("main condition is working")
    print("Starting Smart Study Planner...")
    app.run(
        host="127.0.0.1",
        port=5001,
        debug=True,
        use_reloader=False
    )
