import os
import warnings
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-fallback-secret-change-in-production")
    MONGO_URI  = os.environ.get("MONGO_URI",  "mongodb://localhost:27017/bank_management")

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE   = False   # set True behind HTTPS in production

    # Warn (don't crash) if using the placeholder secret in development
    if SECRET_KEY == "change-me-to-a-long-random-secret-string":
        warnings.warn(
            "Using placeholder SECRET_KEY. Set a real value in .env before using this app.",
            stacklevel=2,
        )
