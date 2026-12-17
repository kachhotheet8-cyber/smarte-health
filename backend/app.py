import gzip
import os
from flask import Flask, send_from_directory, g, request, redirect
import config
from db import init_db_schema, close_db
from routes.auth_routes import auth_bp
from routes.patient_routes import patient_bp
from routes.doctor_routes import doctor_bp
from routes.lab_routes import lab_bp
from routes.store_routes import store_bp
from routes.admin_routes import admin_bp
from routes.api_routes import api_bp
from session_helpers import current_role
from php_compat import TEMPLATE_GLOBALS
from utils import (
    format_currency, format_date, format_datetime, status_class,
    patient_photo_path, doctor_photo_path, admin_photo_path,
    lab_photo_path, store_photo_path, medicine_image_path,
    status_label, history_icon, document_icon, render_stars, pad_id
)


def create_app():
    """Application factory for the Smart E-Health Python Flask platform."""
    app = Flask(
        __name__,
        template_folder=os.path.join(config.FRONTEND_DIR, "templates"),
        static_folder=None  # We use explicit static route handlers below
    )

    app.config["SECRET_KEY"] = config.SECRET_KEY
    app.config["MAX_CONTENT_LENGTH"] = config.MAX_CONTENT_LENGTH

    # Teardown database connections
    app.teardown_appcontext(close_db)

    # Jinja template filters
    app.jinja_env.filters["currency"] = format_currency
    app.jinja_env.filters["date_fmt"] = format_date
    app.jinja_env.filters["datetime_fmt"] = format_datetime
    app.jinja_env.filters["status_cls"] = status_class
    app.jinja_env.filters["pad_id"] = pad_id

    # Python versions of the PHP functions the templates still call (date, strtotime, ...)
    app.jinja_env.globals.update(TEMPLATE_GLOBALS)

    # Jinja context processors (available across all templates)
    @app.context_processor
    def inject_global_utilities():
        return dict(
            current_role=current_role,
            patientPhotoPath=patient_photo_path,
            doctorPhotoPath=doctor_photo_path,
            adminPhotoPath=admin_photo_path,
            labPhotoPath=lab_photo_path,
            storePhotoPath=store_photo_path,
            medicineImagePath=medicine_image_path,
            format_currency=format_currency,
            format_date=format_date,
            format_datetime=format_datetime,
            status_class=status_class,
            statusClass=status_class,
            statusLabel=status_label,
            status_label=status_label,
            historyIcon=history_icon,
            history_icon=history_icon,
            documentIcon=document_icon,
            document_icon=document_icon,
            render_stars=render_stars,
            pad_id=pad_id
        )

    # Old PHP-style addresses (profile.php) -> clean addresses (/profile).
    # Keeps bookmarks, browser history and typed URLs working.
    @app.before_request
    def redirect_php_urls():
        if request.method in ("GET", "HEAD") and request.path.endswith(".php"):
            clean = request.path[:-4]
            if clean == "/index":
                clean = "/"
            query = request.query_string.decode("utf-8")
            return redirect(clean + ("?" + query if query else ""), code=302)

    # Static assets delivery routes with cache headers for fast mobile WebView loads
    @app.route("/css/<path:filename>")
    def serve_css(filename):
        return send_from_directory(os.path.join(config.FRONTEND_DIR, "css"), filename, max_age=604800)

    @app.route("/js/<path:filename>")
    def serve_js(filename):
        return send_from_directory(os.path.join(config.FRONTEND_DIR, "js"), filename, max_age=604800)

    @app.route("/assets/<path:filename>")
    def serve_assets(filename):
        return send_from_directory(os.path.join(config.FRONTEND_DIR, "assets"), filename, max_age=604800)

    @app.route("/uploads/<path:filename>")
    def serve_uploads(filename):
        return send_from_directory(config.UPLOAD_FOLDER, filename, max_age=3600)

    @app.after_request
    def compress_text_responses(response):
        if (
            response.direct_passthrough
            or response.status_code < 200
            or response.status_code >= 300
            or "Content-Encoding" in response.headers
            or "gzip" not in request.headers.get("Accept-Encoding", "").lower()
        ):
            return response

        mimetype = (response.mimetype or "").lower()
        if not (
            mimetype.startswith("text/")
            or mimetype in ("application/javascript", "application/json", "image/svg+xml")
        ):
            return response

        data = response.get_data()
        if len(data) < 512:
            return response

        compressed = gzip.compress(data, compresslevel=6)
        if len(compressed) >= len(data):
            return response

        response.set_data(compressed)
        response.headers["Content-Encoding"] = "gzip"
        response.headers["Content-Length"] = str(len(compressed))
        vary = response.headers.get("Vary")
        if not vary:
            response.headers["Vary"] = "Accept-Encoding"
        elif "accept-encoding" not in vary.lower():
            response.headers["Vary"] = f"{vary}, Accept-Encoding"
        return response

    # Register modular blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(patient_bp)
    app.register_blueprint(doctor_bp)
    app.register_blueprint(lab_bp)
    app.register_blueprint(store_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)

    # Initialize database schema on startup
    try:
        init_db_schema()
        print("[Database] Schema verified and initialized successfully.")
    except Exception as e:
        print(f"[Database Warning] Auto-schema init error: {e}")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
