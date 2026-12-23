import os
import sys
from dotenv import load_dotenv

load_dotenv()


def _runtime_base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-me")
    SEND_FILE_MAX_AGE_DEFAULT = 86400

    # Database (mysql | sqlite | auto)
    DB_ENGINE = os.getenv("DB_ENGINE", "mysql").lower()
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "pressly_laundry_db")
    SQLITE_PATH = os.getenv(
        "SQLITE_PATH",
        os.path.join(_runtime_base_dir(), "pressly_laundry.db"),
    )

    # File Uploads
    BASE_DIR = _runtime_base_dir()
    UPLOAD_FOLDER = os.path.join(BASE_DIR, os.getenv("UPLOAD_FOLDER", "app/static/uploads/proofs"))
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH_MB", "5")) * 1024 * 1024
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

    # Notifications
    NOTIFICATION_ADAPTER = os.getenv("NOTIFICATION_ADAPTER", "local_mock")
    WHATSAPP_WEBHOOK_URL = os.getenv("WHATSAPP_WEBHOOK_URL", "")
