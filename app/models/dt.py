from app.extensions import db

CREW_SLOTS = ["driver", "carp1", "carp2", "carp3", "carp4", "carp5", "carp6"]


class DTHeader(db.Model):
    """Delivery Tracker header: one trip, one driver, up to six carpenters."""

    __tablename__ = "dt_headers"

    dt_no = db.Column(db.String(20), primary_key=True)
    dt_date = db.Column(db.Date, nullable=False, index=True)
    delivery_type = db.Column(db.String(64), nullable=False)  # e.g. "Customer Place"
    dt_status = db.Column(db.String(20), nullable=False)  # CLOSED / OPEN
    type_local_upc = db.Column(db.String(10), nullable=False)  # Local / UPC
    team = db.Column(db.String(64))
    truck = db.Column(db.String(32))

    driver_emp_id = db.Column(db.String(20), db.ForeignKey("employees.emp_id"))
    carp1_emp_id = db.Column(db.String(20), db.ForeignKey("employees.emp_id"))
    carp2_emp_id = db.Column(db.String(20), db.ForeignKey("employees.emp_id"))
    carp3_emp_id = db.Column(db.String(20), db.ForeignKey("employees.emp_id"))
    carp4_emp_id = db.Column(db.String(20), db.ForeignKey("employees.emp_id"))
    carp5_emp_id = db.Column(db.String(20), db.ForeignKey("employees.emp_id"))
    carp6_emp_id = db.Column(db.String(20), db.ForeignKey("employees.emp_id"))

    lines = db.relationship("DTLine", backref="dt_header", cascade="all, delete-orphan")

    def crew_emp_ids(self):
        ids = [
            self.driver_emp_id, self.carp1_emp_id, self.carp2_emp_id,
            self.carp3_emp_id, self.carp4_emp_id, self.carp5_emp_id, self.carp6_emp_id,
        ]
        return [e for e in ids if e]

    def __repr__(self):
        return f"<DTHeader {self.dt_no} {self.dt_date}>"


class DTLine(db.Model):
    """One invoice line within a DT. Any hard-ineligible complaint on any
    line kills the entire DT (all crew) - see eligibility_engine.py.
    """

    __tablename__ = "dt_lines"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    dt_no = db.Column(db.String(20), db.ForeignKey("dt_headers.dt_no"), nullable=False, index=True)
    source_line_id = db.Column(db.String(32))  # original 'DT Line ID', for traceability
    invoice_no = db.Column(db.String(32), nullable=False, index=True)
    invoice_status = db.Column(db.String(20), nullable=False)  # CLOSED/OPEN/POSTPONED
    delivery_status = db.Column(db.String(20))  # DELIVERED/RETURN/PARTIAL_RETURN/COMPLAINT/POSTPONED
    complaint_reason = db.Column(db.String(128))
    item = db.Column(db.String(64))
    description = db.Column(db.String(255))
    shipped_qty = db.Column(db.Numeric(10, 2))
    invoice_qty = db.Column(db.Numeric(10, 2))
    line_remarks = db.Column(db.String(255))

    def __repr__(self):
        return f"<DTLine {self.dt_no}/{self.invoice_no} {self.delivery_status}>"
