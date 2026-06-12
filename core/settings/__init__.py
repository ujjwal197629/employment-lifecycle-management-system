from .base import *
from .site_settings import *

try:
    from .env import *
except ImportError as e:
    # print(e)
    from .prod import *
    CRYPTOGRAPHY_KEY = os.environ.get("CRYPTOGRAPHY_KEY")
    environment = os.environ.get("ENV")
    if environment == "PROD":
        EMAIL_SUBJECT_PREFIX = "[Manpower Production] "
        FE_BASE = "https://nagarikrojgar.com"
    elif environment == "STAGING":
        EMAIL_SUBJECT_PREFIX = "[Manpower Development] "
        FE_BASE = "https://dev.nagarikrojgar.com"
    SMS_TOKEN = os.environ.get("SMS_TOKEN")
    SMS_HASH = os.environ.get("SMS_HASH")
    APP_VERSION = os.environ.get("APP_VERSION")
    APP_URL = os.environ.get("APP_URL")
