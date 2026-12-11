from pathlib import Path
import environ
import os
from datetime import timedelta

BASE_DIR = Path(__file__).resolve().parent.parent

# --- env
env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(str, "127.0.0.1,localhost"),
    DB_PATH=(str, "db.sqlite3"),
    CORS_ALLOWED_ORIGINS=(str, ""),
)
env_file = BASE_DIR / ".env.local"
if env_file.exists():
    environ.Env.read_env(env_file)

SECRET_KEY = env("SECRET_KEY")
DEBUG = env("DEBUG")
ALLOWED_HOSTS = [
    x.strip() for x in env("ALLOWED_HOSTS").split(",") if x.strip()
]

INSTALLED_APPS = [
    # Django
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # 3rd-party
    "rest_framework",
    "drf_spectacular",
    "corsheaders",
    # Local
    "core",
    "api",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [],
    "APP_DIRS": True,
    "OPTIONS": {
        "context_processors": [
            "django.template.context_processors.debug",
            "django.template.context_processors.request",
            "django.contrib.auth.context_processors.auth",
            "django.contrib.messages.context_processors.messages",
        ],
    },
}]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# --- Database
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        # If DB_PATH is absolute (e.g. /data/db.sqlite3 in Docker), Path
        # handling will honor that; if it's relative, it's BASE_DIR / DB_PATH.
        "NAME": str((BASE_DIR / env("DB_PATH")).resolve()),
        "OPTIONS": {
            "timeout": 30,
            # WAL + immediate write transactions: fewer "database is locked"
            # errors with several gunicorn workers. Back the file up with the
            # SQLite online-backup API, never by copying it while the app runs.
            "init_command": "PRAGMA journal_mode=WAL;",
            "transaction_mode": "IMMEDIATE",
        },
    }
}

# --- Static files
STATIC_URL = "/static/"
STATIC_ROOT = env("STATIC_ROOT", default=str(BASE_DIR / "staticfiles"))

# Frontend assets live in frontend/, collected into STATIC_ROOT
STATICFILES_DIRS = [
    BASE_DIR / "frontend",
]

# WhiteNoise settings
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

LANGUAGE_CODE = "en-us"
TIME_ZONE = "America/Chicago"
# Referrer policy (important for OSM tiles)
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

# --- Behind the reverse proxy (production only)
# Traefik terminates HTTPS and sends X-Forwarded-Proto. Only the proxy can reach
# the app container, so the header can be trusted when DEBUG is off. Without it
# Django builds http:// photo URLs and CSRF checks fail on the HTTPS admin login.
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
USE_I18N = True
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Media files
MEDIA_URL = "/media/"
MEDIA_ROOT = env("MEDIA_ROOT", default=str(BASE_DIR / "media"))

# --- DRF / JWT / OpenAPI
REST_FRAMEWORK = {
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticatedOrReadOnly",
    ],
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_PAGINATION_CLASS": "api.pagination.DefaultPagination",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Cairo Backend API",
    "DESCRIPTION": "API documentation for Cairo Backend.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
}

# --- CORS
# --- CSRF trusted origins (for HTTPS behind a proxy)
_raw_csrf = os.environ.get("CSRF_TRUSTED_ORIGINS", "")

if _raw_csrf:
    CSRF_TRUSTED_ORIGINS = [
        o.strip() for o in _raw_csrf.split(",") if o.strip()
    ]
else:
    CSRF_TRUSTED_ORIGINS = []

# --- Email / feedback settings
EMAIL_BACKEND = env(
    "EMAIL_BACKEND",
    default="django.core.mail.backends.console.EmailBackend",
)

DEFAULT_FROM_EMAIL = env(
    "DEFAULT_FROM_EMAIL",
    default="support@historicalcairo.com",
)

FEEDBACK_RECIPIENT = env(
    "FEEDBACK_RECIPIENT",
    default="support@historicalcairo.com",
)

EMAIL_HOST = env("EMAIL_HOST", default="localhost")
EMAIL_PORT = env.int("EMAIL_PORT", default=25)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=False)
EMAIL_USE_SSL = env.bool("EMAIL_USE_SSL", default=False)
