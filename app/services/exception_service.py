"""Helpers for reading/writing Exception Case state, shared by the
incentive calculator and the Supervisor/Manager review routes.
"""

from datetime import datetime, timezone

from app.extensions import db
from app.models.exception import (
    ExceptionCase, SOURCE_DT_COMPLAINT,
    STATUS_PENDING_SUPERVISOR, STATUS_PENDING_MANAGER,
    STATUS_APPROVED_ELIGIBLE, STATUS_APPROVED_INELIGIBLE,
    VERDICT_ELIGIBLE, VERDICT_INELIGIBLE,
)

NO_EXCEPTION = "NONE"
OPEN = "OPEN"
RESOLVED_ELIGIBLE = "RESOLVED_ELIGIBLE"
RESOLVED_INELIGIBLE = "RESOLVED_INELIGIBLE"


def dt_exception_summary(dt_no: str) -> str:
    """Aggregate verdict across every exception case tied to a DT.
    An open case anywhere holds the whole DT; if all are resolved, a single
    Ineligible verdict is enough to zero out the whole DT (per the CRM
    "Zeroed out entirely" rule); otherwise resolved-eligible.
    """
    cases = ExceptionCase.query.filter_by(dt_no=dt_no).all()
    if not cases:
        return NO_EXCEPTION
    if any(c.is_open() for c in cases):
        return OPEN
    if any(c.status == STATUS_APPROVED_INELIGIBLE for c in cases):
        return RESOLVED_INELIGIBLE
    return RESOLVED_ELIGIBLE


def get_or_create_dt_complaint_exception(dt_no: str, invoice_no: str, complaint_reason: str,
                                          delivery_date, emp_id=None) -> ExceptionCase:
    existing = ExceptionCase.query.filter_by(
        source_type=SOURCE_DT_COMPLAINT, dt_no=dt_no, invoice_no=invoice_no,
        complaint_reason=complaint_reason,
    ).first()
    if existing:
        return existing

    case = ExceptionCase(
        source_type=SOURCE_DT_COMPLAINT,
        dt_no=dt_no,
        invoice_no=invoice_no,
        complaint_reason=complaint_reason,
        delivery_date=delivery_date,
        emp_id=emp_id,
        status=STATUS_PENDING_SUPERVISOR,
    )
    db.session.add(case)
    db.session.flush()
    return case


def supervisor_decide(case: ExceptionCase, supervisor_id: int, verdict: str, remarks: str) -> None:
    if verdict not in (VERDICT_ELIGIBLE, VERDICT_INELIGIBLE):
        raise ValueError(f"Invalid supervisor verdict: {verdict}")
    if not remarks or not remarks.strip():
        raise ValueError("Supervisor remarks are mandatory.")
    case.supervisor_id = supervisor_id
    case.supervisor_verdict = verdict
    case.supervisor_remarks = remarks.strip()
    case.supervisor_decided_at = datetime.now(timezone.utc)
    case.status = STATUS_PENDING_MANAGER
    db.session.commit()


def manager_decide(case: ExceptionCase, manager_id: int, approve: bool, remarks: str = "") -> None:
    case.manager_id = manager_id
    case.manager_verdict = "APPROVED" if approve else "REJECTED"
    case.manager_remarks = (remarks or "").strip()
    case.manager_decided_at = datetime.now(timezone.utc)

    if approve:
        case.status = (STATUS_APPROVED_ELIGIBLE if case.supervisor_verdict == VERDICT_ELIGIBLE
                        else STATUS_APPROVED_INELIGIBLE)
    else:
        # Manager rejects the supervisor's recommendation -> flips it.
        case.status = (STATUS_APPROVED_INELIGIBLE if case.supervisor_verdict == VERDICT_ELIGIBLE
                        else STATUS_APPROVED_ELIGIBLE)
    db.session.commit()


def manager_bulk_decide(case_ids, manager_id: int, approve: bool, remarks: str = "") -> int:
    count = 0
    for case_id in case_ids:
        case = db.session.get(ExceptionCase, case_id)
        if case and case.status == STATUS_PENDING_MANAGER:
            manager_decide(case, manager_id, approve, remarks)
            count += 1
    return count
