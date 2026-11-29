import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename

from extensions import db
from models import Student, Subject, Score, log_action

main_bp = Blueprint("main", __name__)


def allowed_image(filename):
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext in current_app.config["ALLOWED_IMAGE_EXTENSIONS"]


def save_image(file_storage, folder):
    if not file_storage or file_storage.filename == "":
        return None
    if not allowed_image(file_storage.filename):
        flash("Image must be png, jpg, jpeg, gif or webp.", "error")
        return None
    os.makedirs(folder, exist_ok=True)
    safe_name = secure_filename(file_storage.filename)
    unique_name = f"{current_user.id}_{int(os.urandom(4).hex(), 16)}_{safe_name}"
    file_storage.save(os.path.join(folder, unique_name))
    return unique_name


def grade_for(pct):
    if pct >= 70:
        return "A", True
    if pct >= 60:
        return "B", True
    if pct >= 50:
        return "C", True
    if pct >= 45:
        return "D", False
    return "F", False


@main_bp.route("/")
@login_required
def dashboard():
    student_count = Student.query.filter_by(user_id=current_user.id).count()
    subject_count = Subject.query.filter_by(user_id=current_user.id).count()
    return render_template("dashboard.html", student_count=student_count, subject_count=subject_count)


# ---------- Subjects ----------

@main_bp.route("/subjects", methods=["GET", "POST"])
@login_required
def subjects():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        max_score = request.form.get("max_score", "100")
        try:
            max_score = float(max_score)
        except ValueError:
            max_score = 100
        if name:
            subj = Subject(user_id=current_user.id, name=name, max_score=max_score)
            db.session.add(subj)
            db.session.commit()
            log_action("added_subject", name)
        return redirect(url_for("main.subjects"))

    subs = Subject.query.filter_by(user_id=current_user.id).all()
    return render_template("subjects.html", subjects=subs)


@main_bp.route("/subjects/<int:subject_id>/delete", methods=["POST"])
@login_required
def delete_subject(subject_id):
    subj = Subject.query.filter_by(id=subject_id, user_id=current_user.id).first_or_404()
    name = subj.name
    db.session.delete(subj)
    db.session.commit()
    log_action("deleted_subject", name)
    return redirect(url_for("main.subjects"))


# ---------- Students ----------

@main_bp.route("/students", methods=["GET", "POST"])
@login_required
def students():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        level_class = request.form.get("level_class", "").strip()
        reg_number = request.form.get("reg_number", "").strip()
        photo = request.files.get("photo")

        if name:
            photo_filename = save_image(photo, current_app.config["STUDENT_PHOTO_FOLDER"])
            student = Student(
                user_id=current_user.id,
                name=name,
                level_class=level_class,
                reg_number=reg_number or None,
                photo_filename=photo_filename,
            )
            db.session.add(student)
            db.session.commit()
            log_action("added_student", name)
        return redirect(url_for("main.students"))

    all_students = Student.query.filter_by(user_id=current_user.id).order_by(Student.created_at.desc()).all()
    return render_template("students.html", students=all_students)


@main_bp.route("/students/<int:student_id>/delete", methods=["POST"])
@login_required
def delete_student(student_id):
    student = Student.query.filter_by(id=student_id, user_id=current_user.id).first_or_404()
    name = student.name
    db.session.delete(student)
    db.session.commit()
    log_action("deleted_student", name)
    return redirect(url_for("main.students"))


@main_bp.route("/students/<int:student_id>/scores", methods=["GET", "POST"])
@login_required
def student_scores(student_id):
    student = Student.query.filter_by(id=student_id, user_id=current_user.id).first_or_404()
    subs = Subject.query.filter_by(user_id=current_user.id).all()

    if request.method == "POST":
        for subj in subs:
            raw = request.form.get(f"score_{subj.id}", "").strip()
            score_row = Score.query.filter_by(student_id=student.id, subject_id=subj.id).first()
            if raw == "":
                value = None
            else:
                try:
                    value = float(raw)
                except ValueError:
                    value = None
            if score_row:
                score_row.value = value
            else:
                db.session.add(Score(student_id=student.id, subject_id=subj.id, value=value))
        student.remark = request.form.get("remark", "")
        reg_number = request.form.get("reg_number", "").strip()
        student.reg_number = reg_number or None
        db.session.commit()
        flash("Scores saved.", "ok")
        return redirect(url_for("main.student_scores", student_id=student.id))

    existing = {s.subject_id: s.value for s in Score.query.filter_by(student_id=student.id).all()}
    return render_template("student_form.html", student=student, subjects=subs, existing=existing)


# ---------- School settings ----------

@main_bp.route("/school", methods=["GET", "POST"])
@login_required
def school_settings():
    if request.method == "POST":
        current_user.school_name = request.form.get("school_name", current_user.school_name).strip()
        badge = request.files.get("badge")
        new_badge = save_image(badge, current_app.config["BADGE_FOLDER"])
        if new_badge:
            current_user.badge_filename = new_badge

        watermark = request.files.get("watermark")
        new_watermark = save_image(watermark, current_app.config["WATERMARK_FOLDER"])
        if new_watermark:
            current_user.watermark_filename = new_watermark
        if request.form.get("remove_watermark") == "1":
            current_user.watermark_filename = None

        watermark_text = request.form.get("watermark_text", "").strip()
        if request.form.get("remove_watermark_text") == "1":
            current_user.watermark_text = None
        elif watermark_text:
            current_user.watermark_text = watermark_text

        db.session.commit()
        flash("School settings updated.", "ok")
        return redirect(url_for("main.school_settings"))

    return render_template("school_settings.html")


# ---------- Report card ----------

@main_bp.route("/report/<int:student_id>")
@login_required
def report_card(student_id):
    student = Student.query.filter_by(id=student_id, user_id=current_user.id).first_or_404()
    subs = Subject.query.filter_by(user_id=current_user.id).all()
    scores = {s.subject_id: s.value for s in Score.query.filter_by(student_id=student.id).all()}

    rows = []
    scored_pcts = []
    for subj in subs:
        value = scores.get(subj.id)
        pct = (value / subj.max_score) * 100 if value is not None and subj.max_score else None
        letter, good = grade_for(pct) if pct is not None else (None, None)
        rows.append({"subject": subj, "value": value, "pct": pct, "letter": letter, "good": good})
        if pct is not None:
            scored_pcts.append(pct)

    avg_pct = sum(scored_pcts) / len(scored_pcts) if scored_pcts else None
    overall_letter, overall_good = grade_for(avg_pct) if avg_pct is not None else (None, None)

    log_action("generated_report", student.name)

    return render_template(
        "report_card.html",
        student=student,
        rows=rows,
        avg_pct=avg_pct,
        overall_letter=overall_letter,
        overall_good=overall_good,
        scored_count=len(scored_pcts),
        total_count=len(subs),
    )
