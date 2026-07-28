"""Excel importers for the three upload types (DT, WT, CRM complaint report),
matching the real column headers found in the source workbook's DT_LINES,
WT and 'Complaints List' sheets. Column lookup is by header name (not
position) so re-ordered columns don't break the import; missing required
columns or rows fail loudly into the per-row error log instead of being
silently skipped, per "proper validation and error handling".
"""

from datetime import datetime, date

import openpyxl

from app.extensions import db
from app.models.employee import Employee
from app.models.dt import DTHeader, DTLine, CREW_SLOTS
from app.models.wt import WTHeader, WTLine
from app.models.crm import CRMComplaint
from app.models.audit import UploadLog

CREW_COLUMNS = {
    "driver": ("Driver Emp ID", "Driver Emp Name"),
    "carp1": ("Carp1 Emp ID", "Carp1 Emp Name"),
    "carp2": ("Carp2 Emp ID", "Carp2 Emp Name"),
    "carp3": ("Carp3 Emp ID", "Carp3 Emp Name"),
    "carp4": ("Carp4 Emp ID", "Carp4 Emp Name"),
    "carp5": ("Carp5 Emp ID", "Carp5 Emp Name"),
    "carp6": ("Carp6 Emp ID", "Carp6 Emp Name"),
}


class ImportError_(Exception):
    pass


def _header_index(header_row):
    idx = {}
    for i, cell in enumerate(header_row):
        if cell:
            idx[str(cell).strip()] = i
    return idx


def _get(row, idx, col_name, required=False):
    i = idx.get(col_name)
    if i is None or i >= len(row):
        if required:
            raise ImportError_(f"Missing required column '{col_name}'")
        return None
    val = row[i]
    if isinstance(val, str):
        val = val.strip() or None
    return val


def _to_date(val):
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    if isinstance(val, str):
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
            try:
                return datetime.strptime(val.strip(), fmt).date()
            except ValueError:
                continue
    raise ImportError_(f"Unrecognized date value: {val!r}")


def _emp_id_str(val):
    if val is None:
        return None
    if isinstance(val, float) and val.is_integer():
        return str(int(val))
    return str(val).strip() or None


def _ensure_employee(emp_id, emp_name):
    if not emp_id:
        return
    employee = db.session.get(Employee, emp_id)
    if not employee:
        db.session.add(Employee(emp_id=emp_id, emp_name=emp_name or emp_id, designation=None))


def _load_rows(filepath, required_columns):
    """Finds the first worksheet whose header row contains every column in
    `required_columns` - uploaded workbooks may carry multiple sheets (rate
    tables, CRM extracts, etc.) alongside the actual data sheet, so picking
    sheet 0 blindly is not safe.
    """
    wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
    for ws in wb.worksheets:
        row_iter = ws.iter_rows(values_only=True)
        try:
            header = next(row_iter)
        except StopIteration:
            continue
        idx = _header_index(header)
        if all(col in idx for col in required_columns):
            return idx, row_iter

    sheet_names = ", ".join(ws.title for ws in wb.worksheets)
    raise ImportError_(
        f"No sheet with columns {required_columns} found. Sheets present: {sheet_names}"
    )


DT_REQUIRED_COLUMNS = ["DT No", "DT Date", "Invoice No", "Invoice Status (DT)", "Delivery Status"]
WT_REQUIRED_COLUMNS = ["WT Number", "WT Status", "Delivery Type", "WT Type", "Delivery Date"]
CRM_REQUIRED_COLUMNS = ["Invoice Number", "Complaint Type", "Created Date"]


def import_dt_lines(filepath, uploaded_by=None) -> UploadLog:
    idx, rows = _load_rows(filepath, DT_REQUIRED_COLUMNS)
    total = success = failed = 0
    errors = []

    for row_no, row in enumerate(rows, start=2):
        if row is None or all(v is None for v in row):
            continue
        total += 1
        try:
            dt_no = _get(row, idx, "DT No", required=True)
            invoice_no = _get(row, idx, "Invoice No", required=True)
            if not dt_no or not invoice_no:
                raise ImportError_("DT No and Invoice No are required.")

            header = db.session.get(DTHeader, dt_no)
            if header is None:
                dt_date = _to_date(_get(row, idx, "DT Date", required=True))
                header = DTHeader(
                    dt_no=dt_no,
                    dt_date=dt_date,
                    delivery_type=_get(row, idx, "Delivery Type", required=True),
                    dt_status=(_get(row, idx, "DT Status", required=True) or "").upper(),
                    type_local_upc=_get(row, idx, "Type", required=True),
                    team=_get(row, idx, "Team"),
                    truck=_get(row, idx, "Truck"),
                )
                for slot, (id_col, name_col) in CREW_COLUMNS.items():
                    emp_id = _emp_id_str(_get(row, idx, id_col))
                    emp_name = _get(row, idx, name_col)
                    _ensure_employee(emp_id, emp_name)
                    setattr(header, f"{slot}_emp_id", emp_id)
                db.session.add(header)
                db.session.flush()

            line = DTLine(
                dt_no=dt_no,
                source_line_id=str(_get(row, idx, "DT Line ID") or ""),
                invoice_no=invoice_no,
                invoice_status=(_get(row, idx, "Invoice Status (DT)", required=True) or "").upper(),
                delivery_status=(_get(row, idx, "Delivery Status") or "").upper() or None,
                complaint_reason=_get(row, idx, "Complaint Reason"),
                item=_get(row, idx, "Item"),
                description=_get(row, idx, "Description"),
                shipped_qty=_get(row, idx, "Shipped Qty"),
                invoice_qty=_get(row, idx, "Invoice Qty"),
                line_remarks=_get(row, idx, "Line Remarks"),
            )
            db.session.add(line)
            success += 1
        except ImportError_ as e:
            failed += 1
            errors.append(f"Row {row_no}: {e}")
        except Exception as e:  # defensive - never let one bad row abort the batch
            failed += 1
            errors.append(f"Row {row_no}: unexpected error - {e}")

    db.session.commit()
    log = UploadLog(file_type="DT", filename=str(filepath), uploaded_by=uploaded_by,
                     rows_total=total, rows_success=success, rows_failed=failed,
                     error_details="\n".join(errors) if errors else None)
    db.session.add(log)
    db.session.commit()
    return log


def import_wt(filepath, uploaded_by=None) -> UploadLog:
    idx, rows = _load_rows(filepath, WT_REQUIRED_COLUMNS)
    total = success = failed = 0
    errors = []

    for row_no, row in enumerate(rows, start=2):
        if row is None or all(v is None for v in row):
            continue
        total += 1
        try:
            wt_no = _get(row, idx, "WT Number", required=True)
            if not wt_no:
                raise ImportError_("WT Number is required.")

            header = db.session.get(WTHeader, wt_no)
            if header is None:
                header = WTHeader(
                    wt_no=wt_no,
                    wt_status=(_get(row, idx, "WT Status", required=True) or "").upper(),
                    delivery_type=_get(row, idx, "Delivery Type", required=True),
                    wt_type=_get(row, idx, "WT Type", required=True),
                    delivery_date=_to_date(_get(row, idx, "Delivery Date", required=True)),
                    work_date=_to_date(_get(row, idx, "Work Date")),
                    vehicle_number=_get(row, idx, "Vehicle Number"),
                    created_by=_get(row, idx, "Created By"),
                )
                for slot, (id_col, name_col) in CREW_COLUMNS.items():
                    emp_id = _emp_id_str(_get(row, idx, id_col))
                    emp_name = _get(row, idx, name_col)
                    _ensure_employee(emp_id, emp_name)
                    setattr(header, f"{slot}_emp_id", emp_id)
                db.session.add(header)
                db.session.flush()

            line_invoice = _get(row, idx, "Line Invoice Number")
            if line_invoice:
                line = WTLine(
                    wt_no=wt_no,
                    source_line_id=str(_get(row, idx, "Line ID") or ""),
                    line_status=(_get(row, idx, "Line Status") or "").upper() or None,
                    line_invoice_number=line_invoice,
                    item_no=_get(row, idx, "Item No"),
                    item_description=_get(row, idx, "Item Description"),
                    qty=_get(row, idx, "Qty"),
                )
                db.session.add(line)
            success += 1
        except ImportError_ as e:
            failed += 1
            errors.append(f"Row {row_no}: {e}")
        except Exception as e:
            failed += 1
            errors.append(f"Row {row_no}: unexpected error - {e}")

    db.session.commit()
    log = UploadLog(file_type="WT", filename=str(filepath), uploaded_by=uploaded_by,
                     rows_total=total, rows_success=success, rows_failed=failed,
                     error_details="\n".join(errors) if errors else None)
    db.session.add(log)
    db.session.commit()
    return log


def import_crm_complaints(filepath, uploaded_by=None) -> UploadLog:
    idx, rows = _load_rows(filepath, CRM_REQUIRED_COLUMNS)
    total = success = failed = 0
    errors = []

    for row_no, row in enumerate(rows, start=2):
        if row is None or all(v is None for v in row):
            continue
        total += 1
        try:
            invoice_number = _get(row, idx, "Invoice Number", required=True)
            complaint_type = _get(row, idx, "Complaint Type", required=True)
            created_date = _to_date(_get(row, idx, "Created Date", required=True))
            if not invoice_number or not complaint_type or not created_date:
                raise ImportError_("Invoice Number, Complaint Type and Created Date are required.")

            complaint = CRMComplaint(
                source_pdc_id=str(_get(row, idx, "PDC ID") or ""),
                invoice_number=invoice_number,
                complaint_type=complaint_type,
                header_status=_get(row, idx, "Header Status"),
                created_date=created_date,
                line_id=str(_get(row, idx, "Line ID") or ""),
                line_status=_get(row, idx, "Line Status"),
                sku=str(_get(row, idx, "SKU") or ""),
                complaint_reason=_get(row, idx, "Complaint Reason"),
                rto_number=str(_get(row, idx, "RTO Number") or "") or None,
                ticket_number=str(_get(row, idx, "Ticket Number") or "") or None,
            )
            db.session.add(complaint)
            success += 1
        except ImportError_ as e:
            failed += 1
            errors.append(f"Row {row_no}: {e}")
        except Exception as e:
            failed += 1
            errors.append(f"Row {row_no}: unexpected error - {e}")

    db.session.commit()
    log = UploadLog(file_type="CRM", filename=str(filepath), uploaded_by=uploaded_by,
                     rows_total=total, rows_success=success, rows_failed=failed,
                     error_details="\n".join(errors) if errors else None)
    db.session.add(log)
    db.session.commit()
    return log
