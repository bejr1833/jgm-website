import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.getenv("SECRET_KEY")

if not SECRET_KEY:
    raise ValueError("SECRET_KEY environment variable must be set.")

DEBUG = os.getenv("DEBUG", "False").lower() == "true"

# Application definition

INSTALLED_APPS = [
    # Django built-in applications
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Third-party applications
    'rest_framework',
    'corsheaders',

    # JGM applications
    'core',
    'content',
    'submissions',
    'giving',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'config.startup.StartupMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# Allowed hosts
ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv(
        "ALLOWED_HOSTS",
        "127.0.0.1,localhost"
    ).split(",")
    if host.strip()
]

# Render sets this to the service's own address (e.g. jgm-backend.onrender.com)
RENDER_EXTERNAL_HOSTNAME = os.getenv("RENDER_EXTERNAL_HOSTNAME")
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

# Vercel sets VERCEL=1 and the deployment's own addresses
ON_VERCEL = os.getenv("VERCEL") == "1"
for _name in ("VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL"):
    if os.getenv(_name):
        ALLOWED_HOSTS.append(os.getenv(_name))

# Frontend CORS configuration
CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://127.0.0.1:5500,http://localhost:5500"
    ).split(",")
    if origin.strip()
]

# CSRF trusted origins
CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]

# URL and template configuration

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases

import dj_database_url

DATABASE_URL = os.getenv("DATABASE_URL")

if DATABASE_URL:
    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL,
            # Vercel (Fluid compute) reuses warm instances: keep a connection
            # for a minute instead of opening a new TLS connection per request.
            conn_max_age=60 if ON_VERCEL else 600,
            conn_health_checks=True,
            ssl_require=not DEBUG,
        )
    }
    # Neon and Supabase pooled URLs (PgBouncer, transaction mode) can't keep
    # server-side cursors open between queries.
    DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = ON_VERCEL or "pooler" in DATABASE_URL
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("DB_NAME"),
            "USER": os.getenv("DB_USER"),
            "PASSWORD": os.getenv("DB_PASSWORD"),
            "HOST": os.getenv("DB_HOST"),
            "PORT": os.getenv("DB_PORT"),
        }
    }

# Password validation
# https://docs.djangoproject.com/en/5.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.2/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'Asia/Kolkata'

USE_I18N = True

USE_TZ = True


# Static files
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        # Vercel doesn't run collectstatic: serve the admin's files straight
        # from the installed apps instead.
        "BACKEND": ("django.contrib.staticfiles.storage.StaticFilesStorage" if ON_VERCEL
                    else "whitenoise.storage.CompressedManifestStaticFilesStorage"),
    },
}
WHITENOISE_USE_FINDERS = ON_VERCEL

# Default primary key field type
# https://docs.djangoproject.com/en/5.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Cache configuration
REDIS_URL = os.getenv("REDIS_URL")

if REDIS_URL:
    CACHES = {
        "default": {
            "BACKEND": "django_redis.cache.RedisCache",
            "LOCATION": REDIS_URL,
            "OPTIONS": {
                "CLIENT_CLASS": "django_redis.client.DefaultClient",
            },
            "TIMEOUT": 300,
            "KEY_PREFIX": "jgm",
        }
    }
elif ON_VERCEL and DATABASE_URL:
    # Vercel instances start empty: keep the cache (YouTube lookups, rate
    # limits) in the database so it survives cold starts. The table is made
    # by migration core/0009.
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.db.DatabaseCache",
            "LOCATION": "jgm_cache",
            "TIMEOUT": 300,
            "OPTIONS": {"MAX_ENTRIES": 2000},
        }
    }
else:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "jgm-cache",
            "TIMEOUT": 300,
        }
    }

REST_FRAMEWORK = {
    # Every visitor gets a generous limit; the forms get a strict one (anti-spam)
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.AnonRateThrottle"],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "1000/hour",
        "donation_enquiry": "5/hour",
        "submission": "10/hour",
    },
}
if not DEBUG:
    # Plain JSON only in production (no browsable API pages)
    REST_FRAMEWORK["DEFAULT_RENDERER_CLASSES"] = ["rest_framework.renderers.JSONRenderer"]

# Production security settings
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

    SECURE_SSL_REDIRECT = True

    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = "DENY"

    # Browsers must always use HTTPS for the API and admin
    SECURE_HSTS_SECONDS = 63072000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    CSRF_COOKIE_SAMESITE = "Lax"

# Longest text accepted from the public forms
MAX_FORM_TEXT = 5000
# ---------------------------------------------------------------------------
# Prayer request follow-up (both stay off until their keys are set on Render)
# ---------------------------------------------------------------------------
# Google Sheet: the Apps Script web app on JGM_Master_Directory
# ("Website prayer requests" tab). See integrations/prayer-requests-sheet.gs.
PRAYER_SHEET_WEBHOOK_URL = os.environ.get("PRAYER_SHEET_WEBHOOK_URL", "").strip()
PRAYER_SHEET_TOKEN = os.environ.get("PRAYER_SHEET_TOKEN", "").strip()

# Brevo transactional email (https://app.brevo.com → SMTP & API → API keys)
BREVO_API_KEY = os.environ.get("BREVO_API_KEY", "").strip()
BREVO_SENDER_EMAIL = os.environ.get("BREVO_SENDER_EMAIL", "info@jgm.church").strip()
BREVO_SENDER_NAME = os.environ.get("BREVO_SENDER_NAME", "Joshua Gummalla Ministries").strip()
# Optional: where the prayer team is told about each new request
PRAYER_TEAM_EMAIL = os.environ.get("PRAYER_TEAM_EMAIL", "").strip()
