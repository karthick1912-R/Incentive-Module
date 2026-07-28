from datetime import datetime

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import current_user

from app.extensions import db
from app.models.exception import (
    ExceptionCase, STATUS_PENDING_SUPERVISOR, STATUS_PENDING_MANAGER,
    VERDICT_ELIGIBLE, VERDICT_INELIGIBLE,
)
from app.routes.decorators import roles_required
from app.services.exception_service import supervisor_decide, manager_decide, manager_bulk_decide

exceptions_bp = Blueprint("exceptions", __name__, url_prefix="/exceptions")


@exceptions_bp.route("/")
@roles_required("ADMIN", "SUPERVISOR", "MANAGER")
def queue():
    emp_id = request.args.get("emp_id", "").strip()
    dt_no = request.args.get("dt_no", "").strip()
    delivery_date_str = request.args.get("delivery_date", "").strip()

    q = ExceptionCase.query
    if emp_id:
        q = q.filter(ExceptionCase.emp_id == emp_id)
    if dt_no:
        q = q.filter(ExceptionCase.dt_no == dt_no)
    if delivery_date_str:
        try:
            d = datetime.strptime(delivery_date_str, "%Y-%m-%d").date()
            q = q.filter(ExceptionCase.delivery_date == d)
        except ValueError:
            flash("Invalid delivery date filter.", "warning")

    cases = q.order_by(ExceptionCase.created_at.desc()).all()
    return render_template("exceptions/queue.html", cases=cases,
                            emp_id=emp_id, dt_no=dt_no, delivery_date=delivery_date_str,
                            STATUS_PENDING_SUPERVISOR=STATUS_PENDING_SUPERVISOR,
                            STATUS_PENDING_MANAGER=STATUS_PENDING_MANAGER)


@exceptions_bp.route("/<int:case_id>/supervisor-decide", methods=["POST"])
@roles_required("ADMIN", "SUPERVISOR")
def supervisor_decide_route(case_id):
    case = db.session.get(ExceptionCase, case_id)
    if case is None or case.status != STATUS_PENDING_SUPERVISOR:
        flash("Exception case not available for supervisor decision.", "danger")
        return redirect(url_for("exceptions.queue"))

    verdict = request.form.get("verdict")
    remarks = request.form.get("remarks", "")
    try:
        supervisor_decide(case, current_user.id, verdict, remarks)
        flash(f"Exception #{case.id} marked {verdict} by supervisor - sent to Manager for approval.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    return redirect(url_for("exceptions.queue"))


@exceptions_bp.route("/<int:case_id>/manager-decide", methods=["POST"])
@roles_required("ADMIN", "MANAGER")
def manager_decide_route(case_id):
    case = db.session.get(ExceptionCase, case_id)
    if case is None or case.status != STATUS_PENDING_MANAGER:
        flash("Exception case not available for manager decision.", "danger")
        return redirect(url_for("exceptions.queue"))

    approve = request.form.get("decision") == "approve"
    remarks = request.form.get("remarks", "")
    manager_decide(case, current_user.id, approve, remarks)
    flash(f"Exception #{case.id} {'approved' if approve else 'rejected'} by manager.", "success")
    return redirect(url_for("exceptions.queue"))


@exceptions_bp.route("/bulk-manager-decide", methods=["POST"])
@roles_required("ADMIN", "MANAGER")
def bulk_manager_decide():
    case_ids = [int(cid) for cid in request.form.getlist("case_ids")]
    approve = request.form.get("decision") == "approve"
    remarks = request.form.get("remarks", "")
    count = manager_bulk_decide(case_ids, current_user.id, approve, remarks)
    flash(f"{count} exception case(s) {'approved' if approve else 'rejected'} in bulk.", "success")
    return redirect(url_for("exceptions.queue"))
