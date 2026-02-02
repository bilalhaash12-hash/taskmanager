"""
routes_tasks.py – Tasks Blueprint
  GET    /api/projects/<pid>/tasks        → list tasks (filter/search/sort)
  POST   /api/projects/<pid>/tasks        → create task
  GET    /api/projects/<pid>/tasks/<tid>  → get single task
  PUT    /api/projects/<pid>/tasks/<tid>  → update task
  DELETE /api/projects/<pid>/tasks/<tid>  → delete task

Query params for GET list:
  ?status=Todo|In Progress|Done
  ?search=<title substring>
  ?sort=due_date|created_at   (default: created_at)
  ?order=asc|desc             (default: desc)
"""

from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from database import db
from models import Project, Task
from datetime import date, datetime

tasks_bp = Blueprint("tasks", __name__)


# ── Helpers ───────────────────────────────────────────────────
def _get_project_or_404(project_id):
    """Return project only if owned by current user."""
    return Project.query.filter_by(id=project_id, user_id=current_user.id).first()


def _validate_task(data, is_update=False):
    errors = []
    title  = (data.get("title") or "").strip()
    status = (data.get("status") or "").strip()

    if not title:
        errors.append("Task title is required.")

    if not is_update and not status:
        errors.append("Task status is required.")
    elif status and status not in Task.STATUS_VALUES:
        errors.append(f"Status must be one of: {', '.join(Task.STATUS_VALUES)}.")

    priority = data.get("priority")
    if priority and priority not in Task.PRIORITY_VALUES:
        errors.append(f"Priority must be one of: {', '.join(Task.PRIORITY_VALUES)}.")

    due_date_str = data.get("due_date")
    if due_date_str:
        try:
            due = datetime.strptime(due_date_str, "%Y-%m-%d").date()
            # Bonus validation: due date cannot be in the past
            if due < date.today():
                errors.append("Due date cannot be in the past.")
        except ValueError:
            errors.append("Due date format must be YYYY-MM-DD.")

    return errors


# ── Routes ────────────────────────────────────────────────────
@tasks_bp.route("/projects/<int:project_id>/tasks", methods=["GET"])
@login_required
def list_tasks(project_id):
    project = _get_project_or_404(project_id)
    if not project:
        return jsonify({"error": "Project not found."}), 404

    query = Task.query.filter_by(project_id=project_id)

    # ── Filter by status ──
    status = request.args.get("status")
    if status:
        query = query.filter(Task.status == status)

    # ── Search by title ──
    search = request.args.get("search", "").strip()
    if search:
        query = query.filter(Task.title.ilike(f"%{search}%"))

    # ── Sort ──
    sort_field = request.args.get("sort", "created_at")
    order      = request.args.get("order", "desc").lower()

    if sort_field == "due_date":
        col = Task.due_date
    else:
        col = Task.created_at

    if order == "asc":
        query = query.order_by(col.asc().nullslast())
    else:
        query = query.order_by(col.desc().nullslast())

    tasks = query.all()
    return jsonify({"tasks": [t.to_dict() for t in tasks]}), 200


@tasks_bp.route("/projects/<int:project_id>/tasks", methods=["POST"])
@login_required
def create_task(project_id):
    project = _get_project_or_404(project_id)
    if not project:
        return jsonify({"error": "Project not found."}), 404

    data   = request.get_json(silent=True) or {}
    errors = _validate_task(data)
    if errors:
        return jsonify({"error": "Validation failed", "messages": errors}), 400

    due_date = None
    if data.get("due_date"):
        due_date = datetime.strptime(data["due_date"], "%Y-%m-%d").date()

    task = Task(
        project_id  = project_id,
        title       = data["title"].strip(),
        description = (data.get("description") or "").strip() or None,
        status      = data["status"].strip(),
        priority    = data.get("priority") or None,
        due_date    = due_date,
    )
    db.session.add(task)
    db.session.commit()
    return jsonify({"task": task.to_dict()}), 201


@tasks_bp.route("/projects/<int:project_id>/tasks/<int:task_id>", methods=["GET"])
@login_required
def get_task(project_id, task_id):
    project = _get_project_or_404(project_id)
    if not project:
        return jsonify({"error": "Project not found."}), 404

    task = Task.query.filter_by(id=task_id, project_id=project_id).first()
    if not task:
        return jsonify({"error": "Task not found."}), 404
    return jsonify({"task": task.to_dict()}), 200


@tasks_bp.route("/projects/<int:project_id>/tasks/<int:task_id>", methods=["PUT"])
@login_required
def update_task(project_id, task_id):
    project = _get_project_or_404(project_id)
    if not project:
        return jsonify({"error": "Project not found."}), 404

    task = Task.query.filter_by(id=task_id, project_id=project_id).first()
    if not task:
        return jsonify({"error": "Task not found."}), 404

    data   = request.get_json(silent=True) or {}
    errors = _validate_task(data, is_update=True)
    if errors:
        return jsonify({"error": "Validation failed", "messages": errors}), 400

    if "title" in data:
        title = data["title"].strip()
        if not title:
            return jsonify({"error": "Task title is required."}), 400
        task.title = title

    if "description" in data:
        task.description = (data["description"] or "").strip() or None

    if "status" in data:
        task.status = data["status"].strip()

    if "priority" in data:
        task.priority = data["priority"] or None

    if "due_date" in data:
        if data["due_date"]:
            task.due_date = datetime.strptime(data["due_date"], "%Y-%m-%d").date()
        else:
            task.due_date = None

    db.session.commit()
    return jsonify({"task": task.to_dict()}), 200


@tasks_bp.route("/projects/<int:project_id>/tasks/<int:task_id>", methods=["DELETE"])
@login_required
def delete_task(project_id, task_id):
    project = _get_project_or_404(project_id)
    if not project:
        return jsonify({"error": "Project not found."}), 404

    task = Task.query.filter_by(id=task_id, project_id=project_id).first()
    if not task:
        return jsonify({"error": "Task not found."}), 404

    db.session.delete(task)
    db.session.commit()
    return jsonify({"message": "Task deleted."}), 200