
"""Member 1 (FR-01, FR-02): Registration, Login and Logout."""

from flask import Blueprint, render_template, request, redirect, url_for, flash, session
import bcrypt
import re
from datetime import datetime, timedelta
from repositories.repository_factory import RepositoryFactory

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


# Login page
@auth_bp.route("/")
def index():
    return redirect(url_for("auth.login"))


# FR-01: Registration
@auth_bp.route("/register", methods=["GET", "POST"])
def register():

    user_repo = RepositoryFactory.get_repository("user")

    if request.method == "POST":

        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        currency = request.form.get("currency", "EGP")

        if not full_name or not email or not password:
            flash("All fields are required.", "error")
            return render_template("register.html")

        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            flash("Please enter a valid email.", "error")
            return render_template("register.html")

        if (
            len(password) < 8
            or not re.search(r"[A-Za-z]", password)
            or not re.search(r"\d", password)
        ):
            flash(
                "Password must be at least 8 characters and contain a letter and a number.",
                "error"
            )
            return render_template("register.html")

        if user_repo.get_by_email(email):
            flash("Email already exists.", "error")
            return render_template("register.html")

        password_hash = bcrypt.hashpw(
            password.encode("utf-8"),
            bcrypt.gensalt()
        ).decode("utf-8")

        user_data = {
            "full_name": full_name,
            "email": email,
            "password_hash": password_hash,
            "currency": currency,
            "avatar_path": "",
            "budget_month_start": 1,
            "notification_prefs": "{}",
            "failed_login_count": 0,
            "locked_until": "",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        user_repo.create(user_data)

        flash("Registration successful. Please login.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html")


# FR-02: Login
@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    user_repo = RepositoryFactory.get_repository("user")

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = user_repo.get_by_email(email)

        if not user:
            flash("Invalid email or password.", "error")
            return render_template("login.html")

        locked_until = user.get("locked_until", "")

        if locked_until:
            lock_time = datetime.strptime(
                locked_until, "%Y-%m-%d %H:%M:%S"
            )

            if datetime.now() < lock_time:
                flash("Account is locked. Try again later.", "error")
                return render_template("login.html")

            user_repo.update(user["user_id"], {
                "failed_login_count": 0,
                "locked_until": ""
            })

            user["failed_login_count"] = 0

        password_matches = bcrypt.checkpw(
            password.encode("utf-8"),
            user["password_hash"].encode("utf-8")
        )

        if not password_matches:

            failed_count = int(user.get("failed_login_count", 0)) + 1

            changes = {
                "failed_login_count": failed_count
            }

            if failed_count >= 5:
                lock_time = datetime.now() + timedelta(minutes=15)
                changes["locked_until"] = lock_time.strftime(
                    "%Y-%m-%d %H:%M:%S"
                )

                flash("Too many failed attempts. Account locked for 15 minutes.", "error")
            else:
                flash("Invalid email or password.", "error")

            user_repo.update(user["user_id"], changes)

            return render_template("login.html")

        # Successful login
        user_repo.update(user["user_id"], {
            "failed_login_count": 0,
            "locked_until": ""
        })

        session.clear()
        session.permanent = True
        session["user_id"] = user["user_id"]
        session["full_name"] = user["full_name"]

        flash("Login successful.", "success")
        return redirect(url_for("home"))

    return render_template("login.html")


# FR-02: Logout
@auth_bp.route("/logout")
def logout():

    session.clear()
    flash("You have been logged out.", "success")

    return redirect(url_for("auth.login"))
