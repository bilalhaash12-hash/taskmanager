"""
routes_auth.py – Authentication Blueprint
  POST  /api/auth/register   → create account
  POST  /api/auth/login      → login
  POST  /api/auth/logout     → logout
  GET   /api/auth/me         → current user info
"""

from flask import Blueprint, request, jsonify
from flask_login import login_user, logout_user, current_user, login_required
from database import db
from models import User
import re

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


# ── Helpers ───────────────────────────────────────────────────
def _validate_register(data):
    """Return list of error strings or empty list if valid."""
    errors = []
    name  = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    pw    = data.get("password") or ""

    if not name:
        errors.append("Name is required.")
    if not email:
        errors.append("Email is required.")
    elif not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        errors.append("Email format is invalid.")
    if not pw:
        errors.append("Password is required.")
    elif len(pw) < 6:
        errors.append("Password must be at least 6 characters.")
    return errors


# ── Routes ────────────────────────────────────────────────────
@auth_bp.route("/register", methods=["POST"])
def register():
    data   = request.get_json(silent=True) or {}
    errors = _validate_register(data)
    if errors:
        return jsonify({"error": "Validation failed", "messages": errors}), 400

    email = data["email"].strip().lower()
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered."}), 409

    user = User(name=data["name"].strip(), email=email)
    user.set_password(data["password"])
    db.session.add(user)
    db.session.commit()

    login_user(user)
    return jsonify({"message": "Registration successful.", "user": user.to_dict()}), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data  = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    pw    = data.get("password") or ""

    if not email or not pw:
        return jsonify({"error": "Email and password are required."}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(pw):
        return jsonify({"error": "Invalid email or password."}), 401

    login_user(user, remember=True)
    return jsonify({"message": "Login successful.", "user": user.to_dict()}), 200


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return jsonify({"message": "Logged out."}), 200


@auth_bp.route("/me", methods=["GET"])
def me():
    if current_user.is_authenticated:
        return jsonify({"user": current_user.to_dict()}), 200
    return jsonify({"user": None}), 200