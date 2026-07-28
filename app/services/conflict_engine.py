"""DT-vs-WT / multi-WT conflict resolution - the "one incentive per employee
per day" rule (Rules sheet rows 46-51, requirement_1.md section 8, and the
locked answers in Section C of the requirements Q&A).

Applied per (employee, work_date) group, in this order:
  1. Pending Exception Hold: if any candidate in the group is awaiting
     Supervisor/Manager decision, hold every candidate in the group -
     nothing is paid until the exception resolves.
  2. Multi-WT de-duplication: if more than one WT candidate is eligible,
     keep only the highest-amount one; every other WT is suppressed with
     reason "Higher WT Applied".
  3. Multi-DT de-duplication (symmetrical extension for the rare case of two
     DTs crewing the same employee on the same date): same rule, suppressed
     ones get "DT Exists" (a DT already/also exists for this employee/date).
  4. DT vs WT comparison: compare the two remaining amounts. Higher wins;
     an exact tie always goes to DT. The losing record - regardless of
     whether it was the DT or the WT - is always labeled "DT Exists", per
     the explicit locked answer: "Still 'DT exists' - fixed label regardless
     of direction."
"""

from collections import defaultdict
from dataclasses import dataclass, replace
from typing import List

from app.models.incentive import (
    STATUS_ELIGIBLE, STATUS_INELIGIBLE, STATUS_PENDING_EXCEPTION,
    SOURCE_DT, SOURCE_WT,
    REASON_DT_EXISTS, REASON_HIGHER_WT_APPLIED, REASON_PENDING_SUPERVISOR,
)


@dataclass
class Candidate:
    emp_id: str
    work_date: object  # datetime.date
    source_type: str  # DT / WT
    source_no: str
    rate_amount: float
    status: str  # ELIGIBLE / INELIGIBLE / PENDING_EXCEPTION
    reason_code: str
    delivery_type: str = None
    local_or_upc: str = None
    exception_case_id: int = None


def _reduce_same_type(candidates: List[Candidate], loser_reason: str) -> List[Candidate]:
    """Keeps the highest-amount candidate (first one seen on a tie), demotes
    every other candidate of the same document type in the list."""
    if len(candidates) <= 1:
        return candidates
    winner = max(candidates, key=lambda c: c.rate_amount)
    winner_used = False
    result = []
    for c in candidates:
        if not winner_used and c is winner:
            result.append(c)
            winner_used = True
        else:
            result.append(replace(c, status=STATUS_INELIGIBLE, rate_amount=c.rate_amount,
                                   reason_code=loser_reason))
    return result


def resolve_group(group: List[Candidate]) -> List[Candidate]:
    if any(c.status == STATUS_PENDING_EXCEPTION for c in group):
        # Pending Exception Hold: every document for this employee/date is
        # held - nothing is paid until the Supervisor/Manager decides.
        return [replace(c, status=STATUS_PENDING_EXCEPTION, reason_code=REASON_PENDING_SUPERVISOR)
                for c in group]

    finalized = [c for c in group if c.status != STATUS_ELIGIBLE]
    eligible = [c for c in group if c.status == STATUS_ELIGIBLE]

    dts = [c for c in eligible if c.source_type == SOURCE_DT]
    wts = [c for c in eligible if c.source_type == SOURCE_WT]

    dts = _reduce_same_type(dts, REASON_DT_EXISTS)
    wts = _reduce_same_type(wts, REASON_HIGHER_WT_APPLIED)

    winning_dt = next((c for c in dts if c.status == STATUS_ELIGIBLE), None)
    winning_wt = next((c for c in wts if c.status == STATUS_ELIGIBLE), None)

    resolved_dts = list(dts)
    resolved_wts = list(wts)

    if winning_dt and winning_wt:
        if winning_dt.rate_amount >= winning_wt.rate_amount:
            # Tie or DT higher -> DT always wins.
            resolved_wts = [replace(c, status=STATUS_INELIGIBLE, reason_code=REASON_DT_EXISTS)
                             if c is winning_wt else c for c in resolved_wts]
        else:
            resolved_dts = [replace(c, status=STATUS_INELIGIBLE, reason_code=REASON_DT_EXISTS)
                             if c is winning_dt else c for c in resolved_dts]

    return finalized + resolved_dts + resolved_wts


def resolve_conflicts(candidates: List[Candidate]) -> List[Candidate]:
    groups = defaultdict(list)
    for c in candidates:
        groups[(c.emp_id, c.work_date)].append(c)

    result = []
    for group in groups.values():
        result.extend(resolve_group(group))
    return result
