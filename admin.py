import secrets
from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, abort
from flask_login import login_required, current_user

from extensions import db
from models import User, RegistrationCode, AuditLog, log_action

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            abort(403)
        return view(*args, **kwargs)
    return wrapped


@admin_bp.route("/")
@login_required
@admin_required
def dashboard():
    users = User.query.order_by(User.created_at.desc()).all()
    logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(200).all()
    codes = RegistrationCode.query.order_by(RegistrationCode.created_at.desc()).all()
    return render_template("admin_dashboard.html", users=users, logs=logs, codes=codes)


@admin_bp.route("/codes/generate", methods=["POST"])
@login_required
@admin_required
def generate_code():
    prefix = current_app.config["REGISTRATION_CODE_PREFIX"]
    new_code = f"{prefix}{secrets.token_hex(3).upper()}"
    db.session.add(RegistrationCode(code=new_code))
    db.session.commit()
    log_action("generated_code", new_code)
    flash(f"New registration code: {new_code}", "ok")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/codes/<int:code_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_code(code_id):
    code = RegistrationCode.query.get_or_404(code_id)
    if code.is_used:
        flash("Cannot delete a code that has already been used — it's part of the audit trail.", "error")
        return redirect(url_for("admin.dashboard"))
    db.session.delete(code)
    db.session.commit()
    log_action("deleted_code", code.code)
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/users/<int:user_id>/suspend", methods=["POST"])
@login_required
@admin_required
def suspend_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.is_admin:
        flash("Cannot suspend an admin account.", "error")
        return redirect(url_for("admin.dashboard"))
    user.is_suspended = True
    db.session.commit()
    log_action("suspended_user", user.username)
    flash(f"{user.username} has been suspended.", "ok")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/users/<int:user_id>/unsuspend", methods=["POST"])
@login_required
@admin_required
def unsuspend_user(user_id):
    user = User.query.get_or_404(user_id)
    user.is_suspended = False
    db.session.commit()
    log_action("unsuspended_user", user.username)
    flash(f"{user.username} has been reinstated.", "ok")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/users/<int:user_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.is_admin:
        flash("Cannot delete an admin account from here.", "error")
        return redirect(url_for("admin.dashboard"))
    username = user.username
    db.session.delete(user)
    db.session.commit()
    log_action("deleted_user", username)
    return redirect(url_for("admin.dashboard"))
