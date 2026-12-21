import secrets
from datetime import datetime
from flask import Flask, request, jsonify, session, redirect, url_for, render_template
from flask import Blueprint

from bson import ObjectId
from bson.decimal128 import Decimal128
from config import Config
from db import get_db
from extensions import limiter
from flask.json.provider import DefaultJSONProvider


class MongoJSONProvider(DefaultJSONProvider):
    @staticmethod
    def default(value):
        if isinstance(value, Decimal128):
            decimal_value = value.to_decimal()
            if decimal_value == decimal_value.to_integral_value():
                return int(decimal_value)
            return float(decimal_value)
        return DefaultJSONProvider.default(value)

# ---------------------------------------------------------------------------
# Blueprint imports
# ---------------------------------------------------------------------------
from routes.auth import auth_bp
from routes.accounts import accounts_bp
from routes.transactions import transactions_bp
from routes.customers import customers_bp
from routes.admin import admin_bp
from routes.management import management_bp

# ---------------------------------------------------------------------------
# Pages blueprint — serves all HTML template routes
# ---------------------------------------------------------------------------
pages_bp = Blueprint("pages", __name__)


@pages_bp.route("/")
def index():
    if "user_id" in session:
        if session.get("role") == "admin":
            return redirect(url_for("pages.admin"))
        return redirect(url_for("pages.dashboard"))
    return render_template("index.html")


@pages_bp.route("/login")
def login_page():
    return render_template("login.html", admin_login=False)


@pages_bp.route("/admin-login")
def admin_login_page():
    return render_template("login.html", admin_login=True)


@pages_bp.route("/register")
def register_page():
    return render_template("register.html")


@pages_bp.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("pages.login_page"))
    return render_template("dashboard.html")


@pages_bp.route("/accounts")
def accounts():
    if "user_id" not in session:
        return redirect(url_for("pages.login_page"))
    return render_template("accounts.html")


@pages_bp.route("/deposit")
def deposit():
    if "user_id" not in session:
        return redirect(url_for("pages.login_page"))
    return render_template("deposit.html")


@pages_bp.route("/withdraw")
def withdraw():
    if "user_id" not in session:
        return redirect(url_for("pages.login_page"))
    return render_template("withdraw.html")


@pages_bp.route("/transfer")
def transfer():
    if "user_id" not in session:
        return redirect(url_for("pages.login_page"))
    return render_template("transfer.html")


@pages_bp.route("/transactions")
def transactions():
    if "user_id" not in session:
        return redirect(url_for("pages.login_page"))
    return render_template("transactions.html")


@pages_bp.route("/profile")
def profile():
    if "user_id" not in session:
        return redirect(url_for("pages.login_page"))
    return render_template("profile.html")


@pages_bp.route("/admin")
def admin():
    if "user_id" not in session:
        return redirect(url_for("pages.login_page"))
    if session.get("role") != "admin":
        return redirect(url_for("pages.dashboard"))
    return render_template("admin_dashboard.html")


@pages_bp.route("/admin/management")
def admin_management():
    if "user_id" not in session:
        return redirect(url_for("pages.login_page"))
    if session.get("role") != "admin":
        return redirect(url_for("pages.dashboard"))
    return render_template("management.html")


@pages_bp.route("/services")
def customer_services():
    if "user_id" not in session:
        return redirect(url_for("pages.login_page"))
    if session.get("role") != "customer":
        return redirect(url_for("pages.admin_management"))
    return render_template("services.html")


# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    app.json = MongoJSONProvider(app)

    # Attach extensions
    limiter.init_app(app)

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(accounts_bp)
    app.register_blueprint(transactions_bp)
    app.register_blueprint(customers_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(management_bp)
    app.register_blueprint(pages_bp)

    # Inject current_user into every template context
    @app.context_processor
    def inject_current_user():
        current_user = None
        if "user_id" in session:
            current_user = {
                "user_id":     session.get("user_id"),
                "name":        session.get("name"),
                "role":        session.get("role"),
                "customer_id": session.get("customer_id"),
            }
        return {"current_user": current_user, "current_year": datetime.now().year}

    # Set CSRF cookie on every response so JS can always read a fresh token
    @app.after_request
    def set_csrf_cookie(response):
        if not request.cookies.get("csrf_token"):
            response.set_cookie(
                "csrf_token",
                secrets.token_hex(16),
                httponly=False,   # JS must read this
                samesite="Lax",
                secure=False,     # dev only
            )
        return response

    # Validate CSRF double-submit on state-changing requests
    _csrf_exempt = {"/api/auth/login", "/api/auth/register"}

    @app.before_request
    def validate_csrf():
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            if request.path in _csrf_exempt:
                return
            client_token = request.headers.get("X-CSRF-Token") or ""
            cookie_token = request.cookies.get("csrf_token") or ""
            if not client_token or client_token != cookie_token:
                return jsonify({"error": "Forbidden", "message": "CSRF token mismatch."}), 403

    @app.before_request
    def enforce_customer_status():
        if (
            session.get("role") != "customer"
            or request.endpoint == "auth.logout"
            or request.endpoint == "static"
        ):
            return
        user = get_db()["users"].find_one(
            {"_id": ObjectId(session["user_id"])}, {"status": 1}
        )
        if not user or user.get("status", "active") != "active":
            session.clear()
            if request.path.startswith("/api/"):
                return jsonify({"success": False, "message": "This account is inactive or unavailable."}), 401
            return redirect(url_for("pages.login_page"))

    # Centralised JSON error handlers
    @app.errorhandler(400)
    def bad_request(e):
        return jsonify({"error": "Bad Request", "message": str(e)}), 400

    @app.errorhandler(401)
    def unauthorized(e):
        return jsonify({"error": "Unauthorized", "message": str(e)}), 401

    @app.errorhandler(403)
    def forbidden(e):
        return jsonify({"error": "Forbidden", "message": str(e)}), 403

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Not Found", "message": str(e)}), 404

    @app.errorhandler(500)
    def internal_error(e):
        return jsonify({"error": "Internal Server Error", "message": "An unexpected error occurred."}), 500

    return app


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    create_app().run(debug=True)
