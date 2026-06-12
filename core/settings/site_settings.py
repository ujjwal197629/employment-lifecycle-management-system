import os

from django.utils import timezone

USERNAME_FIELD = "email"
USE_OTP_VALIDATION = True
OTP_LENGTH = 4

# Database settings
DATABASE_NAME = os.environ.get("PGDATABASE", "manpower")
DATABASE_USER = os.environ.get("PGUSER", "postgres")
DATABASE_PASSWORD = os.environ.get("PGPASSWORD", "postgres")
DATABASE_HOST = os.environ.get("PGHOST", "")
DATABASE_PORT = os.environ.get("PGPORT", "")


# JWT token settings
JWT_ACCESS_TOKEN_LIFETIME = timezone.timedelta(minutes=60)
JWT_REFRESH_TOKEN_LIFETIME = timezone.timedelta(days=1)

# Custom Response
ALLOW_NULL_VALUES_IN_RESPONSE = False
"""
If false, the null values in response are replaced by some default value.
IntegerField: 0
FloatField: 0.0
CharField: ""
.... and so on.
"""
