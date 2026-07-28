import datetime

from app.services.conflict_engine import (
    Candidate, resolve_conflicts,
)
from app.models.incentive import (
    STATUS_ELIGIBLE, STATUS_INELIGIBLE, STATUS_PENDING_EXCEPTION,
    SOURCE_DT, SOURCE_WT, REASON_DT_EXISTS, REASON_HIGHER_WT_APPLIED,
)

D = datetime.date(2026, 6, 1)


def by_source(results, source_type, source_no):
    return next(r for r in results if r.source_type == source_type and r.source_no == source_no)


def test_dt_wt_tie_dt_wins():
    candidates = [
        Candidate("E1", D, SOURCE_DT, "DT1", 25, STATUS_ELIGIBLE, "Eligible"),
        Candidate("E1", D, SOURCE_WT, "WT1", 25, STATUS_ELIGIBLE, "Eligible"),
    ]
    result = resolve_conflicts(candidates)
    dt_r = by_source(result, SOURCE_DT, "DT1")
    wt_r = by_source(result, SOURCE_WT, "WT1")
    assert dt_r.status == STATUS_ELIGIBLE
    assert wt_r.status == STATUS_INELIGIBLE
    assert wt_r.reason_code == REASON_DT_EXISTS


def test_wt_higher_wins_but_suppressed_dt_still_labeled_dt_exists():
    candidates = [
        Candidate("E2", D, SOURCE_DT, "DT2", 25, STATUS_ELIGIBLE, "Eligible"),
        Candidate("E2", D, SOURCE_WT, "WT2", 30, STATUS_ELIGIBLE, "Eligible"),
    ]
    result = resolve_conflicts(candidates)
    dt_r = by_source(result, SOURCE_DT, "DT2")
    wt_r = by_source(result, SOURCE_WT, "WT2")
    assert wt_r.status == STATUS_ELIGIBLE
    assert dt_r.status == STATUS_INELIGIBLE
    assert dt_r.reason_code == REASON_DT_EXISTS  # fixed label, even though DT lost


def test_multiple_wt_same_day_only_highest_counted():
    candidates = [
        Candidate("E3", D, SOURCE_WT, "WT-L1", 10, STATUS_ELIGIBLE, "Eligible"),
        Candidate("E3", D, SOURCE_WT, "WT-L2", 15, STATUS_ELIGIBLE, "Eligible"),
    ]
    result = resolve_conflicts(candidates)
    winner = by_source(result, SOURCE_WT, "WT-L2")
    loser = by_source(result, SOURCE_WT, "WT-L1")
    assert winner.status == STATUS_ELIGIBLE
    assert loser.status == STATUS_INELIGIBLE
    assert loser.reason_code == REASON_HIGHER_WT_APPLIED
    eligible_count = sum(1 for r in result if r.status == STATUS_ELIGIBLE)
    assert eligible_count == 1  # exactly one incentive for the day


def test_pending_exception_holds_every_document_for_the_day():
    candidates = [
        Candidate("E4", D, SOURCE_DT, "DT4", 25, STATUS_PENDING_EXCEPTION, "Pending"),
        Candidate("E4", D, SOURCE_WT, "WT4", 10, STATUS_ELIGIBLE, "Eligible"),
    ]
    result = resolve_conflicts(candidates)
    assert all(r.status == STATUS_PENDING_EXCEPTION for r in result)


def test_different_employees_and_dates_do_not_interfere():
    candidates = [
        Candidate("E5", D, SOURCE_DT, "DT5", 25, STATUS_ELIGIBLE, "Eligible"),
        Candidate("E6", D, SOURCE_DT, "DT6", 25, STATUS_ELIGIBLE, "Eligible"),
        Candidate("E5", D + datetime.timedelta(days=1), SOURCE_WT, "WT5", 10, STATUS_ELIGIBLE, "Eligible"),
    ]
    result = resolve_conflicts(candidates)
    assert all(r.status == STATUS_ELIGIBLE for r in result)


def test_ineligible_candidate_untouched_by_conflict_resolution():
    candidates = [
        Candidate("E7", D, SOURCE_DT, "DT7", 0, STATUS_INELIGIBLE, "Hard ineligible complaint"),
    ]
    result = resolve_conflicts(candidates)
    assert result[0].status == STATUS_INELIGIBLE
    assert result[0].reason_code == "Hard ineligible complaint"
