import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dran-dev-secret-change-me")

    # Use DATABASE_URL if set (e.g. Render Postgres); otherwise fall back to local SQLite.
    # NOTE: Render's free web service disk is ephemeral — SQLite data will reset on
    # redeploy/restart unless you attach a persistent disk or use a managed database.
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'instance', 'dran.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
    BADGE_FOLDER = os.path.join(UPLOAD_FOLDER, "badges")
    WATERMARK_FOLDER = os.path.join(UPLOAD_FOLDER, "watermarks")
    STUDENT_PHOTO_FOLDER = os.path.join(UPLOAD_FOLDER, "students")
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB upload limit

    # Seeded admin account — change the password after your first login.
    ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "busagwa")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "112233")

    REGISTRATION_CODE_PREFIX = "BUS-"
