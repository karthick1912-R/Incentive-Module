from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import current_user

from app.extensions import db
from app.models.user import User, ROLES
from app.routes.decorators import roles_required

users_bp = Blueprint("users", __name__, url_prefix="/users")


@users_bp.route("/")
@roles_required("ADMIN")
def list_users():
    users = User.query.order_by(User.username).all()
    return render_template("users/list.html", users=users, roles=ROLES)


@users_bp.route("/new", methods=["GET", "POST"])
@roles_required("ADMIN")
def new_user():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        if User.query.filter_by(username=username).first():
            flash(f"Username '{username}' already exists.", "danger")
            return render_template("users/form.html", user=None, roles=ROLES)
        user = User(
            username=username,
            full_name=request.form.get("full_name", "").strip(),
            role=request.form.get("role", "SUPERVISOR"),
        )
        user.set_password(request.form.get("password") or "changeme123")
        db.session.add(user)
        db.session.commit()
        flash(f"User '{username}' created.", "success")
        return redirect(url_for("users.list_users"))
    return render_template("users/form.html", user=None, roles=ROLES)


@users_bp.route("/<int:user_id>/edit", methods=["GET", "POST"])
@roles_required("ADMIN")
def edit_user(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        flash("User not found.", "danger")
        return redirect(url_for("users.list_users"))
    if request.method == "POST":
        user.full_name = request.form.get("full_name", "").strip()
        user.role = request.form.get("role", user.role)
        user.is_active_flag = request.form.get("is_active") == "on"
        new_password = request.form.get("password")
        if new_password:
            user.set_password(new_password)
        db.session.commit()
        flash(f"User '{user.username}' updated.", "success")
        return redirect(url_for("users.list_users"))
    return render_template("users/form.html", user=user, roles=ROLES)
