import datetime

from app.extensions import db
from app.models.dt import DTHeader, DTLine
from app.models.crm import CRMComplaint
from app.models.exception import ExceptionCase, SOURCE_CRM_MISMATCH
from app.services.crm_engine import (
    process_crm_complaint, RESULT_PDC_EXCLUDED, RESULT_ALREADY_COMPLAINT,
    RESULT_MISMATCH_EXCEPTION_RAISED, RESULT_NO_MATCHING_DT,
)


def make_dt_line(dt_no, dt_date, invoice_no, item, delivery_status):
    db.session.add(DTHeader(dt_no=dt_no, dt_date=dt_date, delivery_type="Customer Place",
                             dt_status="CLOSED", type_local_upc="Local"))
    db.session.flush()
    db.session.add(DTLine(dt_no=dt_no, invoice_no=invoice_no, invoice_status="CLOSED",
                           delivery_status=delivery_status, item=item))
    db.session.flush()


def test_pdc_complaint_excluded_no_exception(app):
    complaint = CRMComplaint(invoice_number="INV1", complaint_type="PDC",
                              created_date=datetime.date(2026, 6, 1), sku="SKU1")
    db.session.add(complaint)
    db.session.flush()
    result = process_crm_complaint(complaint, window_days=3)
    assert result.status == RESULT_PDC_EXCLUDED
    assert ExceptionCase.query.count() == 0


def test_during_delivery_mismatch_raises_exception(app):
    make_dt_line("DT1", datetime.date(2026, 6, 1), "INV2", "SKU2", "DELIVERED")
    complaint = CRMComplaint(invoice_number="INV2", complaint_type="During Delivery",
                              created_date=datetime.date(2026, 6, 2), sku="SKU2",
                              complaint_reason="Wrong Collection")
    db.session.add(complaint)
    db.session.flush()
    result = process_crm_complaint(complaint, window_days=3)
    assert result.status == RESULT_MISMATCH_EXCEPTION_RAISED
    case = db.session.get(ExceptionCase, result.exception_case_id)
    assert case.source_type == SOURCE_CRM_MISMATCH
    assert case.dt_no == "DT1"


def test_during_delivery_already_complaint_no_new_exception(app):
    make_dt_line("DT2", datetime.date(2026, 6, 1), "INV3", "SKU3", "COMPLAINT")
    complaint = CRMComplaint(invoice_number="INV3", complaint_type="During Delivery",
                              created_date=datetime.date(2026, 6, 2), sku="SKU3")
    db.session.add(complaint)
    db.session.flush()
    result = process_crm_complaint(complaint, window_days=3)
    assert result.status == RESULT_ALREADY_COMPLAINT
    assert ExceptionCase.query.count() == 0


def test_no_matching_dt_within_window(app):
    complaint = CRMComplaint(invoice_number="INV4", complaint_type="During Delivery",
                              created_date=datetime.date(2026, 6, 2), sku="SKU4")
    db.session.add(complaint)
    db.session.flush()
    result = process_crm_complaint(complaint, window_days=3)
    assert result.status == RESULT_NO_MATCHING_DT


def test_invoice_matches_but_different_sku_does_not_cross_check(app):
    make_dt_line("DT3", datetime.date(2026, 6, 1), "INV5", "SKU-REAL", "DELIVERED")
    complaint = CRMComplaint(invoice_number="INV5", complaint_type="During Delivery",
                              created_date=datetime.date(2026, 6, 2), sku="SKU-DIFFERENT")
    db.session.add(complaint)
    db.session.flush()
    result = process_crm_complaint(complaint, window_days=3)
    assert result.status == RESULT_NO_MATCHING_DT
