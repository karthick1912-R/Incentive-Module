import datetime

from app.extensions import db
from app.models.dt import DTHeader, DTLine
from app.services.eligibility_engine import (
    evaluate_dt, DT_STATUS_NOT_READY, DT_STATUS_ELIGIBLE,
    DT_STATUS_INELIGIBLE, DT_STATUS_PENDING_EXCEPTION,
)

WEEKEND = {6}  # Sunday
SLA_DAYS = 1


def make_dt(dt_no, dt_date, dt_status="CLOSED", driver="E1"):
    header = DTHeader(dt_no=dt_no, dt_date=dt_date, delivery_type="Customer Place",
                       dt_status=dt_status, type_local_upc="Local", driver_emp_id=None)
    db.session.add(header)
    db.session.flush()
    return header


def add_line(dt_no, invoice_no, invoice_status, delivery_status, complaint_reason=None):
    db.session.add(DTLine(dt_no=dt_no, invoice_no=invoice_no, invoice_status=invoice_status,
                           delivery_status=delivery_status, complaint_reason=complaint_reason))
    db.session.flush()


def test_dt_not_closed_is_not_ready(app):
    header = make_dt("DT1", datetime.date(2026, 6, 1), dt_status="OPEN")
    add_line("DT1", "INV1", "OPEN", "DELIVERED")
    result = evaluate_dt(header, SLA_DAYS, WEEKEND, set())
    assert result.status == DT_STATUS_NOT_READY


def test_closed_delivered_is_eligible(app):
    header = make_dt("DT2", datetime.date(2026, 6, 1))
    add_line("DT2", "INV2", "CLOSED", "DELIVERED")
    result = evaluate_dt(header, SLA_DAYS, WEEKEND, set())
    assert result.status == DT_STATUS_ELIGIBLE


def test_return_status_is_eligible(app):
    header = make_dt("DT3", datetime.date(2026, 6, 1))
    add_line("DT3", "INV3", "OPEN", "RETURN")
    result = evaluate_dt(header, SLA_DAYS, WEEKEND, set())
    assert result.status == DT_STATUS_ELIGIBLE


def test_partial_return_is_eligible(app):
    header = make_dt("DT3b", datetime.date(2026, 6, 1))
    add_line("DT3b", "INV3b", "OPEN", "PARTIAL_RETURN")
    result = evaluate_dt(header, SLA_DAYS, WEEKEND, set())
    assert result.status == DT_STATUS_ELIGIBLE


def test_open_plus_delivered_is_eligible(app):
    header = make_dt("DT4", datetime.date(2026, 6, 1))
    add_line("DT4", "INV4", "OPEN", "DELIVERED")
    result = evaluate_dt(header, SLA_DAYS, WEEKEND, set())
    assert result.status == DT_STATUS_ELIGIBLE


def test_handling_damage_wh_is_hard_ineligible_no_exception(app):
    header = make_dt("DT5", datetime.date(2026, 6, 1))
    add_line("DT5", "INV5", "OPEN", "COMPLAINT", "Handling Damage-WH")
    result = evaluate_dt(header, SLA_DAYS, WEEKEND, set())
    assert result.status == DT_STATUS_INELIGIBLE
    assert "Handling Damage-WH" in result.reason_code


def test_refixing_team_is_hard_ineligible_no_exception(app):
    header = make_dt("DT6", datetime.date(2026, 6, 1))
    add_line("DT6", "INV6", "OPEN", "COMPLAINT", "Refixing (Team)")
    result = evaluate_dt(header, SLA_DAYS, WEEKEND, set())
    assert result.status == DT_STATUS_INELIGIBLE
    assert "Refixing (Team)" in result.reason_code


def test_conditional_complaint_resolved_next_working_day_stays_eligible(app):
    make_dt("DT7", datetime.date(2026, 6, 2))
    add_line("DT7", "INV7", "OPEN", "COMPLAINT", "Wall Mounting")
    make_dt("DT8", datetime.date(2026, 6, 3))
    add_line("DT8", "INV7", "CLOSED", "DELIVERED")  # same invoice resolved on a new DT

    header = db.session.get(DTHeader, "DT7")
    result = evaluate_dt(header, SLA_DAYS, WEEKEND, set())
    assert result.status == DT_STATUS_ELIGIBLE


def test_conditional_complaint_unresolved_raises_pending_exception(app):
    header = make_dt("DT9", datetime.date(2026, 6, 4))
    add_line("DT9", "INV9", "OPEN", "COMPLAINT", "Inspection")
    result = evaluate_dt(header, SLA_DAYS, WEEKEND, set())
    assert result.status == DT_STATUS_PENDING_EXCEPTION


def test_postponed_with_no_reason_defaults_eligible(app):
    header = make_dt("DT10", datetime.date(2026, 6, 4))
    add_line("DT10", "INV10", "POSTPONED", "POSTPONED", None)
    result = evaluate_dt(header, SLA_DAYS, WEEKEND, set())
    assert result.status == DT_STATUS_ELIGIBLE


def test_postponed_crew_specific_issue_is_conditional(app):
    header = make_dt("DT11", datetime.date(2026, 6, 4))
    add_line("DT11", "INV11", "POSTPONED", "POSTPONED", "SC-Crew Specific issues")
    result = evaluate_dt(header, SLA_DAYS, WEEKEND, set())
    assert result.status == DT_STATUS_PENDING_EXCEPTION


def test_sla_deadline_skips_holiday_and_weekend(app):
    holidays = {datetime.date(2026, 6, 13)}  # Saturday configured as holiday
    make_dt("DT12", datetime.date(2026, 6, 12))  # Friday
    add_line("DT12", "INV12", "OPEN", "COMPLAINT", "Showroom Display Piece")
    # 06-13 Sat = holiday (skip), 06-14 Sun = weekend (skip), 06-15 Mon = 1st working day
    make_dt("DT13", datetime.date(2026, 6, 15))
    add_line("DT13", "INV12", "CLOSED", "DELIVERED")

    header = db.session.get(DTHeader, "DT12")
    result = evaluate_dt(header, 1, WEEKEND, holidays)
    assert result.status == DT_STATUS_ELIGIBLE
