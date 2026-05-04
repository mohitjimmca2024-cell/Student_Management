import os
import sqlite3
from functools import wraps

from flask import Flask, flash, g, redirect, render_template, request, session, url_for

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "simple-dev-secret-key")
app.config["DATABASE"] = os.path.join(app.root_path, "students.db")

ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")
CLASSES = ["4th", "5th", "6th", "7th", "8th"]


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@app.teardown_appcontext
def teardown_db(_error):
    close_db(_error)


def init_db():
    db = get_db()
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_no TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            class_name TEXT NOT NULL,
            age INTEGER NOT NULL,
            email TEXT,
            maths_marks INTEGER NOT NULL DEFAULT 0,
            science_marks INTEGER NOT NULL DEFAULT 0,
            english_marks INTEGER NOT NULL DEFAULT 0
        )
        """
    )

    # Lightweight migration for existing DBs created before marks were added.
    existing_columns = {
        row["name"] for row in db.execute("PRAGMA table_info(students)").fetchall()
    }
    if "maths_marks" not in existing_columns:
        db.execute("ALTER TABLE students ADD COLUMN maths_marks INTEGER NOT NULL DEFAULT 0")
    if "science_marks" not in existing_columns:
        db.execute(
            "ALTER TABLE students ADD COLUMN science_marks INTEGER NOT NULL DEFAULT 0"
        )
    if "english_marks" not in existing_columns:
        db.execute(
            "ALTER TABLE students ADD COLUMN english_marks INTEGER NOT NULL DEFAULT 0"
        )

    db.commit()


def parse_marks(raw_value, subject_name):
    marks = int(raw_value)
    if marks < 0 or marks > 100:
        raise ValueError(f"{subject_name} marks must be between 0 and 100.")
    return marks


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not session.get("is_admin"):
            flash("Please log in as admin first.", "warning")
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)

    return wrapped_view


@app.before_request
def ensure_db_ready():
    init_db()


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["is_admin"] = True
            flash("Welcome, Admin!", "success")
            return redirect(url_for("admin_dashboard"))

        flash("Invalid admin credentials.", "error")

    return render_template("admin_login.html")


@app.route("/admin/logout")
@login_required
def admin_logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))


@app.route("/admin/dashboard")
@login_required
def admin_dashboard():
    query = request.args.get("q", "").strip()
    db = get_db()

    if query:
        students = db.execute(
            """
            SELECT * FROM students
            WHERE roll_no LIKE ? OR name LIKE ? OR class_name LIKE ? OR email LIKE ?
            ORDER BY id DESC
            """,
            (f"%{query}%", f"%{query}%", f"%{query}%", f"%{query}%"),
        ).fetchall()
    else:
        students = db.execute("SELECT * FROM students ORDER BY id DESC").fetchall()

    return render_template("admin_dashboard.html", students=students, query=query)


@app.route("/admin/add", methods=["GET", "POST"])
@login_required
def add_student():
    if request.method == "POST":
        roll_no = request.form.get("roll_no", "").strip()
        name = request.form.get("name", "").strip()
        class_name = request.form.get("class_name", "").strip()
        age = request.form.get("age", "").strip()
        email = request.form.get("email", "").strip()
        maths_marks = request.form.get("maths_marks", "").strip()
        science_marks = request.form.get("science_marks", "").strip()
        english_marks = request.form.get("english_marks", "").strip()

        if not roll_no or not name or not class_name or not age:
            flash("Roll No, Name, Class, and Age are required.", "error")
            return render_template(
                "student_form.html", mode="Add", student=request.form, classes=CLASSES
            )

        if class_name not in CLASSES:
            flash("Please select a valid class between 4th and 8th.", "error")
            return render_template(
                "student_form.html", mode="Add", student=request.form, classes=CLASSES
            )

        db = get_db()
        try:
            parsed_maths = parse_marks(maths_marks, "Maths")
            parsed_science = parse_marks(science_marks, "Science")
            parsed_english = parse_marks(english_marks, "English")

            db.execute(
                """
                INSERT INTO students (
                    roll_no, name, class_name, age, email,
                    maths_marks, science_marks, english_marks
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    roll_no,
                    name,
                    class_name,
                    int(age),
                    email,
                    parsed_maths,
                    parsed_science,
                    parsed_english,
                ),
            )
            db.commit()
            flash("Student record added successfully.", "success")
            return redirect(url_for("admin_dashboard"))
        except ValueError:
            flash(
                "Age and marks must be valid numbers, and marks should be 0 to 100.",
                "error",
            )
        except sqlite3.IntegrityError:
            flash("Roll number already exists.", "error")

    return render_template("student_form.html", mode="Add", student={}, classes=CLASSES)


@app.route("/admin/edit/<int:student_id>", methods=["GET", "POST"])
@login_required
def edit_student(student_id):
    db = get_db()
    student_row = db.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()

    if student_row is None:
        flash("Student not found.", "error")
        return redirect(url_for("admin_dashboard"))

    student = dict(student_row)

    if request.method == "POST":
        roll_no = request.form.get("roll_no", "").strip()
        name = request.form.get("name", "").strip()
        class_name = request.form.get("class_name", "").strip()
        age = request.form.get("age", "").strip()
        email = request.form.get("email", "").strip()
        maths_marks = request.form.get("maths_marks", "").strip()
        science_marks = request.form.get("science_marks", "").strip()
        english_marks = request.form.get("english_marks", "").strip()

        if not roll_no or not name or not class_name or not age:
            flash("Roll No, Name, Class, and Age are required.", "error")
            return render_template(
                "student_form.html", mode="Edit", student=request.form, classes=CLASSES
            )

        if class_name not in CLASSES:
            flash("Please select a valid class between 4th and 8th.", "error")
            return render_template(
                "student_form.html", mode="Edit", student=request.form, classes=CLASSES
            )

        try:
            parsed_maths = parse_marks(maths_marks, "Maths")
            parsed_science = parse_marks(science_marks, "Science")
            parsed_english = parse_marks(english_marks, "English")

            db.execute(
                """
                UPDATE students
                SET roll_no = ?, name = ?, class_name = ?, age = ?, email = ?,
                    maths_marks = ?, science_marks = ?, english_marks = ?
                WHERE id = ?
                """,
                (
                    roll_no,
                    name,
                    class_name,
                    int(age),
                    email,
                    parsed_maths,
                    parsed_science,
                    parsed_english,
                    student_id,
                ),
            )
            db.commit()
            flash("Student record updated successfully.", "success")
            return redirect(url_for("admin_dashboard"))
        except ValueError:
            flash(
                "Age and marks must be valid numbers, and marks should be 0 to 100.",
                "error",
            )
        except sqlite3.IntegrityError:
            flash("Roll number already exists.", "error")

    return render_template(
        "student_form.html", mode="Edit", student=student, classes=CLASSES
    )


@app.route("/admin/delete/<int:student_id>", methods=["POST"])
@login_required
def delete_student(student_id):
    db = get_db()
    db.execute("DELETE FROM students WHERE id = ?", (student_id,))
    db.commit()
    flash("Student record deleted.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/student", methods=["GET", "POST"])
def student_lookup():
    student = None
    searched_roll = ""
    searched_class = ""

    if request.method == "POST":
        searched_roll = request.form.get("roll_no", "").strip()
        searched_class = request.form.get("class_name", "").strip()
        if searched_roll and searched_class in CLASSES:
            student = get_db().execute(
                "SELECT * FROM students WHERE roll_no = ? AND class_name = ?",
                (searched_roll, searched_class),
            ).fetchone()
        elif searched_class and searched_class not in CLASSES:
            flash("Please select a valid class.", "error")

    return render_template(
        "student_lookup.html",
        student=student,
        searched_roll=searched_roll,
        searched_class=searched_class,
        classes=CLASSES,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
