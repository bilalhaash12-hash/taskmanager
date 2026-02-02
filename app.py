"""
Task Manager - Main Application Entry Point
============================================
Run: python app.py
Opens at: http://127.0.0.1:5000
"""

from flask import Flask
from database import db
from models import User, Project, Task
from routes_auth import auth_bp
from routes_projects import projects_bp
from routes_tasks import tasks_bp
from flask_login import LoginManager
import os

def create_app():
    app = Flask(__name__, static_folder="static", template_folder="templates")

    # ── Configuration ─────────────────────────────────────
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL", "sqlite:///taskmanager.db"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # ── Extensions ────────────────────────────────────────
    db.init_app(app)

    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    @login_manager.unauthorized_handler
    def unauthorized():
        # For API calls return JSON; for page loads redirect
        from flask import request, jsonify, redirect, url_for
        if request.headers.get("Accept") == "application/json" or request.path.startswith("/api"):
            return jsonify({"error": "Unauthorized", "message": "Login required"}), 401
        return redirect(url_for("auth.login"))

    # ── Blueprints ────────────────────────────────────────
    app.register_blueprint(auth_bp)
    app.register_blueprint(projects_bp, url_prefix="/api")
    app.register_blueprint(tasks_bp, url_prefix="/api")

    # ── Serve the SPA for all non-API routes ──────────────
    from flask import send_from_directory, request
    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def serve_spa(path):
        # API routes are handled by blueprints above
        if path.startswith("api/"):
            from flask import abort
            abort(404)
        # Serve static files if they exist
        static_path = os.path.join(app.static_folder, path)
        if path and os.path.isfile(static_path):
            return send_from_directory(app.static_folder, path)
        # Otherwise serve index.html (SPA routing)
        return send_from_directory(app.static_folder, "index.html")

    # ── Create Tables ─────────────────────────────────────
    with app.app_context():
        db.create_all()
        print("✓ Database tables created.")

    return app

if __name__ == "__main__":
    app = create_app()
    print("=" * 52)
    print("  🚀  Task Manager App")
    print("=" * 52)
    print("  📌 Open your browser and go to:")
    print("      → http://127.0.0.1:5000")
    print("=" * 52)
    app.run(debug=True, host="0.0.0.0", port=5000)
    
   
