
"""Project settings shared by every part of BridgeBudget."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Secret key that signs the session cookie. Set a real value in production.
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")

# Where the app reads and writes its CSV files while running (not committed).
DATA_DIR = os.path.join(BASE_DIR, "data")

# Clean sample CSV files (committed). init_data.py copies them into DATA_DIR.
SEED_DIR = os.path.join(BASE_DIR, "seed")

# FR-02: the session ends after 30 minutes without activity.
SESSION_TIMEOUT_MINUTES = 30

# Development only.
DEV_USER_ID = 1

# Folder for uploaded profile pictures.
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")

# Folder and allowed extensions for expense receipts.
RECEIPTS_FOLDER = os.path.join(UPLOAD_FOLDER, "receipts")
ALLOWED_RECEIPT_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


class DevelopmentConfig:
    SECRET_KEY = SECRET_KEY
    DEBUG = True
    TESTING = False


class TestingConfig:
    SECRET_KEY = "test-secret-key"
    DEBUG = False
    TESTING = True


class ProductionConfig:
    SECRET_KEY = os.environ.get("SECRET_KEY")
    DEBUG = False
    TESTING = False

    @staticmethod
    def validate():
        if not ProductionConfig.SECRET_KEY:
            raise RuntimeError(
                "SECRET_KEY must be set in production."
            )
