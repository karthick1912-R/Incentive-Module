from app.extensions import db

COMPLAINT_TYPE_DURING_DELIVERY = "During Delivery"
COMPLAINT_TYPE_PDC = "PDC"


class CRMComplaint(db.Model):
    """Post-delivery CRM complaint feed, uploaded every 3-7 days.

    Only rows with complaint_type == 'During Delivery' participate in the
    incentive cross-check engine. 'PDC' rows are stored for reporting only
    and are explicitly excluded from eligibility processing, per policy.
    """

    __tablename__ = "crm_complaints"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    source_pdc_id = db.Column(db.String(32))
    invoice_number = db.Column(db.String(32), nullable=False, index=True)
    complaint_type = db.Column(db.String(32), nullable=False)
    header_status = db.Column(db.String(20))
    created_date = db.Column(db.Date, nullable=False, index=True)
    line_id = db.Column(db.String(32))
    line_status = db.Column(db.String(20))
    sku = db.Column(db.String(64), index=True)
    complaint_reason = db.Column(db.String(128))
    rto_number = db.Column(db.String(32))
    ticket_number = db.Column(db.String(32))

    # Cross-check bookkeeping
    matched_dt_no = db.Column(db.String(20), db.ForeignKey("dt_headers.dt_no"))
    cross_check_processed = db.Column(db.Boolean, default=False)

    def is_during_delivery(self) -> bool:
        return (self.complaint_type or "").strip().lower() == COMPLAINT_TYPE_DURING_DELIVERY.lower()

    def is_pdc(self) -> bool:
        return (self.complaint_type or "").strip().upper() == COMPLAINT_TYPE_PDC

    def __repr__(self):
        return f"<CRMComplaint {self.invoice_number}/{self.sku} {self.complaint_type}>"
