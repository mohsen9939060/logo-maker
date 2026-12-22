"""Django settings for Logo Maker (local-first, offline-capable app)."""
import os
import secrets
from pathlib import Path

from .version import __version__

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("LOGO_MAKER_DATA_DIR", BASE_DIR / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
(DATA_DIR / "logs").mkdir(exist_ok=True)
USER_FONTS_DIR = DATA_DIR / "user_fonts"  # fonts added on the Fonts page
USER_FONTS_DIR.mkdir(exist_ok=True)
FONTS_STATE_FILE = DATA_DIR / "fonts_state.json"  # families the user turned off
# Uploads are checked by the app (size, format, count of 20); Django only guards at 100.
DATA_UPLOAD_MAX_NUMBER_FILES = 100


def _load_secret_key():
    """Return the secret key from the environment or a local untracked file."""
    from_env = os.environ.get("LOGO_MAKER_SECRET_KEY")
    if from_env:
        return from_env
    key_file = DATA_DIR / "secret_key.txt"
    if key_file.exists():
        return key_file.read_text(encoding="utf-8").strip()
    key = secrets.token_urlsafe(64)
    key_file.write_text(key, encoding="utf-8")
    try:
        key_file.chmod(0o600)
    except OSError:
        pass  # chmod is not meaningful on every platform
    return key


SECRET_KEY = _load_secret_key()
DEBUG = os.environ.get("LOGO_MAKER_DEBUG", "0") == "1"
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"] + [
    h for h in os.environ.get("LOGO_MAKER_ALLOWED_HOSTS", "").split(",") if h
]

APP_VERSION = __version__

# Folders scanned for logo fonts (.ttf/.otf, one sub-folder per family).
# Override with LOGO_MAKER_FONT_DIRS (os.pathsep-separated).
LOGO_FONT_DIRS = [
    Path(p) for p in os.environ.get("LOGO_MAKER_FONT_DIRS", "").split(os.pathsep) if p
] or [BASE_DIR / "assets" / "fonts"]

INSTALLED_APPS = [
    "django.contrib.staticfiles",
    "core",
    "logos",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "core.middleware.security.SecurityHeadersMiddleware",
    "core.middleware.language.LanguageMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "core.context_processors.app_context",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": DATA_DIR / "db.sqlite3",
    }
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Language handling is custom (JSON files, see core/i18n.py).
USE_I18N = False
USE_TZ = True
TIME_ZONE = "UTC"

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STATIC_ROOT.mkdir(exist_ok=True)  # whitenoise warns if the folder is missing
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}
# Serve static files straight from the source folders: no collectstatic needed.
WHITENOISE_USE_FINDERS = True
WHITENOISE_AUTOREFRESH = DEBUG

CSRF_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_HTTPONLY = False
X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "plain": {"format": "%(asctime)s %(levelname)s %(name)s: %(message)s"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "plain"},
        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": str(DATA_DIR / "logs" / "app.log"),
            "maxBytes": 1_000_000,
            "backupCount": 3,
            "encoding": "utf-8",
            "formatter": "plain",
        },
    },
    "root": {"handlers": ["console", "file"], "level": "INFO"},
}
