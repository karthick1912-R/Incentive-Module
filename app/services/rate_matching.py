"""Matches a DT/WT's raw 'Delivery Type' text against the Rate Master.

Live trip data uses display-name variants of the same delivery type the
rate table defines (e.g. rate table "Project Del.-IE" vs WT data
"Project delivery" - flagged as contradiction C1 in the requirements Q&A
and carried forward as "same type, different label"). Matching is done on
a normalized (lower-cased, punctuation-stripped) form of the canonical name
and any configured aliases, so both spellings resolve to the same rate row.
"OTHERS" has no rate row at all -> intentionally non-incentivized.
"""

import re

from app.models.masters import RateMaster


def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (text or "").lower())


def match_rate(document_type: str, delivery_type_raw: str) -> RateMaster:
    target = normalize(delivery_type_raw)
    if not target:
        return None
    for rate in RateMaster.query.filter_by(document_type=document_type, active=True).all():
        names = [rate.delivery_type] + rate.alias_list()
        if any(normalize(n) == target for n in names):
            return rate
    return None
