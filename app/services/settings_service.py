"""Read/write access to admin-configurable SystemSetting rows, with defaults
matching the policy document ("SLA days must be configurable by Admin").
"""

from app.extensions import db
from app.models.masters import SystemSetting

DEFAULTS = {
    "sla_working_days": ("1", "Number of working days allowed for a conditional complaint's invoice to reappear resolved before it becomes a Supervisor exception."),
    "weekend_days": ("SUN", "Comma-separated weekday abbreviations treated as non-working days (MON,TUE,WED,THU,FRI,SAT,SUN)."),
    "crm_upload_frequency_days": ("3", "How often (days) the CRM complaint report is expected to be uploaded."),
    "crm_match_window_days": ("3", "Max days between CRM complaint Created Date and the matched DT date for the cross-check to apply."),
}

_WEEKDAY_ABBR = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]


def ensure_defaults():
    for key, (value, description) in DEFAULTS.items():
        if not db.session.get(SystemSetting, key):
            db.session.add(SystemSetting(key=key, value=value, description=description))
    db.session.commit()


def get_setting(key: str) -> str:
    row = db.session.get(SystemSetting, key)
    if row:
        return row.value
    return DEFAULTS[key][0]


def set_setting(key: str, value: str):
    row = db.session.get(SystemSetting, key)
    if row:
        row.value = value
    else:
        description = DEFAULTS.get(key, (None, None))[1]
        row = SystemSetting(key=key, value=value, description=description)
        db.session.add(row)
    db.session.commit()


def get_sla_working_days() -> int:
    return int(get_setting("sla_working_days"))


def get_weekend_day_indices() -> set:
    """Returns a set of Python weekday() ints (Mon=0..Sun=6) treated as weekend."""
    abbrs = [a.strip().upper() for a in get_setting("weekend_days").split(",") if a.strip()]
    return {_WEEKDAY_ABBR.index(a) for a in abbrs if a in _WEEKDAY_ABBR}


def get_crm_match_window_days() -> int:
    return int(get_setting("crm_match_window_days"))
