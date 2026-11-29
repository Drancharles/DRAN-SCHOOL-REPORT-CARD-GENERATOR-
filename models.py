from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    school_name = db.Column(db.String(150), default="My School")
    badge_filename = db.Column(db.String(255), nullable=True)
    watermark_filename = db.Column(db.String(255), nullable=True)
    watermark_text = db.Column(db.String(80), nullable=True)
    contact_info = db.Column(db.String(150), nullable=True)  # phone/email so admin can reach them if they forget their login
    is_admin = db.Column(db.Boolean, default=False)
    is_suspended = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    students = db.relationship("Student", backref="owner", lazy=True, cascade="all, delete-orphan")
    subjects = db.relationship("Subject", backref="owner", lazy=True, cascade="all, delete-orphan")

    def set_password(self, raw_password):
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password_hash, raw_password)


class RegistrationCode(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(40), unique=True, nullable=False)
    is_used = db.Column(db.Boolean, default=False)
    used_by_user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    used_at = db.Column(db.DateTime, nullable=True)

    used_by = db.relationship("User")


class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    level_class = db.Column(db.String(80))
    reg_number = db.Column(db.String(60), nullable=True)
    photo_filename = db.Column(db.String(255), nullable=True)
    remark = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    scores = db.relationship("Score", backref="student", lazy=True, cascade="all, delete-orphan")


class Subject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    max_score = db.Column(db.Float, default=100)

    scores = db.relationship("Score", backref="subject", lazy=True, cascade="all, delete-orphan")


class Score(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subject.id"), nullable=False)
    value = db.Column(db.Float, nullable=True)

    __table_args__ = (db.UniqueConstraint("student_id", "subject_id", name="uq_student_subject"),)


class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    username = db.Column(db.String(80))
    action = db.Column(db.String(50))     # registered, login, logout, added_student, deleted_student,
                                           # added_subject, deleted_subject, generated_report, generated_code
    detail = db.Column(db.String(255))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)


def log_action(action, detail="", user=None):
    from flask_login import current_user
    actor = user or (current_user if current_user and current_user.is_authenticated else None)
    entry = AuditLog(
        user_id=actor.id if actor else None,
        username=actor.username if actor else "anonymous",
        action=action,
        detail=detail,
    )
    db.session.add(entry)
    db.session.commit()
