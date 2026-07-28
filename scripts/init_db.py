"""Creates all tables and seeds the Rate Master, Eligibility Grid, System
Settings defaults, and the three default users (Admin / Supervisor /
Manager). Safe to re-run - every insert is guarded against duplicates.

Usage: python scripts/init_db.py
"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from app.extensions import db
from app.models.user import User, ROLE_ADMIN, ROLE_SUPERVISOR, ROLE_MANAGER
from app.services.rules_data import seed_rate_master, seed_eligibility_grid
from app.services.settings_service import ensure_defaults

DEFAULT_USERS = [
    ("admin", "admin123", "System Administrator", ROLE_ADMIN),
    ("supervisor1", "super123", "Delivery Supervisor", ROLE_SUPERVISOR),
    ("manager1", "manager123", "Operations Manager", ROLE_MANAGER),
]


def main():
    app = create_app()
    with app.app_context():
        db.create_all()
        seed_rate_master(db)
        seed_eligibility_grid(db)
        ensure_defaults()

        for username, password, full_name, role in DEFAULT_USERS:
            if not User.query.filter_by(username=username).first():
                user = User(username=username, full_name=full_name, role=role)
                user.set_password(password)
                db.session.add(user)
        db.session.commit()

        print("Database initialized.")
        print("Default users:")
        for username, password, _, role in DEFAULT_USERS:
            print(f"  {username} / {password}  ({role})")


if __name__ == "__main__":
    main()
