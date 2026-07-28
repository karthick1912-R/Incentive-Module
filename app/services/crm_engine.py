"""CRM post-delivery cross-check engine (locked Section D logic).

Rules implemented, exactly as confirmed in the requirements Q&A:
  - Only CRM rows with Complaint Type == "During Delivery" are cross-checked.
    "PDC" rows are stored (already, at import time) for reporting only and
    are never touched by this engine.
  - Match key is Invoice Number AND SKU together (not Invoice Number alone) -
    only the specific matching line is affected.
  - The "1st Delivery Attempt" for an Invoice+SKU pair is the DT line with
    the earliest DT Date.
  - Window: the CRM Created Date must fall within `crm_match_window_days`
    (default 3) calendar days of that DT's date.
  - If the 1st-attempt DT line is already flagged Complaint for that SKU,
    the existing DT eligibility rules already cover it - no new action.
  - If the DT line is NOT flagged Complaint (CRM says complaint, DT doesn't),
    raise a CRM_MISMATCH Exception Case for that DT and send it to the
    Supervisor review queue.
  - A Supervisor/Manager Ineligible verdict on a CRM exception zeroes the
    incentive entirely for that employee on that date (no fallback to WT).
"""

from dataclasses import dataclass
from datetime import timedelta
from typing import Optional

from app.extensions import db
from app.models.crm import CRMComplaint
from app.models.dt import DTLine, DTHeader
from app.models.exception import ExceptionCase, SOURCE_CRM_MISMATCH, STATUS_PENDING_SUPERVISOR
from app.services.settings_service import get_crm_match_window_days

RESULT_PDC_EXCLUDED = "PDC_EXCLUDED"
RESULT_ALREADY_COMPLAINT = "ALREADY_COMPLAINT"
RESULT_MISMATCH_EXCEPTION_RAISED = "MISMATCH_EXCEPTION_RAISED"
RESULT_NO_MATCHING_DT = "NO_MATCHING_DT"
RESULT_ALREADY_PROCESSED = "ALREADY_PROCESSED"


@dataclass
class CRMCheckResult:
    crm_id: int
    status: str
    dt_no: Optional[str] = None
    exception_case_id: Optional[int] = None
    detail: str = ""


def _find_first_attempt(invoice_number: str, sku: str, created_date, window_days: int):
    """Earliest-dated DT line matching Invoice Number + SKU, whose DT date
    falls within `window_days` calendar days of the CRM Created Date."""
    candidates = (
        DTLine.query.join(DTHeader, DTLine.dt_no == DTHeader.dt_no)
        .filter(DTLine.invoice_no == invoice_number, DTLine.item == sku)
        .order_by(DTHeader.dt_date.asc())
        .all()
    )
    for line in candidates:
        dt_header = line.dt_header
        if abs((created_date - dt_header.dt_date).days) <= window_days:
            return line, dt_header
    return None, None


def process_crm_complaint(crm: CRMComplaint, window_days: Optional[int] = None) -> CRMCheckResult:
    if crm.cross_check_processed:
        return CRMCheckResult(crm.id, RESULT_ALREADY_PROCESSED, detail="Already processed.")

    if crm.is_pdc():
        crm.cross_check_processed = True
        return CRMCheckResult(crm.id, RESULT_PDC_EXCLUDED,
                               detail="PDC complaint - stored for reporting, excluded from eligibility engine.")

    if not crm.is_during_delivery():
        crm.cross_check_processed = True
        return CRMCheckResult(crm.id, RESULT_PDC_EXCLUDED,
                               detail=f"Complaint type '{crm.complaint_type}' is not 'During Delivery' - excluded.")

    if window_days is None:
        window_days = get_crm_match_window_days()

    line, dt_header = _find_first_attempt(crm.invoice_number, crm.sku, crm.created_date, window_days)
    if line is None:
        return CRMCheckResult(crm.id, RESULT_NO_MATCHING_DT,
                               detail="No DT line found for this Invoice+SKU within the match window.")

    crm.matched_dt_no = dt_header.dt_no

    if (line.delivery_status or "").upper() == "COMPLAINT":
        crm.cross_check_processed = True
        return CRMCheckResult(crm.id, RESULT_ALREADY_COMPLAINT, dt_no=dt_header.dt_no,
                               detail="DT already flagged this SKU as Complaint - existing eligibility rules apply.")

    existing = ExceptionCase.query.filter_by(
        source_type=SOURCE_CRM_MISMATCH, dt_no=dt_header.dt_no,
        invoice_no=crm.invoice_number, sku=crm.sku,
    ).first()
    if existing:
        crm.cross_check_processed = True
        return CRMCheckResult(crm.id, RESULT_MISMATCH_EXCEPTION_RAISED, dt_no=dt_header.dt_no,
                               exception_case_id=existing.id, detail="Exception case already exists.")

    exception_case = ExceptionCase(
        source_type=SOURCE_CRM_MISMATCH,
        dt_no=dt_header.dt_no,
        invoice_no=crm.invoice_number,
        sku=crm.sku,
        complaint_reason=crm.complaint_reason,
        delivery_date=dt_header.dt_date,
        status=STATUS_PENDING_SUPERVISOR,
    )
    db.session.add(exception_case)
    db.session.flush()

    crm.cross_check_processed = True
    return CRMCheckResult(crm.id, RESULT_MISMATCH_EXCEPTION_RAISED, dt_no=dt_header.dt_no,
                           exception_case_id=exception_case.id,
                           detail="CRM shows complaint but DT does not - raised for Supervisor review.")


def run_crm_cross_check(window_days: Optional[int] = None):
    results = []
    pending = CRMComplaint.query.filter_by(cross_check_processed=False).all()
    for crm in pending:
        results.append(process_crm_complaint(crm, window_days))
    db.session.commit()
    return results
