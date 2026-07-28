"""Core eligibility engine - a direct translation of the "Eligibility Grid"
in the Rules sheet plus the locked clarifications from the requirements Q&A.

Pipeline for a single DT (see docs/requirement_1.md section 9):
    Employee Incentive flag -> DT Status Closed -> per-line eligibility grid
    lookup -> hard-ineligible short circuit -> conditional next-working-day
    SLA check -> aggregate to one DT-level outcome.

Delivery-status handling, in priority order:
  1. RETURN / PARTIAL_RETURN            -> always ELIGIBLE (delivery effort was made)
  2. DELIVERED                          -> ELIGIBLE regardless of Invoice Status
                                           (covers CLOSED+DELIVERED and the
                                           OPEN+DELIVERED combination confirmed
                                           eligible in the Q&A)
  3. COMPLAINT / POSTPONED (with reason)-> look up the Eligibility Grid row:
       - is_hard_ineligible=True         -> HARD_INELIGIBLE, kills the whole DT,
                                             no exception, no supervisor review
       - requires_exception=True         -> CONDITIONAL: search forward for the
                                             same Invoice Number resolved on a
                                             new DT/WT within the SLA window;
                                             resolved -> ELIGIBLE, else ->
                                             CONDITIONAL_UNRESOLVED (Supervisor
                                             exception queue)
       - requires_exception=False        -> ELIGIBLE or INELIGIBLE straight
                                             from the grid (no exception)
  4. POSTPONED with no reason recorded  -> ELIGIBLE (matches the grid's
                                           majority default for Postponed rows)
  5. missing/unrecognized status        -> DATA_ERROR (validation failure,
                                           never silently treated as eligible)
"""

from dataclasses import dataclass
from datetime import date
from typing import Optional

from app.models.dt import DTLine, DTHeader
from app.models.wt import WTLine, WTHeader
from app.models.masters import EligibilityRule
from app.services import sla as sla_service

RETURN_STATUSES = {"RETURN", "PARTIAL_RETURN"}
DELIVERED_STATUS = "DELIVERED"
COMPLAINT_STATUS = "COMPLAINT"
POSTPONED_STATUS = "POSTPONED"

OUT_ELIGIBLE = "ELIGIBLE"
OUT_HARD_INELIGIBLE = "HARD_INELIGIBLE"
OUT_CONDITIONAL_RESOLVED = "CONDITIONAL_RESOLVED"
OUT_CONDITIONAL_UNRESOLVED = "CONDITIONAL_UNRESOLVED"
OUT_DATA_ERROR = "DATA_ERROR"

DT_STATUS_NOT_READY = "NOT_READY"
DT_STATUS_ELIGIBLE = "ELIGIBLE"
DT_STATUS_INELIGIBLE = "INELIGIBLE"
DT_STATUS_PENDING_EXCEPTION = "PENDING_EXCEPTION"


@dataclass
class LineEvaluation:
    invoice_no: str
    delivery_status: Optional[str]
    complaint_reason: Optional[str]
    outcome: str
    detail: str


@dataclass
class DTEligibility:
    dt_no: str
    status: str
    reason_code: str
    trigger_line: Optional[LineEvaluation] = None


def _find_rule(invoice_status: str, delivery_status: str, complaint_reason: Optional[str]) -> Optional[EligibilityRule]:
    q = EligibilityRule.query.filter(
        EligibilityRule.invoice_status == (invoice_status or "").upper(),
        EligibilityRule.delivery_status == (delivery_status or "").upper(),
    )
    if complaint_reason:
        q = q.filter(EligibilityRule.complaint_reason == complaint_reason)
    else:
        q = q.filter(EligibilityRule.complaint_reason.is_(None))
    return q.first()


def _invoice_resolved_on_new_document(invoice_no: str, dt_no: str, from_date: date,
                                       deadline: date) -> bool:
    """True if the same Invoice Number appears, no longer as a complaint, on a
    new DT (dated after from_date, up to and including deadline, excluding the
    originating DT) or on any new WT line within the same window - per the
    locked B1b rule.
    """
    resolved_dt = (
        DTLine.query.join(DTHeader, DTLine.dt_no == DTHeader.dt_no)
        .filter(
            DTLine.invoice_no == invoice_no,
            DTLine.dt_no != dt_no,
            DTHeader.dt_date > from_date,
            DTHeader.dt_date <= deadline,
            DTLine.delivery_status != COMPLAINT_STATUS,
        )
        .first()
    )
    if resolved_dt:
        return True

    resolved_wt = (
        WTLine.query.join(WTHeader, WTLine.wt_no == WTHeader.wt_no)
        .filter(
            WTLine.line_invoice_number == invoice_no,
            WTHeader.delivery_date > from_date,
            WTHeader.delivery_date <= deadline,
        )
        .first()
    )
    return resolved_wt is not None


def evaluate_dt_line(line: DTLine, dt_date: date, dt_no: str,
                      sla_working_days: int, weekend_days: set, holiday_dates: set) -> LineEvaluation:
    status = (line.delivery_status or "").upper()
    reason = line.complaint_reason

    if not status:
        return LineEvaluation(line.invoice_no, status, reason, OUT_DATA_ERROR,
                               "Missing delivery status - cannot evaluate eligibility.")

    if status in RETURN_STATUSES:
        return LineEvaluation(line.invoice_no, status, reason, OUT_ELIGIBLE,
                               f"{status} treated as eligible - delivery effort was expended.")

    if status == DELIVERED_STATUS:
        return LineEvaluation(line.invoice_no, status, reason, OUT_ELIGIBLE,
                               "Delivered - eligible regardless of invoice status.")

    if status in (COMPLAINT_STATUS, POSTPONED_STATUS):
        rule = _find_rule(line.invoice_status, status, reason)

        if status == POSTPONED_STATUS and rule is None:
            # No specific postponement reason recorded: matches the grid's
            # majority default for Postponed rows (exception=No, Eligible).
            return LineEvaluation(line.invoice_no, status, reason, OUT_ELIGIBLE,
                                   "Postponed with no crew-fault reason recorded - eligible by default.")

        if rule is None:
            return LineEvaluation(line.invoice_no, status, reason, OUT_DATA_ERROR,
                                   f"No eligibility rule configured for ({line.invoice_status}, {status}, {reason!r}).")

        if not rule.requires_exception:
            outcome = OUT_ELIGIBLE if rule.outcome == "ELIGIBLE" else OUT_HARD_INELIGIBLE
            detail = ("Hard ineligible complaint - kills entire DT, no exception."
                      if outcome == OUT_HARD_INELIGIBLE else "Eligible per grid, no exception required.")
            return LineEvaluation(line.invoice_no, status, reason, outcome, detail)

        # Conditional: forward-looking SLA check
        deadline = sla_service.sla_deadline(dt_date, sla_working_days, weekend_days, holiday_dates)
        if _invoice_resolved_on_new_document(line.invoice_no, dt_no, dt_date, deadline):
            return LineEvaluation(line.invoice_no, status, reason, OUT_CONDITIONAL_RESOLVED,
                                   f"Invoice resolved on a new DT/WT within {sla_working_days} working day(s) - original DT remains eligible.")
        return LineEvaluation(line.invoice_no, status, reason, OUT_CONDITIONAL_UNRESOLVED,
                               f"Complaint '{reason}' unresolved within SLA window - Supervisor exception required.")

    return LineEvaluation(line.invoice_no, status, reason, OUT_DATA_ERROR,
                           f"Unrecognized delivery status '{status}'.")


def evaluate_dt(dt_header: DTHeader, sla_working_days: int, weekend_days: set,
                 holiday_dates: set) -> DTEligibility:
    if (dt_header.dt_status or "").upper() != "CLOSED":
        return DTEligibility(dt_header.dt_no, DT_STATUS_NOT_READY,
                              "DT Status is not Closed - not yet in scope for incentive processing.")

    line_evals = [
        evaluate_dt_line(line, dt_header.dt_date, dt_header.dt_no,
                          sla_working_days, weekend_days, holiday_dates)
        for line in dt_header.lines
    ]

    hard_hits = [le for le in line_evals if le.outcome == OUT_HARD_INELIGIBLE]
    if hard_hits:
        trigger = hard_hits[0]
        return DTEligibility(dt_header.dt_no, DT_STATUS_INELIGIBLE,
                              f"Hard ineligible complaint on DT: {trigger.complaint_reason}", trigger)

    data_errors = [le for le in line_evals if le.outcome == OUT_DATA_ERROR]
    if data_errors:
        trigger = data_errors[0]
        return DTEligibility(dt_header.dt_no, DT_STATUS_PENDING_EXCEPTION,
                              f"Data validation error: {trigger.detail}", trigger)

    unresolved = [le for le in line_evals if le.outcome == OUT_CONDITIONAL_UNRESOLVED]
    if unresolved:
        trigger = unresolved[0]
        return DTEligibility(dt_header.dt_no, DT_STATUS_PENDING_EXCEPTION,
                              f"Unresolved complaint pending Supervisor review: {trigger.complaint_reason}", trigger)

    return DTEligibility(dt_header.dt_no, DT_STATUS_ELIGIBLE, "Eligible")


@dataclass
class WTEligibility:
    wt_no: str
    status: str
    reason_code: str


def evaluate_wt(wt_header: WTHeader) -> WTEligibility:
    """WT eligibility gate. The source policy defines no line-level
    complaint/eligibility grid for WT (that grid is explicitly titled
    'Invoice Status (DT)'); by symmetry with the DT rule ("DT Status should
    be in Closed status"), a WT is only in-scope for incentive processing
    once its header status is CLOSED.
    """
    if (wt_header.wt_status or "").upper() != "CLOSED":
        return WTEligibility(wt_header.wt_no, DT_STATUS_NOT_READY,
                              "WT Status is not Closed - not yet in scope for incentive processing.")
    return WTEligibility(wt_header.wt_no, DT_STATUS_ELIGIBLE, "Eligible")
