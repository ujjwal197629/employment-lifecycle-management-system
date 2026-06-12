from .base import BASE_DIR, INSTALLED_APPS, MIDDLEWARE, REST_FRAMEWORK
import environ
import os

env = environ.Env()
environ.Env.read_env(os.path.join(BASE_DIR, '.env'))

SECRET_KEY = "django-insecure-mrk3h^2+7cas%6q$(7_gt!tixkx)=-)=m)l)id-c1qbm&r2df_"

DEBUG = True

ALLOWED_HOSTS = ["localhost", "127.0.0.1", "dev.kalodhunga.com"]

# CORS_ALLOW_ALL_ORIGINS = True

INSTALLED_APPS += ["debug_toolbar"]
MIDDLEWARE += ["debug_toolbar.middleware.DebugToolbarMiddleware"]

# CSRF_TRUSTED_ORIGINS = ["http://localhost:5173"]

# Email backend
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

CSRF_TRUSTED_ORIGINS = [
    "http://localhost:5173",
    "http://localhost:5174",
    "http://192.168.1.74:5173",
]

FRONTEND_URL = "http://localhost:5173"

CORS_ORIGIN_WHITELIST = [
    "http://localhost:5173",
    "http://localhost:5174",
    "http://192.168.1.74:5173",
]

API_BASE = "http://localhost:8000/api/v1"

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
        # "mail_admins": {
        #     "level": "ERROR",
        #     "class": "django.utils.log.AdminEmailHandler",
        #     "include_html": True,
        # },
    },
    "loggers": {
        "": {  # empty string
            "handlers": ["file"],
            "level": "DEBUG",
            "propagate": True,
        },
    },
}


INTERNAL_IPS = [
    "127.0.0.1",
]

DATA_UPLOAD_MAX_MEMORY_SIZE = 20 * 1024 * 1024

FILE_UPLOAD_MAX_MEMORY_SIZE = 200 * 1024 * 1024

REST_FRAMEWORK["PAGE_SIZE"] = 10

#Email Settings
EMAIL_HOST = "smtp.gmail.com"
EMAIL_PORT = env("EMAIL_PORT", default=587)
EMAIL_HOST_USER = env("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD")
EMAIL_USE_TLS = True
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL")
SERVER_EMAIL = env("SERVER_EMAIL")


