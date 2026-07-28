from app.extensions import db


class WTHeader(db.Model):
    """Work Tracker header. The source workbook carries two separate date
    fields - 'Delivery Date' (when the trip actually happens) and 'Work Date'
    (when the WT was scheduled/created). For the "same day, one incentive"
    conflict rule we compare against DT Date, so `delivery_date` (the trip
    date) is the field used by the incentive engine; `work_date` is kept for
    reference/reporting only.
    """

    __tablename__ = "wt_headers"

    wt_no = db.Column(db.String(20), primary_key=True)
    wt_status = db.Column(db.String(20), nullable=False)  # OPEN / CLOSED
    delivery_type = db.Column(db.String(64), nullable=False)  # e.g. "Project delivery", "OTHERS"
    wt_type = db.Column(db.String(10), nullable=False)  # Local / UPC
    delivery_date = db.Column(db.Date, nullable=False, index=True)
    work_date = db.Column(db.Date)
    vehicle_number = db.Column(db.String(32))
    created_by = db.Column(db.String(64))

    driver_emp_id = db.Column(db.String(20), db.ForeignKey("employees.emp_id"))
    carp1_emp_id = db.Column(db.String(20), db.ForeignKey("employees.emp_id"))
    carp2_emp_id = db.Column(db.String(20), db.ForeignKey("employees.emp_id"))
    carp3_emp_id = db.Column(db.String(20), db.ForeignKey("employees.emp_id"))
    carp4_emp_id = db.Column(db.String(20), db.ForeignKey("employees.emp_id"))
    carp5_emp_id = db.Column(db.String(20), db.ForeignKey("employees.emp_id"))
    carp6_emp_id = db.Column(db.String(20), db.ForeignKey("employees.emp_id"))

    lines = db.relationship("WTLine", backref="wt_header", cascade="all, delete-orphan")

    def crew_emp_ids(self):
        ids = [
            self.driver_emp_id, self.carp1_emp_id, self.carp2_emp_id,
            self.carp3_emp_id, self.carp4_emp_id, self.carp5_emp_id, self.carp6_emp_id,
        ]
        return [e for e in ids if e]

    def __repr__(self):
        return f"<WTHeader {self.wt_no} {self.delivery_date}>"


class WTLine(db.Model):
    __tablename__ = "wt_lines"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    wt_no = db.Column(db.String(20), db.ForeignKey("wt_headers.wt_no"), nullable=False, index=True)
    source_line_id = db.Column(db.String(32))
    line_status = db.Column(db.String(20))  # OPEN / CLOSED
    line_invoice_number = db.Column(db.String(32), index=True)
    item_no = db.Column(db.String(64))
    item_description = db.Column(db.String(255))
    qty = db.Column(db.Numeric(10, 2))

    def __repr__(self):
        return f"<WTLine {self.wt_no}/{self.line_invoice_number}>"
