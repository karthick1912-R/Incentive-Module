from collections import defaultdict
from datetime import datetime

from flask import Blueprint, render_template, request
from sqlalchemy import func

from app.extensions import db
from app.models.employee import Employee
from app.models.incentive import (
    IncentiveResult, STATUS_ELIGIBLE, STATUS_INELIGIBLE, STATUS_PENDING_EXCEPTION,
    SOURCE_DT, SOURCE_WT, PAYMENT_APPROVED, PAYMENT_DISBURSED,
)
from app.routes.decorators import roles_required

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


def _date_filters(query, date_from, date_to):
    if date_from:
        query = query.filter(IncentiveResult.work_date >= date_from)
    if date_to:
        query = query.filter(IncentiveResult.work_date <= date_to)
    return query


def _parse_date(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


@reports_bp.route("/staff-eligibility")
@roles_required("ADMIN", "SUPERVISOR", "MANAGER")
def staff_eligibility():
    date_from = _parse_date(request.args.get("date_from"))
    date_to = _parse_date(request.args.get("date_to"))
    status_filter = request.args.get("status", "ALL")
    search = request.args.get("search", "").strip()

    employees_q = Employee.query
    if search:
        employees_q = employees_q.filter(
            (Employee.emp_id.ilike(f"%{search}%")) | (Employee.emp_name.ilike(f"%{search}%"))
        )
    employees = employees_q.order_by(Employee.emp_id).all()

    rows = []
    for emp in employees:
        results_q = IncentiveResult.query.filter_by(emp_id=emp.emp_id)
        results_q = _date_filters(results_q, date_from, date_to)
        results = results_q.all()

        if not emp.is_incentive_eligible():
            row = {
                "emp": emp, "status": "Not Eligible",
                "reason": "Employee designated as non-incentive eligible.",
                "dt_trips": 0, "wt_trips": 0,
                "eligible_trips": 0, "ineligible_trips": 0,
                "projected_amount": 0,
            }
        else:
            dt_trips = sum(1 for r in results if r.source_type == SOURCE_DT)
            wt_trips = sum(1 for r in results if r.source_type == SOURCE_WT)
            eligible = [r for r in results if r.status == STATUS_ELIGIBLE]
            ineligible = [r for r in results if r.status == STATUS_INELIGIBLE]
            pending = [r for r in results if r.status == STATUS_PENDING_EXCEPTION]
            projected = sum(float(r.payable_amount or 0) for r in eligible)

            if not results:
                overall_status, reason = "No Trips", ""
            elif eligible:
                overall_status, reason = "Eligible", ""
            elif pending:
                overall_status, reason = "Pending Exception", "Awaiting Supervisor/Manager review."
            else:
                overall_status = "Not Eligible"
                reason = ineligible[0].reason_code if ineligible else ""

            row = {
                "emp": emp, "status": overall_status, "reason": reason,
                "dt_trips": dt_trips, "wt_trips": wt_trips,
                "eligible_trips": len(eligible), "ineligible_trips": len(ineligible) + len(pending),
                "projected_amount": projected,
            }

        if status_filter == "ELIGIBLE" and row["status"] != "Eligible":
            continue
        if status_filter == "NOT_ELIGIBLE" and row["status"] == "Eligible":
            continue
        rows.append(row)

    return render_template("reports/staff_eligibility.html", rows=rows,
                            date_from=request.args.get("date_from", ""),
                            date_to=request.args.get("date_to", ""),
                            status_filter=status_filter, search=search)


@reports_bp.route("/dt-wt-performance")
@roles_required("ADMIN", "SUPERVISOR", "MANAGER")
def dt_wt_performance():
    date_from = _parse_date(request.args.get("date_from"))
    date_to = _parse_date(request.args.get("date_to"))
    doc_type = request.args.get("doc_type", "ALL")
    status_filter = request.args.get("status", "ALL")

    q = IncentiveResult.query.join(Employee, IncentiveResult.emp_id == Employee.emp_id)
    q = _date_filters(q, date_from, date_to)
    if doc_type in (SOURCE_DT, SOURCE_WT):
        q = q.filter(IncentiveResult.source_type == doc_type)
    if status_filter == "ELIGIBLE":
        q = q.filter(IncentiveResult.status == STATUS_ELIGIBLE)
    elif status_filter == "NOT_ELIGIBLE":
        q = q.filter(IncentiveResult.status != STATUS_ELIGIBLE)

    results = q.order_by(IncentiveResult.work_date.desc()).all()
    return render_template("reports/dt_wt_performance.html", results=results,
                            date_from=request.args.get("date_from", ""),
                            date_to=request.args.get("date_to", ""),
                            doc_type=doc_type, status_filter=status_filter)


@reports_bp.route("/day-wise-trips")
@roles_required("ADMIN", "SUPERVISOR", "MANAGER")
def day_wise_trips():
    date_from = _parse_date(request.args.get("date_from"))
    date_to = _parse_date(request.args.get("date_to"))

    q = IncentiveResult.query
    q = _date_filters(q, date_from, date_to)
    all_results = q.all()

    by_date = defaultdict(list)
    for r in all_results:
        by_date[r.work_date].append(r)

    day_rows = []
    for work_date, results in sorted(by_date.items(), reverse=True):
        trips = {(r.source_type, r.source_no) for r in results}
        staff = {r.emp_id for r in results}
        payable_total = sum(float(r.payable_amount or 0) for r in results if r.status == STATUS_ELIGIBLE)
        day_rows.append({
            "work_date": work_date, "trip_count": len(trips),
            "staff_count": len(staff), "payable_total": payable_total,
            "results": results,
        })

    return render_template("reports/day_wise_trips.html", day_rows=day_rows,
                            date_from=request.args.get("date_from", ""),
                            date_to=request.args.get("date_to", ""))


@reports_bp.route("/mark-payment", methods=["POST"])
@roles_required("ADMIN")
def mark_payment():
    result_ids = [int(rid) for rid in request.form.getlist("result_ids")]
    new_status = request.form.get("payment_status")
    if new_status in (PAYMENT_APPROVED, PAYMENT_DISBURSED):
        for rid in result_ids:
            result = db.session.get(IncentiveResult, rid)
            if result:
                result.payment_status = new_status
        db.session.commit()
    from flask import redirect, url_for
    return redirect(url_for("reports.dt_wt_performance"))
