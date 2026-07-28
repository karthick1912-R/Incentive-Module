from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from app.extensions import db

ROLE_ADMIN = "ADMIN"
ROLE_SUPERVISOR = "SUPERVISOR"
ROLE_MANAGER = "MANAGER"
ROLES = (ROLE_ADMIN, ROLE_SUPERVISOR, ROLE_MANAGER)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), nullable=False, default=ROLE_SUPERVISOR)
    is_active_flag = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    @property
    def is_active(self) -> bool:
        return self.is_active_flag

    def is_admin(self) -> bool:
        return self.role == ROLE_ADMIN

    def is_supervisor(self) -> bool:
        return self.role == ROLE_SUPERVISOR

    def is_manager(self) -> bool:
        return self.role == ROLE_MANAGER

    def __repr__(self):
        return f"<User {self.username} ({self.role})>"
