"""Canonical seed data for the Rate Master and Eligibility Grid, transcribed
verbatim from the 'Rules' sheet of Incentive_Policy_application.xlsx, plus
the rate correction and alias locked in the requirements Q&A
(PHOTOSHOOT/MARKETING corrected from 10/15 to 25/30; WT data spells
"Project Del.-IE" as "Project delivery").

Used by both scripts/seed_data.py and the test suite, so the engine is
always exercised against the same source-of-truth rule set.
"""

RATE_MASTER_ROWS = [
    # document_type, delivery_type, aliases, used_for, local_rate, upc_rate
    ("DT", "Customer Place", "", "Fresh Delivery", 25, 30),
    ("WT", "Project Del.-IE", "Project delivery|Project Delivery", "Project Delivery", 25, 30),
    ("WT", "Item Dropping/Extra Manpower", "Item Dropping|Extra Manpower", "Customer Delivery Support", 10, 15),
    ("WT", "STN", "", "Stock Transfer", 10, 15),
    ("WT", "COMPLAINT-PDC", "Complaint-PDC|Complaint PDC", "Complaint - PDC", 10, 15),
    # Corrected in the requirements Q&A (Section A) from 10/15 to 25/30 - same
    # tier as Fresh Delivery / Project Delivery.
    ("WT", "PHOTOSHOOT/MARKETING", "Photoshoot|Marketing", "Marketing Activity Out of WH", 25, 30),
]

# (invoice_status, delivery_status, complaint_reason, requires_exception, outcome, is_hard_ineligible)
ELIGIBILITY_GRID_ROWS = [
    ("CLOSED", "DELIVERED", None, False, "ELIGIBLE", False),

    ("OPEN", "COMPLAINT", "After Use Damage", True, "CONDITIONAL", False),
    ("OPEN", "COMPLAINT", "Handling Damage-(Others)", True, "CONDITIONAL", False),
    ("OPEN", "COMPLAINT", "Handling Damage-WH", False, "INELIGIBLE", True),
    ("OPEN", "COMPLAINT", "Inspection", True, "CONDITIONAL", False),
    ("OPEN", "COMPLAINT", "Picture and Content Issues", True, "CONDITIONAL", False),
    ("OPEN", "COMPLAINT", "Refixing (Cust)", True, "CONDITIONAL", False),
    ("OPEN", "COMPLAINT", "Refixing (Team)", False, "INELIGIBLE", True),
    ("OPEN", "COMPLAINT", "Showroom Display Piece", True, "CONDITIONAL", False),
    ("OPEN", "COMPLAINT", "Supplier Packing - Labelling/Color/ Style variation", True, "CONDITIONAL", False),
    ("OPEN", "COMPLAINT", "Supplier Packing - Missing Part", True, "CONDITIONAL", False),
    ("OPEN", "COMPLAINT", "Supplier Quality – Malfunction", True, "CONDITIONAL", False),
    ("OPEN", "COMPLAINT", "Supplier Quality – Mfg. Defect", True, "CONDITIONAL", False),
    ("OPEN", "COMPLAINT", "Supplier Quality - Paint Issue", True, "CONDITIONAL", False),
    ("OPEN", "COMPLAINT", "Wall Mounting", True, "CONDITIONAL", False),
    ("OPEN", "COMPLAINT", "Warehouse Repack pc", True, "CONDITIONAL", False),
    ("OPEN", "COMPLAINT", "Wrong Collection", True, "CONDITIONAL", False),

    ("POSTPONED", "POSTPONED", "Cus-Cust. Not Avail.", False, "ELIGIBLE", False),
    ("POSTPONED", "POSTPONED", "Cus-Cust. Not Reachable", False, "ELIGIBLE", False),
    ("POSTPONED", "POSTPONED", "Cus-Cust. Premises Not Ready", False, "ELIGIBLE", False),
    ("POSTPONED", "POSTPONED", "Cus-Incorrect Area", False, "ELIGIBLE", False),
    ("POSTPONED", "POSTPONED", "Cus-Incorrect Mobile.No", False, "ELIGIBLE", False),
    ("POSTPONED", "POSTPONED", "Cus-Space Issue", False, "ELIGIBLE", False),
    ("POSTPONED", "POSTPONED", "Cus-Stair/Lifting Issue", False, "ELIGIBLE", False),
    ("POSTPONED", "POSTPONED", "SC-Crew Specific issues", True, "CONDITIONAL", False),
    ("POSTPONED", "POSTPONED", "SC-Wrong Collection", False, "ELIGIBLE", False),
    ("POSTPONED", "POSTPONED", "SC-Manpower Issue", False, "ELIGIBLE", False),
    ("POSTPONED", "POSTPONED", "SC-Vehicle Issue", False, "ELIGIBLE", False),
    ("POSTPONED", "POSTPONED", "Sale-Incorrect Address", False, "ELIGIBLE", False),
    ("POSTPONED", "POSTPONED", "Sale-Elevator Issue", False, "ELIGIBLE", False),
    ("POSTPONED", "POSTPONED", "Sale-Wrong Billing", False, "ELIGIBLE", False),
    ("POSTPONED", "POSTPONED", "Sale-Incorrect Info.", False, "ELIGIBLE", False),
]


def seed_rate_master(db):
    from app.models.masters import RateMaster
    for document_type, delivery_type, aliases, used_for, local_rate, upc_rate in RATE_MASTER_ROWS:
        exists = RateMaster.query.filter_by(document_type=document_type, delivery_type=delivery_type).first()
        if not exists:
            db.session.add(RateMaster(
                document_type=document_type, delivery_type=delivery_type, aliases=aliases,
                used_for=used_for, local_rate=local_rate, upc_rate=upc_rate, active=True,
            ))
    db.session.commit()


def seed_eligibility_grid(db):
    from app.models.masters import EligibilityRule
    for invoice_status, delivery_status, complaint_reason, requires_exception, outcome, is_hard in ELIGIBILITY_GRID_ROWS:
        exists = EligibilityRule.query.filter_by(
            invoice_status=invoice_status, delivery_status=delivery_status, complaint_reason=complaint_reason,
        ).first()
        if not exists:
            db.session.add(EligibilityRule(
                invoice_status=invoice_status, delivery_status=delivery_status,
                complaint_reason=complaint_reason, requires_exception=requires_exception,
                outcome=outcome, is_hard_ineligible=is_hard,
            ))
    db.session.commit()
