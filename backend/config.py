
import os
from pathlib import Path
from datetime import timedelta
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


# ==========================================
# FLASK SECRET KEY
# ==========================================

SECRET_KEY = os.getenv("SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY is missing from environment variables.")


# ==========================================
# ENVIRONMENT
# ==========================================

ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
IS_PRODUCTION = ENVIRONMENT.lower() == "production"


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

DATABASE_CONFIG = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "studyos_db"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "connection_timeout": 15
}

# TiDB Cloud requires secure TLS connections.
if IS_PRODUCTION:
    DATABASE_CONFIG.update({
        "ssl_verify_cert": True,
        "ssl_verify_identity": True
    })

    DB_SSL_CA = os.getenv("DB_SSL_CA")

    if DB_SSL_CA:
        DATABASE_CONFIG["ssl_ca"] = DB_SSL_CA


# ==========================================
# GOOGLE OAUTH CONFIGURATION
# ==========================================

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")

GOOGLE_REDIRECT_URI = os.getenv(
    "GOOGLE_REDIRECT_URI",
    (
        "https://studyos-api-6jeo.onrender.com/api/auth/google/callback"
        if IS_PRODUCTION
        else "http://127.0.0.1:5000/api/auth/google/callback"
    )
)


# ==========================================
# RESEND EMAIL CONFIGURATION
# ==========================================

RESEND_API_KEY = os.getenv("RESEND_API_KEY")

RESEND_FROM_EMAIL = os.getenv(
    "RESEND_FROM_EMAIL",
    "onboarding@resend.dev"
)


# ==========================================
# FRONTEND URL
# ==========================================

FRONTEND_URL = os.getenv(
    "FRONTEND_URL",
    (
        "https://studyos-um0z.onrender.com"
        if IS_PRODUCTION
        else "http://127.0.0.1:5500"
    )
).rstrip("/")


# ==========================================
# SESSION CONFIGURATION
# ==========================================

SESSION_CONFIG = {
    "SECRET_KEY": SECRET_KEY,
    "PERMANENT_SESSION_LIFETIME": timedelta(days=7),
    "SESSION_COOKIE_HTTPONLY": True,
    "SESSION_COOKIE_SAMESITE": (
        "None" if IS_PRODUCTION else "Lax"
    ),
    "SESSION_COOKIE_SECURE": IS_PRODUCTION
}
