"""
Base settings for LogiTrack (shared dev/prod).
"""
import os
from pathlib import Path

from django.utils.translation import gettext_lazy as _

BASE_DIR = Path(__file__).resolve().parent.parent.parent

# libpq/psycopg2 expect valid UTF-8; malformed Windows env values can raise UnicodeDecodeError on connect.
os.environ.setdefault("PGCLIENTENCODING", "UTF8")


def _env_db_str(key: str, default: str = "") -> str:
    val = os.environ.get(key, default)
    if val is None:
        return default
    if isinstance(val, bytes):
        return val.decode("utf-8", errors="replace")
    s = str(val).replace("\x00", "")
    try:
        s.encode("utf-8")
    except UnicodeEncodeError:
        s = s.encode("utf-8", errors="replace").decode("utf-8")
    return s


SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY", "change-me-in-production-use-env-var-logitrack-uz"
)

DEBUG = False

ALLOWED_HOSTS: list[str] = ["localhost", "127.0.0.1"]

INSTALLED_APPS = [
    "daphne",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "django_filters",
    "channels",
    "apps.core",
    "apps.users",
    "apps.cargo",
    "apps.orders",
    "apps.tracking",
    "apps.chat",
    "apps.notifications",
    "apps.payments",
    "apps.documents",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "logitrack",
        "USER": "postgres",
        "PASSWORD": "1234",
        "HOST": "127.0.0.1",
        "PORT": 5432,
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en"
TIME_ZONE = "Asia/Tashkent"
USE_I18N = True
USE_TZ = True

LANGUAGES = [
    ("en", _("English")),
    ("uz", _("Uzbek")),
    ("ru", _("Russian")),
]

LOCALE_PATHS = [BASE_DIR / "locale"]

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
AUTH_USER_MODEL = "users.User"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "apps.core.authentication.ApiKeyAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ),
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
}

from datetime import timedelta  # noqa: E402

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=60),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

CORS_ALLOW_CREDENTIALS = True

CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {
            "hosts": [os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/0")],
        },
    },
}

# LogiTrack business
LOGITRACK_PLATFORM_COMMISSION_PERCENT = float(os.environ.get("LOGITRACK_COMMISSION_PERCENT", "10"))
LOGITRACK_GEOFENCE_RADIUS_KM = float(os.environ.get("LOGITRACK_GEOFENCE_KM", "2"))
LOGITRACK_PRICING_BASE_UZS = int(os.environ.get("LOGITRACK_PRICING_BASE", "50000"))
LOGITRACK_PRICING_PER_KM_UZS = int(os.environ.get("LOGITRACK_PRICING_PER_KM", "8000"))
LOGITRACK_PRICING_PER_KG_UZS = int(os.environ.get("LOGITRACK_PRICING_PER_KG", "500"))

# ONE ID OAuth2 (placeholders — wire real endpoints via env)
ONE_ID_OAUTH2_AUTHORIZATION_URL = os.environ.get("ONE_ID_AUTH_URL", "")
ONE_ID_OAUTH2_TOKEN_URL = os.environ.get("ONE_ID_TOKEN_URL", "")
ONE_ID_OAUTH2_CLIENT_ID = os.environ.get("ONE_ID_CLIENT_ID", "")
ONE_ID_OAUTH2_CLIENT_SECRET = os.environ.get("ONE_ID_CLIENT_SECRET", "")
ONE_ID_OAUTH2_REDIRECT_URI = os.environ.get("ONE_ID_REDIRECT_URI", "http://localhost:8000/api/oauth/oneid/callback/")
