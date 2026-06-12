from core.settings import site_settings
from .base import MIDDLEWARE, REST_FRAMEWORK

import os
import environ

env = environ.Env()
environ.Env.read_env(os.path.join(BASE_DIR, '.env'))

SECRET_KEY = "django-insecure-mrk3h^2+7cas%6q$(6_gt!tixkx)=-)=m)l)id-c1qbm&r2df_"

DEBUG = False

ALLOWED_HOSTS = [
    
]

CSRF_TRUSTED_ORIGINS = [
    
]

CORS_ALLOWED_ORIGINS = [
    
]


# logging
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "file": {
            "level": "DEBUG",
            "class": "logging.FileHandler",
            "filename": "./debug.log",
        },
        "mail_admins": {
            "level": "ERROR",
            "class": "django.utils.log.AdminEmailHandler",
            "include_html": True,
        },
    },
    "loggers": {
        "": {  # empty string
            "handlers": ["file"],
            "level": "DEBUG",
            "propagate": True,
        },
    },
}


ADMINS = [
    ("Ujjwal Dumre", "ujwal.dumre@gmail.com"),
]

API_BASE = "https://manpower-be-production.up.railway.app/api/v1"
# FE_BASE = "https://dev.nagarikrojgar.com"

GOOGLE_OAUTH2_CLIENT_ID = (
    env("GOOGLE_OAUTH2_CLIENT_ID")
)
GOOGLE_OAUTH2_CLIENT_SECRET = env("GOOGLE_OAUTH2_CLIENT_SECRET")
GOOGLE_OAUTH2_PROJECT_ID = env("GOOGLE_OAUTH2_PROJECT_ID")

import sentry_sdk
from sentry_sdk.integrations.django import DjangoIntegration

sentry_sdk.init(
    dsn="https://5cc643521fc643d243526370f942b116@o4506931461357568.ingest.us.sentry.io/4506931462733824",
    integrations=[DjangoIntegration()],
    # If you wish to associate users to errors (assuming you are using
    # django.contrib.auth) you may enable sending PII data.
    send_default_pii=True,
    # Set traces_sample_rate to 1.0 to capture 100%
    # of transactions for performance monitoring.
    # We recommend adjusting this value in production.
    traces_sample_rate=1.0,
    # Set profiles_sample_rate to 1.0 to profile 100%
    # of sampled transactions.
    # We recommend adjusting this value in production.
    profiles_sample_rate=1.0,
    environment="MP Stage",
)


REST_FRAMEWORK["PAGE_SIZE"] = 18


MIDDLEWARE += [
    "whitenoise.middleware.WhiteNoiseMiddleware",
]
STATICFILES_STORAGE = "whitenoise.storage.CompressedStaticFilesStorage"

# Use django-storages for default file storage
DEFAULT_FILE_STORAGE = "storages.backends.s3boto3.S3Boto3Storage"

# Email Settings
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = "smtp.gmail.com"
EMAIL_PORT = env("EMAIL_PORT", default=587)
EMAIL_HOST_USER = env("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD")
EMAIL_USE_TLS = True
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL")
SERVER_EMAIL = env("SERVER_EMAIL")

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql_psycopg2",
        "NAME": site_settings.DATABASE_NAME,
        "USER": site_settings.DATABASE_USER,
        "PASSWORD": site_settings.DATABASE_PASSWORD,
        "HOST": site_settings.DATABASE_HOST,
        "PORT": site_settings.DATABASE_PORT,
    }
}

FILE_UPLOAD_MAX_MEMORY_SIZE = 20  * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 20 * 1024 * 1024 