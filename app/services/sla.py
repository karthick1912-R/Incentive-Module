"""Working-day arithmetic for the "next working day" SLA rule:
weekends (configurable, default Sunday only per policy) and public holidays
configured in the Holiday master are skipped.
"""

from datetime import date, timedelta

from app.models.masters import Holiday
from app.services.settings_service import get_weekend_day_indices


def is_working_day(d: date, weekend_days: set, holiday_dates: set) -> bool:
    return d.weekday() not in weekend_days and d not in holiday_dates


def working_days_between(start: date, end: date, weekend_days=None, holiday_dates=None) -> int:
    """Count working days strictly after `start` up to and including `end`."""
    if weekend_days is None:
        weekend_days = get_weekend_day_indices()
    if holiday_dates is None:
        holiday_dates = _all_holiday_dates()

    count = 0
    cursor = start
    while cursor < end:
        cursor += timedelta(days=1)
        if is_working_day(cursor, weekend_days, holiday_dates):
            count += 1
    return count


def sla_deadline(start: date, sla_working_days: int, weekend_days=None, holiday_dates=None) -> date:
    """The last calendar date, N working days after `start`, by which the
    invoice must reappear resolved."""
    if weekend_days is None:
        weekend_days = get_weekend_day_indices()
    if holiday_dates is None:
        holiday_dates = _all_holiday_dates()

    cursor = start
    remaining = sla_working_days
    while remaining > 0:
        cursor += timedelta(days=1)
        if is_working_day(cursor, weekend_days, holiday_dates):
            remaining -= 1
    return cursor


def _all_holiday_dates() -> set:
    return {h.date for h in Holiday.query.all()}
