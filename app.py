
from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.config["SECRET_KEY"] = "student-task-project-secret-key"
DATABASE = "student_tasks.db"


# Database connection
def get_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


# Create database tables
def init_db():
    connection = get_db()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            priority TEXT DEFAULT 'Medium',
            deadline TEXT,
            status TEXT DEFAULT 'Pending',
            student_id INTEGER NOT NULL,
            FOREIGN KEY(student_id) REFERENCES students(id)
        )
    """)

    connection.commit()
    connection.close()


# Login protection
def login_required(route):
    @wraps(route)
    def wrapper(*args, **kwargs):
        if "student_id" not in session:
            flash("Please login first.")
            return redirect(url_for("login"))
        return route(*args, **kwargs)
    return wrapper


# Dashboard
@app.route("/")
@login_required
def index():
    connection = get_db()

    tasks = connection.execute(
        "SELECT * FROM tasks WHERE student_id = ? ORDER BY id DESC",
        (session["student_id"],)
    ).fetchall()

    total = len(tasks)
    completed = sum(t["status"] == "Completed" for t in tasks)
    pending = sum(t["status"] == "Pending" for t in tasks)

    connection.close()

    return render_template(
        "index.html",
        tasks=tasks,
        total=total,
        completed=completed,
        pending=pending
    )


# Registration
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("All fields are required.")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for("register"))

        connection = get_db()

        try:
            connection.execute(
                "INSERT INTO students (name, email, password) VALUES (?, ?, ?)",
                (name, email, generate_password_hash(password))
            )
            connection.commit()
            flash("Registration successful. Please login.")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            flash("Email already registered.")
            return redirect(url_for("register"))

        finally:
            connection.close()

    return render_template("register.html")


# Login
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = get_db()

        student = connection.execute(
            "SELECT * FROM students WHERE email = ?", (email,)
        ).fetchone()

        connection.close()

        if student and check_password_hash(student["password"], password):
            session.clear()
            session["student_id"] = student["id"]
            session["student_name"] = student["name"]
            return redirect(url_for("index"))

        flash("Invalid email or password.")

    return render_template("login.html")


# Logout
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# Add task
@app.route("/add", methods=["POST"])
@login_required
def add_task():
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    priority = request.form.get("priority", "Medium")
    deadline = request.form.get("deadline", "")

    if not title:
        flash("Task title is required.")
        return redirect(url_for("index"))

    if priority not in ["Low", "Medium", "High"]:
        flash("Invalid priority.")
        return redirect(url_for("index"))

    if deadline:
        try:
            datetime.strptime(deadline, "%Y-%m-%d")
        except ValueError:
            flash("Invalid deadline.")
            return redirect(url_for("index"))

    connection = get_db()

    connection.execute("""
        INSERT INTO tasks
        (title, description, priority, deadline, student_id)
        VALUES (?, ?, ?, ?, ?)
    """, (title, description, priority, deadline,
          session["student_id"]))

    connection.commit()
    connection.close()

    flash("Task added successfully.")
    return redirect(url_for("index"))


# Complete task
@app.route("/complete/<int:task_id>")
@login_required
def complete_task(task_id):
    connection = get_db()

    connection.execute("""
        UPDATE tasks SET status = 'Completed'
        WHERE id = ? AND student_id = ?
    """, (task_id, session["student_id"]))

    connection.commit()
    connection.close()

    flash("Task completed successfully.")
    return redirect(url_for("index"))


# Delete task
@app.route("/delete/<int:task_id>")
@login_required
def delete_task(task_id):
    connection = get_db()

    connection.execute("""
        DELETE FROM tasks
        WHERE id = ? AND student_id = ?
    """, (task_id, session["student_id"]))

    connection.commit()
    connection.close()

    flash("Task deleted successfully.")
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
