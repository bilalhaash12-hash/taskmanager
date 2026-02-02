"""
models.py - SQLAlchemy ORM Models
  User  → has many → Projects
  Project → has many → Tasks
"""

from database import db
from flask_login import UserMixin
from datetime import datetime, timezone


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id            = db.Column(db.Integer, primary_key=True)
    name          = db.Column(db.String(120), nullable=False)
    email         = db.Column(db.String(200), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at    = db.Column(db.DateTime, default=datetime.now(timezone.utc))

    # Relationships
    projects = db.relationship("Project", backref="owner", lazy="dynamic",
                               cascade="all, delete-orphan")

    def set_password(self, password):
        from werkzeug.security import generate_password_hash
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        from werkzeug.security import check_password_hash
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id":         self.id,
            "name":       self.name,
            "email":      self.email,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Project(db.Model):
    __tablename__ = "projects"

    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    name        = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    is_archived = db.Column(db.Boolean, default=False)           # soft delete
    created_at  = db.Column(db.DateTime, default=datetime.now(timezone.utc))
    updated_at  = db.Column(db.DateTime, default=datetime.now(timezone.utc),
                            onupdate=datetime.now(timezone.utc))

    # Relationships
    tasks = db.relationship("Task", backref="project", lazy="dynamic",
                            cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id":          self.id,
            "name":        self.name,
            "description": self.description,
            "is_archived": self.is_archived,
            "created_at":  self.created_at.isoformat() if self.created_at else None,
            "updated_at":  self.updated_at.isoformat() if self.updated_at else None,
            "task_count":  self.tasks.count(),
        }


class Task(db.Model):
    __tablename__ = "tasks"

    STATUS_VALUES   = ("Todo", "In Progress", "Done")
    PRIORITY_VALUES = ("Low", "Medium", "High")

    id          = db.Column(db.Integer, primary_key=True)
    project_id  = db.Column(db.Integer, db.ForeignKey("projects.id"), nullable=False)
    title       = db.Column(db.String(300), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status      = db.Column(db.String(20), nullable=False, default="Todo")
    priority    = db.Column(db.String(10), nullable=True)          # Low / Medium / High
    due_date    = db.Column(db.Date, nullable=True)
    created_at  = db.Column(db.DateTime, default=datetime.now(timezone.utc))
    updated_at  = db.Column(db.DateTime, default=datetime.now(timezone.utc),
                            onupdate=datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id":          self.id,
            "project_id":  self.project_id,
            "title":       self.title,
            "description": self.description,
            "status":      self.status,
            "priority":    self.priority,
            "due_date":    self.due_date.isoformat() if self.due_date else None,
            "created_at":  self.created_at.isoformat() if self.created_at else None,
            "updated_at":  self.updated_at.isoformat() if self.updated_at else None,
        }