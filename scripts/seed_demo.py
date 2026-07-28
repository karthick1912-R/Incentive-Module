"""Loads a curated demo dataset that deliberately exercises every business
rule described in docs/ - not a random data dump, but one small scenario per
rule so the calculation results are easy to verify by hand. See the
scenario comments below; each one is also asserted against in tests/.

Usage: python scripts/seed_demo.py   (run scripts/init_db.py first)
"""

import datetime
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from app.extensions import db
from app.models.employee import Employee, INCENTIVE_YES, INCENTIVE_NO
from app.models.dt import DTHeader, DTLine
from app.models.wt import WTHeader, WTLine
from app.models.crm import CRMComplaint
from app.models.masters import Holiday

D = datetime.date


def emp(emp_id, name, designation, incentive=INCENTIVE_YES):
    if not db.session.get(Employee, emp_id):
        db.session.add(Employee(emp_id=emp_id, emp_name=name, designation=designation, incentive_flag=incentive))


def dt(dt_no, dt_date, delivery_type, dt_status, type_local_upc, driver=None, carp1=None, carp2=None):
    if db.session.get(DTHeader, dt_no):
        return
    db.session.add(DTHeader(
        dt_no=dt_no, dt_date=dt_date, delivery_type=delivery_type, dt_status=dt_status,
        type_local_upc=type_local_upc, driver_emp_id=driver, carp1_emp_id=carp1, carp2_emp_id=carp2,
    ))
    db.session.flush()


def dt_line(dt_no, invoice_no, invoice_status, delivery_status, complaint_reason=None,
            item=None, line_remarks=None):
    db.session.add(DTLine(
        dt_no=dt_no, invoice_no=invoice_no, invoice_status=invoice_status,
        delivery_status=delivery_status, complaint_reason=complaint_reason,
        item=item, line_remarks=line_remarks,
    ))


def wt(wt_no, wt_status, delivery_type, wt_type, delivery_date, driver=None, carp1=None):
    if db.session.get(WTHeader, wt_no):
        return
    db.session.add(WTHeader(
        wt_no=wt_no, wt_status=wt_status, delivery_type=delivery_type, wt_type=wt_type,
        delivery_date=delivery_date, work_date=delivery_date, driver_emp_id=driver, carp1_emp_id=carp1,
    ))
    db.session.flush()


def wt_line(wt_no, line_status, line_invoice_number):
    db.session.add(WTLine(wt_no=wt_no, line_status=line_status, line_invoice_number=line_invoice_number))


def crm(invoice_number, sku, complaint_type, created_date, complaint_reason=None, source_pdc_id=None):
    db.session.add(CRMComplaint(
        source_pdc_id=source_pdc_id, invoice_number=invoice_number, complaint_type=complaint_type,
        header_status="OPEN", created_date=created_date, line_id="1", line_status="OPEN",
        sku=sku, complaint_reason=complaint_reason,
    ))


def seed():
    # --- Employees -----------------------------------------------------
    emp("E001", "Ali Hassan", "Light Vehicle Driver")
    emp("E002", "Ramesh Kumar", "Carpenter")
    emp("E003", "Suresh Babu", "Light Vehicle Driver")
    emp("E004", "John Doe", "Light Vehicle Driver", incentive=INCENTIVE_NO)  # globally excluded
    emp("E005", "Fatima Noor", "Carpenter")
    emp("E006", "Vikram Singh", "Light Vehicle Driver")
    emp("E007", "Amit Shah", "Carpenter")
    emp("E008", "Sara Ahmed", "Carpenter")
    db.session.commit()

    # --- Holiday used by the SLA scenario (R) ---------------------------
    if not db.session.get(Holiday, D(2026, 6, 13)):
        db.session.add(Holiday(date=D(2026, 6, 13), description="Test Public Holiday"))
    db.session.commit()

    # A. Hard ineligible complaint - Handling Damage-WH kills the whole DT
    dt("DT-A01", D(2026, 6, 1), "Customer Place", "CLOSED", "Local", driver="E001", carp1="E002")
    dt_line("DT-A01", "INV-A1", "OPEN", "COMPLAINT", "Handling Damage-WH", item="SKU-A1")

    # B. Hard ineligible complaint - Refixing (Team) kills the whole DT
    dt("DT-B01", D(2026, 6, 1), "Customer Place", "CLOSED", "Local", driver="E006", carp1="E007")
    dt_line("DT-B01", "INV-B1", "OPEN", "COMPLAINT", "Refixing (Team)", item="SKU-B1")

    # C. Conditional complaint RESOLVED within the SLA window -> stays eligible.
    # Also doubles as the CRM "DT already shows complaint" branch (see CRM-Q).
    dt("DT-C01", D(2026, 6, 2), "Customer Place", "CLOSED", "Local", driver="E003", carp1="E005")
    dt_line("DT-C01", "INV-C1", "OPEN", "COMPLAINT", "Wall Mounting", item="SKU-C1")
    dt("DT-C02", D(2026, 6, 3), "Customer Place", "CLOSED", "Local", driver="E003")
    dt_line("DT-C02", "INV-C1", "CLOSED", "DELIVERED", item="SKU-C1")  # same invoice, resolved next working day

    # D. Conditional complaint UNRESOLVED -> Supervisor Eligible -> Manager approves -> paid
    dt("DT-D01", D(2026, 6, 4), "Customer Place", "CLOSED", "Local", driver="E001", carp1="E002")
    dt_line("DT-D01", "INV-D1", "OPEN", "COMPLAINT", "Inspection", item="SKU-D1")

    # E. Conditional complaint UNRESOLVED -> Supervisor Ineligible -> Manager approves -> 0 AED
    dt("DT-E01", D(2026, 6, 4), "Customer Place", "CLOSED", "Local", driver="E006", carp1="E007")
    dt_line("DT-E01", "INV-E1", "OPEN", "COMPLAINT", "Wrong Collection", item="SKU-E1")

    # F. RETURN delivery status -> Eligible (delivery effort was made)
    dt("DT-F01", D(2026, 6, 5), "Customer Place", "CLOSED", "Local", driver="E003", carp1="E005")
    dt_line("DT-F01", "INV-F1", "OPEN", "RETURN", line_remarks="Not delivered - no stock", item="SKU-F1")

    # G. OPEN invoice + DELIVERED status -> Eligible
    dt("DT-G01", D(2026, 6, 5), "Customer Place", "CLOSED", "Local", driver="E008", carp1="E001")
    dt_line("DT-G01", "INV-G1", "OPEN", "DELIVERED", item="SKU-G1")

    # H. PARTIAL_RETURN -> Eligible (documented extension of the RETURN rule)
    dt("DT-H01", D(2026, 6, 6), "Customer Place", "CLOSED", "Local", driver="E002", carp1="E003")
    dt_line("DT-H01", "INV-H1", "OPEN", "PARTIAL_RETURN", line_remarks="1pc pending", item="SKU-H1")

    # I. Employee Master incentive flag = No overrides everything for that employee only
    dt("DT-I01", D(2026, 6, 6), "Customer Place", "CLOSED", "Local", driver="E004", carp1="E005")
    dt_line("DT-I01", "INV-I1", "CLOSED", "DELIVERED", item="SKU-I1")

    # J. DT vs WT same day, EQUAL amount -> tie always goes to DT
    dt("DT-J01", D(2026, 6, 7), "Customer Place", "CLOSED", "Local", driver="E006")
    dt_line("DT-J01", "INV-J1", "CLOSED", "DELIVERED", item="SKU-J1")
    wt("WT-J01", "CLOSED", "Project delivery", "Local", D(2026, 6, 7), driver="E006")
    wt_line("WT-J01", "CLOSED", "INV-J2")

    # K. DT vs WT same day, WT HIGHER -> WT wins, but the suppressed DT is
    # still labeled "DT Exists" (fixed label regardless of direction).
    dt("DT-K01", D(2026, 6, 8), "Customer Place", "CLOSED", "Local", driver="E007")
    dt_line("DT-K01", "INV-K1", "CLOSED", "DELIVERED", item="SKU-K1")
    wt("WT-K01", "CLOSED", "Project delivery", "UPC", D(2026, 6, 8), driver="E007")
    wt_line("WT-K01", "CLOSED", "INV-K2")

    # L. Multiple WT same day -> only the higher-amount WT counts, the other
    # is suppressed with reason "Higher WT Applied".
    wt("WT-L01", "CLOSED", "STN", "Local", D(2026, 6, 9), driver="E008")
    wt_line("WT-L01", "CLOSED", "INV-L1")
    wt("WT-L02", "CLOSED", "Project delivery", "UPC", D(2026, 6, 9), driver="E008")
    wt_line("WT-L02", "CLOSED", "INV-L2")

    # M. "OTHERS" delivery type -> non-incentivized, always 0 AED
    wt("WT-M01", "CLOSED", "OTHERS", "Local", D(2026, 6, 10), driver="E003")
    wt_line("WT-M01", "CLOSED", "INV-M1")

    # N. DT header not CLOSED -> ignored entirely until closed (no result row at all)
    dt("DT-N01", D(2026, 6, 10), "Customer Place", "OPEN", "Local", driver="E002")
    dt_line("DT-N01", "INV-N1", "OPEN", "DELIVERED", item="SKU-N1")

    # O. CRM cross-check MISMATCH: CRM says "During Delivery" complaint for
    # this Invoice+SKU, but the DT line shows no complaint -> raises an
    # Exception Case for the Supervisor queue.
    dt("DT-O01", D(2026, 6, 11), "Customer Place", "CLOSED", "Local", driver="E002", carp1="E008")
    dt_line("DT-O01", "INV-O1", "CLOSED", "DELIVERED", item="SKU-999")
    crm("INV-O1", "SKU-999", "During Delivery", D(2026, 6, 12), complaint_reason="Wrong Collection")

    # P. CRM "PDC" type complaint -> stored for reporting only, excluded
    # from the eligibility engine entirely (no exception raised).
    crm("INV-O1", "SKU-999", "PDC", D(2026, 6, 12), complaint_reason="Complaint - PDC", source_pdc_id="PDC-1")

    # Q. CRM says complaint AND the DT's first attempt already shows
    # Complaint for that Invoice+SKU -> existing eligibility rules apply,
    # no new exception (reuses DT-C01/DT-C02 from scenario C above).
    crm("INV-C1", "SKU-C1", "During Delivery", D(2026, 6, 3), complaint_reason="Wall Mounting")

    # R. SLA "next working day" correctly skips both the configured holiday
    # (2026-06-13) and the following Sunday (2026-06-14), landing the
    # deadline on Monday 2026-06-15 - the resolving DT lands exactly there.
    dt("DT-R01", D(2026, 6, 12), "Customer Place", "CLOSED", "Local", driver="E003")
    dt_line("DT-R01", "INV-R1", "OPEN", "COMPLAINT", "Showroom Display Piece", item="SKU-R1")
    dt("DT-R02", D(2026, 6, 15), "Customer Place", "CLOSED", "Local", driver="E003")
    dt_line("DT-R02", "INV-R1", "CLOSED", "DELIVERED", item="SKU-R1")

    db.session.commit()
    print("Demo dataset loaded (scenarios A-R).")


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        seed()
