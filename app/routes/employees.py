from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from app.extensions import db
from app.models.employee import Employee, INCENTIVE_YES, INCENTIVE_NO
from app.models.incentive import IncentiveResult, SOURCE_DT, SOURCE_WT
from app.routes.decorators import roles_required

employees_bp = Blueprint("employees", __name__, url_prefix="/employees")


@employees_bp.route("/")
@roles_required("ADMIN", "SUPERVISOR", "MANAGER")
def list_employees():
    employees = Employee.query.order_by(Employee.emp_id).all()
    return render_template("employees/list.html", employees=employees)


@employees_bp.route("/new", methods=["GET", "POST"])
@roles_required("ADMIN")
def new_employee():
    if request.method == "POST":
        emp_id = request.form.get("emp_id", "").strip()
        if not emp_id:
            flash("Employee ID is required.", "danger")
            return render_template("employees/form.html", employee=None)
        if db.session.get(Employee, emp_id):
            flash(f"Employee {emp_id} already exists.", "danger")
            return render_template("employees/form.html", employee=None)
        employee = Employee(
            emp_id=emp_id,
            emp_name=request.form.get("emp_name", "").strip(),
            designation=request.form.get("designation", "").strip(),
            incentive_flag=INCENTIVE_YES if request.form.get("incentive_flag") == "YES" else INCENTIVE_NO,
        )
        db.session.add(employee)
        db.session.commit()
        flash(f"Employee {emp_id} created.", "success")
        return redirect(url_for("employees.list_employees"))
    return render_template("employees/form.html", employee=None)


@employees_bp.route("/<emp_id>/edit", methods=["GET", "POST"])
@roles_required("ADMIN")
def edit_employee(emp_id):
    employee = db.session.get(Employee, emp_id)
    if employee is None:
        flash("Employee not found.", "danger")
        return redirect(url_for("employees.list_employees"))
    if request.method == "POST":
        employee.emp_name = request.form.get("emp_name", "").strip()
        employee.designation = request.form.get("designation", "").strip()
        employee.incentive_flag = INCENTIVE_YES if request.form.get("incentive_flag") == "YES" else INCENTIVE_NO
        db.session.commit()
        flash(f"Employee {emp_id} updated.", "success")
        return redirect(url_for("employees.list_employees"))
    return render_template("employees/form.html", employee=employee)


@employees_bp.route("/search")
@login_required
def search_view():
    """Search-only Employee View: no listing on load, only the search bar.
    Details and trip history render only once a search query is submitted.
    """
    query = request.args.get("q", "").strip()
    employee = None
    results = []
    if query:
        employee = Employee.query.filter(
            (Employee.emp_id == query) | (Employee.emp_name.ilike(f"%{query}%"))
        ).first()
        if employee:
            results = (
                IncentiveResult.query.filter_by(emp_id=employee.emp_id)
                .order_by(IncentiveResult.work_date.desc())
                .all()
            )
    return render_template("employees/search.html", query=query, employee=employee, results=results,
                            SOURCE_DT=SOURCE_DT, SOURCE_WT=SOURCE_WT)
