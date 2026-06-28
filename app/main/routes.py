from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from app.extensions import db
from app.models import AudioJob
from app.utils import is_valid_email, password_strength

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def landing():
    return render_template("landing.html")


@main_bp.route("/dashboard")
@login_required
def dashboard():
    jobs = current_user.files.order_by(AudioJob.created_at.desc())

    encoded_count = jobs.filter_by(action="encode").count()
    decoded_count = jobs.filter_by(action="decode").count()
    recent_jobs = jobs.limit(6).all()

    return render_template(
        "dashboard.html",
        encoded_count=encoded_count,
        decoded_count=decoded_count,
        recent_jobs=recent_jobs,
    )


@main_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        form_type = request.form.get("form_type")

        if form_type == "details":
            full_name = request.form.get("full_name", "").strip()
            email = request.form.get("email", "").strip().lower()

            if not full_name:
                flash("Full name cannot be empty.", "error")
            elif not is_valid_email(email):
                flash("Enter a valid email address.", "error")
            else:
                current_user.full_name = full_name
                current_user.email = email
                db.session.commit()
                flash("Profile updated.", "success")

        elif form_type == "password":
            current_password = request.form.get("current_password", "")
            new_password = request.form.get("new_password", "")
            confirm_password = request.form.get("confirm_password", "")

            if not current_user.check_password(current_password):
                flash("Current password is incorrect.", "error")
            elif new_password != confirm_password:
                flash("New passwords do not match.", "error")
            elif not password_strength(new_password)["is_strong_enough"]:
                flash("New password is too weak. Use 8+ characters with upper, lower case letters and a number.", "error")
            else:
                current_user.set_password(new_password)
                db.session.commit()
                flash("Password changed.", "success")

        return redirect(url_for("main.profile"))

    return render_template("profile.html")


@main_bp.route("/about")
def about():
    return render_template("about.html")


@main_bp.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        message = request.form.get("message", "").strip()

        if not name or not is_valid_email(email) or not message:
            flash("Please fill in your name, a valid email, and a message.", "error")
        else:
            # Demo project: there is no mail server wired up, so the
            # message is simply logged. Swap this for a real mail send
            # (e.g. Flask-Mail) in production.
            print(f"[contact form] {name} <{email}>: {message}")
            flash("Message sent. Thanks for reaching out!", "success")
            return redirect(url_for("main.contact"))

    return render_template("contact.html")
