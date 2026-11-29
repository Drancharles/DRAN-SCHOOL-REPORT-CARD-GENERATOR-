from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_user, logout_user, login_required, current_user

from extensions import db
from models import User, RegistrationCode, log_action

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            if user.is_suspended:
                flash("This account has been suspended. Contact the admin for help.", "error")
                return render_template("login.html")
            login_user(user)
            log_action("login", f"{username} signed in")
            return redirect(url_for("admin.dashboard") if user.is_admin else url_for("main.dashboard"))

        flash("Incorrect username or password.", "error")

    return render_template("login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        school_name = request.form.get("school_name", "").strip() or "My School"
        contact_info = request.form.get("contact_info", "").strip()
        code_value = request.form.get("code", "").strip().upper()

        if not username or not password:
            flash("Username and password are required.", "error")
            return render_template("register.html")

        if password != confirm:
            flash("Passwords do not match.", "error")
            return render_template("register.html")

        if User.query.filter_by(username=username).first():
            flash("That username is already taken.", "error")
            return render_template("register.html")

        prefix = current_app.config["REGISTRATION_CODE_PREFIX"]
        if not code_value.startswith(prefix):
            flash(f"Registration code must start with {prefix}", "error")
            return render_template("register.html")

        code = RegistrationCode.query.filter_by(code=code_value).first()
        if not code:
            flash("That registration code does not exist.", "error")
            return render_template("register.html")
        if code.is_used:
            flash("That registration code has already been used.", "error")
            return render_template("register.html")

        user = User(username=username, school_name=school_name, contact_info=contact_info)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()  # get user.id before committing

        from datetime import datetime
        code.is_used = True
        code.used_by_user_id = user.id
        code.used_at = datetime.utcnow()

        db.session.commit()
        log_action("registered", f"{username} registered with code {code_value}", user=user)

        flash("Account created — you can now sign in.", "ok")
        return redirect(url_for("auth.login"))

    return render_template("register.html")


@auth_bp.route("/logout")
@login_required
def logout():
    log_action("logout", f"{current_user.username} signed out")
    logout_user()
    return redirect(url_for("auth.login"))
