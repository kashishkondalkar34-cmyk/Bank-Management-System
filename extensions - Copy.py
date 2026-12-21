"""
extensions.py — Flask extension instances.
Defined here (without app) to avoid circular imports.
app.py imports these and calls .init_app(app).
routes can import these directly.
"""
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"],
    storage_uri="memory://",
)
