"""Orchestrates the full incentive calculation pipeline (requirement_1.md
section 9 / the system-prompt's 8-step pipeline):

    Employee Master eligibility -> DT/WT status gate -> eligibility grid ->
    hard/conditional complaint handling -> CRM cross-check exceptions ->
    Supervisor/Manager review overrides -> DT vs WT conflict resolution ->
    final IncentiveResult rows.

Running the calculation is idempotent and safe to re-run (Phase 9
"Reprocessing"): each (employee, work_date, source_type, source_no) row is
upserted, and a new CalculationBatch marks who ran it and when.
"""

from datetime import datetime, timezone, date

from app.extensions import db
from app.models.employee import Employee
from app.models.dt import DTHeader
from app.models.wt import WTHeader
from app.models.masters import Holiday
from app.models.incentive import (
    CalculationBatch, IncentiveResult,
    STATUS_ELIGIBLE, STATUS_INELIGIBLE, STATUS_PENDING_EXCEPTION,
    SOURCE_DT, SOURCE_WT,
    REASON_EMPLOYEE_NOT_INCENTIVE_ELIGIBLE, REASON_NON_INCENTIVIZED_TYPE,
    REASON_PENDING_SUPERVISOR, REASON_EXCEPTION_REJECTED, REASON_ELIGIBLE,
)
from app.services import crm_engine, exception_service
from app.services.conflict_engine import Candidate, resolve_conflicts
from app.services.eligibility_engine import (
    evaluate_dt, evaluate_wt,
    DT_STATUS_NOT_READY, DT_STATUS_ELIGIBLE, DT_STATUS_INELIGIBLE, DT_STATUS_PENDING_EXCEPTION,
    OUT_CONDITIONAL_UNRESOLVED,
)
from app.services.rate_matching import match_rate
from app.services.settings_service import get_sla_working_days, get_weekend_day_indices


def _build_dt_candidates(dt_header: DTHeader, sla_days, weekend_days, holidays):
    candidates = []
    dt_elig = evaluate_dt(dt_header, sla_days, weekend_days, holidays)
    if dt_elig.status == DT_STATUS_NOT_READY:
        return candidates

    rate = match_rate("DT", dt_header.delivery_type)

    if dt_elig.status == DT_STATUS_PENDING_EXCEPTION and dt_elig.trigger_line \
            and dt_elig.trigger_line.outcome == OUT_CONDITIONAL_UNRESOLVED:
        exception_service.get_or_create_dt_complaint_exception(
            dt_header.dt_no, dt_elig.trigger_line.invoice_no,
            dt_elig.trigger_line.complaint_reason, dt_header.dt_date,
        )

    exc_summary = exception_service.dt_exception_summary(dt_header.dt_no)

    for emp_id in dt_header.crew_emp_ids():
        employee = db.session.get(Employee, emp_id)
        base = dict(emp_id=emp_id, work_date=dt_header.dt_date, source_type=SOURCE_DT,
                    source_no=dt_header.dt_no, delivery_type=dt_header.delivery_type,
                    local_or_upc=dt_header.type_local_upc)

        if not employee or not employee.is_incentive_eligible():
            candidates.append(Candidate(**base, rate_amount=0, status=STATUS_INELIGIBLE,
                                         reason_code=REASON_EMPLOYEE_NOT_INCENTIVE_ELIGIBLE))
            continue

        if rate is None:
            candidates.append(Candidate(**base, rate_amount=0, status=STATUS_INELIGIBLE,
                                         reason_code=REASON_NON_INCENTIVIZED_TYPE))
            continue

        amount = float(rate.rate_for(dt_header.type_local_upc))

        if dt_elig.status == DT_STATUS_INELIGIBLE:
            candidates.append(Candidate(**base, rate_amount=0, status=STATUS_INELIGIBLE,
                                         reason_code=dt_elig.reason_code))
            continue

        if exc_summary == exception_service.OPEN:
            candidates.append(Candidate(**base, rate_amount=amount, status=STATUS_PENDING_EXCEPTION,
                                         reason_code=REASON_PENDING_SUPERVISOR))
        elif exc_summary == exception_service.RESOLVED_INELIGIBLE:
            candidates.append(Candidate(**base, rate_amount=0, status=STATUS_INELIGIBLE,
                                         reason_code=REASON_EXCEPTION_REJECTED))
        else:  # NO_EXCEPTION or RESOLVED_ELIGIBLE
            candidates.append(Candidate(**base, rate_amount=amount, status=STATUS_ELIGIBLE,
                                         reason_code=REASON_ELIGIBLE))

    return candidates


def _build_wt_candidates(wt_header: WTHeader):
    candidates = []
    wt_elig = evaluate_wt(wt_header)
    if wt_elig.status == DT_STATUS_NOT_READY:
        return candidates

    rate = match_rate("WT", wt_header.delivery_type)

    for emp_id in wt_header.crew_emp_ids():
        employee = db.session.get(Employee, emp_id)
        base = dict(emp_id=emp_id, work_date=wt_header.delivery_date, source_type=SOURCE_WT,
                    source_no=wt_header.wt_no, delivery_type=wt_header.delivery_type,
                    local_or_upc=wt_header.wt_type)

        if not employee or not employee.is_incentive_eligible():
            candidates.append(Candidate(**base, rate_amount=0, status=STATUS_INELIGIBLE,
                                         reason_code=REASON_EMPLOYEE_NOT_INCENTIVE_ELIGIBLE))
            continue

        if rate is None:
            candidates.append(Candidate(**base, rate_amount=0, status=STATUS_INELIGIBLE,
                                         reason_code=REASON_NON_INCENTIVIZED_TYPE))
            continue

        amount = float(rate.rate_for(wt_header.wt_type))
        candidates.append(Candidate(**base, rate_amount=amount, status=STATUS_ELIGIBLE,
                                     reason_code=REASON_ELIGIBLE))

    return candidates


def run_calculation(period_start: date = None, period_end: date = None, run_by: int = None) -> CalculationBatch:
    crm_engine.run_crm_cross_check()

    sla_days = get_sla_working_days()
    weekend_days = get_weekend_day_indices()
    holidays = {h.date for h in Holiday.query.all()}

    batch = CalculationBatch(
        period_start=period_start or date.min, period_end=period_end or date.max, run_by=run_by,
    )
    db.session.add(batch)
    db.session.flush()

    all_candidates = []

    dt_query = DTHeader.query
    if period_start:
        dt_query = dt_query.filter(DTHeader.dt_date >= period_start)
    if period_end:
        dt_query = dt_query.filter(DTHeader.dt_date <= period_end)
    for dt_header in dt_query.all():
        all_candidates.extend(_build_dt_candidates(dt_header, sla_days, weekend_days, holidays))

    wt_query = WTHeader.query
    if period_start:
        wt_query = wt_query.filter(WTHeader.delivery_date >= period_start)
    if period_end:
        wt_query = wt_query.filter(WTHeader.delivery_date <= period_end)
    for wt_header in wt_query.all():
        all_candidates.extend(_build_wt_candidates(wt_header))

    resolved = resolve_conflicts(all_candidates)

    for c in resolved:
        payable = c.rate_amount if c.status == STATUS_ELIGIBLE else 0
        existing = IncentiveResult.query.filter_by(
            emp_id=c.emp_id, work_date=c.work_date,
            source_type=c.source_type, source_no=c.source_no,
        ).first()
        if existing:
            existing.batch_id = batch.id
            existing.delivery_type = c.delivery_type
            existing.local_or_upc = c.local_or_upc
            existing.rate_amount = c.rate_amount
            existing.payable_amount = payable
            existing.status = c.status
            existing.reason_code = c.reason_code
            existing.calculated_at = datetime.now(timezone.utc)
        else:
            db.session.add(IncentiveResult(
                batch_id=batch.id, emp_id=c.emp_id, work_date=c.work_date,
                source_type=c.source_type, source_no=c.source_no,
                delivery_type=c.delivery_type, local_or_upc=c.local_or_upc,
                rate_amount=c.rate_amount, payable_amount=payable,
                status=c.status, reason_code=c.reason_code,
            ))

    db.session.commit()
    return batch
