
from flask import Flask, render_template, request, redirect, session
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from database import create_table

app = Flask(__name__, template_folder=".", static_folder=".")
app.secret_key = "career_portal_secret"

# Create database tables
create_table()


# Database connection
def get_db():
    return sqlite3.connect("database.db")


# HOME PAGE
@app.route("/")
def home():
    return render_template("index.html")


# USER REGISTRATION
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])

        conn = get_db()

        try:
            conn.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, password)
            )
            conn.commit()

        except sqlite3.IntegrityError:
            conn.close()
            return "Email already registered!"

        conn.close()

        return "Registration successful!"

    return render_template("register.html")


# USER LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = get_db()

        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        conn.close()

        if user and check_password_hash(user[3], password):

            session["user_id"] = user[0]
            session["name"] = user[1]

            return "Login successful! Welcome " + user[1]

        return "Invalid email or password!"

    return render_template("login.html")


# LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


# ADD JOB
@app.route("/add_job", methods=["GET", "POST"])
def add_job():

    if request.method == "POST":

        title = request.form["title"]
        company = request.form["company"]
        location = request.form["location"]
        description = request.form["description"]

        conn = get_db()

        conn.execute(
            """INSERT INTO jobs
            (title, company, location, description)
            VALUES (?, ?, ?, ?)""",
            (title, company, location, description)
        )

        conn.commit()
        conn.close()

        return "Job added successfully!"

    return render_template("add_job.html")


# DISPLAY AVAILABLE JOBS
@app.route("/jobs")
def jobs():

    conn = get_db()

    job_list = conn.execute(
        "SELECT * FROM jobs"
    ).fetchall()

    conn.close()

    return render_template("jobs.html", jobs=job_list)


@app.route("/apply/<int:job_id>", methods=["POST"])
def apply_job(job_id):

    if "user_id" not in session:
        return redirect("/login")

    conn = get_db()

    job = conn.execute(
        "SELECT id FROM jobs WHERE id = ?", (job_id,)
    ).fetchone()

    if not job:
        conn.close()
        return "Job not found!", 404

    existing = conn.execute(
        "SELECT id FROM applications WHERE user_id=? AND job_id=?",
        (session["user_id"], job_id)
    ).fetchone()

    if existing:
        conn.close()
        return "You have already applied for this job!"

    conn.execute(
        "INSERT INTO applications (user_id, job_id) VALUES (?, ?)",
        (session["user_id"], job_id)
    )

    conn.commit()
    conn.close()

    return "Application submitted successfully!"

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect("/login")

    conn = get_db()

    applications = conn.execute("""
        SELECT jobs.title, jobs.company, jobs.location,
               applications.status
        FROM applications
        JOIN jobs ON applications.job_id = jobs.id
        WHERE applications.user_id = ?
    """, (session["user_id"],)).fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        applications=applications
    )

# RUN APPLICATION
if __name__ == "__main__":
    app.run(debug=True)
