import datetime

from app.extensions import db
from app.models.incentive import (
    IncentiveResult, STATUS_ELIGIBLE, STATUS_INELIGIBLE, STATUS_PENDING_EXCEPTION,
    SOURCE_DT, SOURCE_WT, REASON_DT_EXISTS, REASON_HIGHER_WT_APPLIED,
    REASON_EMPLOYEE_NOT_INCENTIVE_ELIGIBLE, REASON_NON_INCENTIVIZED_TYPE,
    REASON_EXCEPTION_REJECTED,
)
from app.models.exception import ExceptionCase, STATUS_PENDING_SUPERVISOR
from app.services.incentive_calculator import run_calculation
from app.services.exception_service import supervisor_decide, manager_decide


def results_for(emp_id, source_no=None):
    q = IncentiveResult.query.filter_by(emp_id=emp_id)
    if source_no:
        q = q.filter_by(source_no=source_no)
    return q.all()


def test_scenario_a_handling_damage_wh_kills_dt(seeded_app):
    run_calculation()
    for emp_id in ("E001", "E002"):
        r = results_for(emp_id, "DT-A01")[0]
        assert r.status == STATUS_INELIGIBLE
        assert r.payable_amount == 0
        assert "Handling Damage-WH" in r.reason_code


def test_scenario_b_refixing_team_kills_dt(seeded_app):
    run_calculation()
    for emp_id in ("E006", "E007"):
        r = results_for(emp_id, "DT-B01")[0]
        assert r.status == STATUS_INELIGIBLE
        assert "Refixing (Team)" in r.reason_code


def test_scenario_c_resolved_conditional_complaint_stays_eligible(seeded_app):
    run_calculation()
    r = results_for("E003", "DT-C01")[0]
    assert r.status == STATUS_ELIGIBLE
    assert float(r.payable_amount) == 25.0


def test_scenario_d_unresolved_then_supervisor_and_manager_approve(seeded_app):
    run_calculation()
    r = results_for("E001", "DT-D01")[0]
    assert r.status == STATUS_PENDING_EXCEPTION

    case = ExceptionCase.query.filter_by(dt_no="DT-D01").first()
    assert case is not None and case.status == STATUS_PENDING_SUPERVISOR

    supervisor_decide(case, supervisor_id=1, verdict="ELIGIBLE", remarks="Verified with customer.")
    manager_decide(case, manager_id=1, approve=True)

    run_calculation()
    r = results_for("E001", "DT-D01")[0]
    assert r.status == STATUS_ELIGIBLE
    assert float(r.payable_amount) == 25.0


def test_scenario_e_unresolved_then_rejected_pays_zero(seeded_app):
    run_calculation()
    case = ExceptionCase.query.filter_by(dt_no="DT-E01").first()
    supervisor_decide(case, supervisor_id=1, verdict="INELIGIBLE", remarks="Crew's fault confirmed.")
    manager_decide(case, manager_id=1, approve=True)

    run_calculation()
    r = results_for("E006", "DT-E01")[0]
    assert r.status == STATUS_INELIGIBLE
    assert float(r.payable_amount) == 0
    assert r.reason_code == REASON_EXCEPTION_REJECTED


def test_scenario_f_return_is_eligible(seeded_app):
    run_calculation()
    r = results_for("E003", "DT-F01")[0]
    assert r.status == STATUS_ELIGIBLE


def test_scenario_g_open_plus_delivered_is_eligible(seeded_app):
    run_calculation()
    r = results_for("E008", "DT-G01")[0]
    assert r.status == STATUS_ELIGIBLE


def test_scenario_h_partial_return_is_eligible(seeded_app):
    run_calculation()
    r = results_for("E002", "DT-H01")[0]
    assert r.status == STATUS_ELIGIBLE


def test_scenario_i_employee_incentive_flag_no_overrides(seeded_app):
    run_calculation()
    r_excluded = results_for("E004", "DT-I01")[0]
    assert r_excluded.status == STATUS_INELIGIBLE
    assert r_excluded.reason_code == REASON_EMPLOYEE_NOT_INCENTIVE_ELIGIBLE
    assert float(r_excluded.payable_amount) == 0

    r_normal = results_for("E005", "DT-I01")[0]
    assert r_normal.status == STATUS_ELIGIBLE


def test_scenario_j_dt_wt_tie_dt_wins(seeded_app):
    run_calculation()
    dt_r = results_for("E006", "DT-J01")[0]
    wt_r = results_for("E006", "WT-J01")[0]
    assert dt_r.status == STATUS_ELIGIBLE
    assert wt_r.status == STATUS_INELIGIBLE
    assert wt_r.reason_code == REASON_DT_EXISTS
    # Rule 1: exactly one incentive for this employee on this date.
    same_day = [r for r in IncentiveResult.query.filter_by(emp_id="E006", work_date=datetime.date(2026, 6, 7)).all()]
    assert sum(1 for r in same_day if r.status == STATUS_ELIGIBLE) == 1


def test_scenario_k_wt_higher_wins_dt_still_labeled_dt_exists(seeded_app):
    run_calculation()
    dt_r = results_for("E007", "DT-K01")[0]
    wt_r = results_for("E007", "WT-K01")[0]
    assert wt_r.status == STATUS_ELIGIBLE
    assert float(wt_r.payable_amount) == 30.0  # UPC Project Delivery
    assert dt_r.status == STATUS_INELIGIBLE
    assert dt_r.reason_code == REASON_DT_EXISTS


def test_scenario_l_multiple_wt_same_day_only_highest_counted(seeded_app):
    run_calculation()
    winner = results_for("E008", "WT-L02")[0]
    loser = results_for("E008", "WT-L01")[0]
    assert winner.status == STATUS_ELIGIBLE
    assert float(winner.payable_amount) == 30.0
    assert loser.status == STATUS_INELIGIBLE
    assert loser.reason_code == REASON_HIGHER_WT_APPLIED


def test_scenario_m_others_delivery_type_non_incentivized(seeded_app):
    run_calculation()
    r = results_for("E003", "WT-M01")[0]
    assert r.status == STATUS_INELIGIBLE
    assert r.reason_code == REASON_NON_INCENTIVIZED_TYPE
    assert float(r.payable_amount) == 0


def test_scenario_n_open_dt_not_processed_at_all(seeded_app):
    run_calculation()
    assert results_for("E002", "DT-N01") == []


def test_scenario_o_crm_mismatch_raises_exception(seeded_app):
    run_calculation()
    case = ExceptionCase.query.filter_by(dt_no="DT-O01").first()
    assert case is not None
    assert case.status == STATUS_PENDING_SUPERVISOR
    # Held pending: no payout yet for either crew member on that date.
    r = results_for("E002", "DT-O01")[0]
    assert r.status == STATUS_PENDING_EXCEPTION


def test_scenario_p_pdc_complaint_excluded(seeded_app):
    run_calculation()
    from app.models.crm import CRMComplaint
    pdc = CRMComplaint.query.filter_by(complaint_type="PDC").first()
    assert pdc.cross_check_processed is True
    # No exception raised purely from the PDC row (the During Delivery row
    # on the same invoice/SKU is what raises DT-O01's exception).
    cases_for_pdc_invoice = ExceptionCase.query.filter_by(dt_no="DT-O01").count()
    assert cases_for_pdc_invoice == 1  # exactly one, from the During Delivery row


def test_scenario_q_crm_already_complaint_no_new_exception(seeded_app):
    run_calculation()
    # DT-C01/DT-C02 already resolved the complaint via SLA; CRM confirming
    # the same SKU was a complaint must not create a second exception case.
    assert ExceptionCase.query.filter_by(dt_no="DT-C01").count() == 0
    r = results_for("E003", "DT-C01")[0]
    assert r.status == STATUS_ELIGIBLE


def test_scenario_r_sla_skips_holiday_and_weekend(seeded_app):
    run_calculation()
    r = results_for("E003", "DT-R01")[0]
    assert r.status == STATUS_ELIGIBLE


def test_rule_one_incentive_per_employee_per_day_across_whole_dataset(seeded_app):
    run_calculation()
    from collections import defaultdict
    by_day = defaultdict(list)
    for r in IncentiveResult.query.all():
        by_day[(r.emp_id, r.work_date)].append(r)
    for (emp_id, work_date), rows in by_day.items():
        eligible = [r for r in rows if r.status == STATUS_ELIGIBLE]
        assert len(eligible) <= 1, f"{emp_id} on {work_date} has {len(eligible)} eligible payouts"


def test_recalculation_is_idempotent(seeded_app):
    run_calculation()
    first_count = IncentiveResult.query.count()
    run_calculation()
    second_count = IncentiveResult.query.count()
    assert first_count == second_count  # upsert, not duplicate rows
