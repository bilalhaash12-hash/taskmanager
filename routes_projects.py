from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from database import db
from models import Project

projects_bp = Blueprint("projects", __name__)


# ── Helper ────────────────────────────────────────────────────
def _get_project_or_404(project_id):
    """Return project if it belongs to current user, else 404."""
    project = Project.query.filter_by(id=project_id, user_id=current_user.id).first()
    if not project:
        return None
    return project


# ── Routes ────────────────────────────────────────────────────
@projects_bp.route("/projects", methods=["GET"])
@login_required
def list_projects():
    show_archived = request.args.get("archived", "false").lower() == "true"
    query = Project.query.filter_by(user_id=current_user.id)
    if not show_archived:
        query = query.filter_by(is_archived=False)
    projects = query.order_by(Project.created_at.desc()).all()
    return jsonify({"projects": [p.to_dict() for p in projects]}), 200


@projects_bp.route("/projects", methods=["POST"])
@login_required
def create_project():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "Project name is required."}), 400

    project = Project(
        user_id=current_user.id,
        name=name,
        description=(data.get("description") or "").strip() or None,
    )
    db.session.add(project)
    db.session.commit()
    return jsonify({"project": project.to_dict()}), 201


@projects_bp.route("/projects/<int:project_id>", methods=["GET"])
@login_required
def get_project(project_id):
    project = _get_project_or_404(project_id)
    if not project:
        return jsonify({"error": "Project not found."}), 404
    return jsonify({"project": project.to_dict()}), 200


@projects_bp.route("/projects/<int:project_id>", methods=["PUT"])
@login_required
def update_project(project_id):
    project = _get_project_or_404(project_id)
    if not project:
        return jsonify({"error": "Project not found."}), 404

    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "Project name is required."}), 400

    project.name        = name
    project.description = (data.get("description") or "").strip() or None
    db.session.commit()
    return jsonify({"project": project.to_dict()}), 200


@projects_bp.route("/projects/<int:project_id>", methods=["DELETE"])
@login_required
def delete_project(project_id):
    project = _get_project_or_404(project_id)
    if not project:
        return jsonify({"error": "Project not found."}), 404

    db.session.delete(project)
    db.session.commit()
    return jsonify({"message": "Project deleted."}), 200


@projects_bp.route("/projects/<int:project_id>/archive", methods=["POST"])
@login_required
def toggle_archive(project_id):
    project = _get_project_or_404(project_id)
    if not project:
        return jsonify({"error": "Project not found."}), 404

    project.is_archived = not project.is_archived
    db.session.commit()
    status = "archived" if project.is_archived else "unarchived"
    return jsonify({"message": f"Project {status}.", "project": project.to_dict()}), 200