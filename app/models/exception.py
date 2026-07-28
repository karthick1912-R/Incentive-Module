from datetime import datetime, timezone

from app.extensions import db

SOURCE_DT_COMPLAINT = "DT_COMPLAINT"
SOURCE_CRM_MISMATCH = "CRM_MISMATCH"

STATUS_PENDING_SUPERVISOR = "PENDING_SUPERVISOR"
STATUS_PENDING_MANAGER = "PENDING_MANAGER"
STATUS_APPROVED_ELIGIBLE = "APPROVED_ELIGIBLE"
STATUS_APPROVED_INELIGIBLE = "APPROVED_INELIGIBLE"

VERDICT_ELIGIBLE = "ELIGIBLE"
VERDICT_INELIGIBLE = "INELIGIBLE"


class ExceptionCase(db.Model):
    """A pending eligibility decision that could not be resolved automatically:
    either an unresolved conditional complaint (past its SLA window) or a
    CRM 'During Delivery' mismatch (CRM says complaint, DT does not).

    Workflow: Supervisor gives a preliminary verdict + mandatory remarks ->
    escalates to Manager -> Manager's Approve/Reject is final and updates the
    linked incentive result. Both DT and any same-day WT for the same
    employee are held (not processed) while a case is pending, per the
    "Pending Exception Hold" rule.
    """

    __tablename__ = "exception_cases"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    source_type = db.Column(db.String(20), nullable=False)  # DT_COMPLAINT / CRM_MISMATCH
    dt_no = db.Column(db.String(20), db.ForeignKey("dt_headers.dt_no"), index=True)
    invoice_no = db.Column(db.String(32))
    sku = db.Column(db.String(64))
    complaint_reason = db.Column(db.String(128))
    emp_id = db.Column(db.String(20), db.ForeignKey("employees.emp_id"), index=True)
    delivery_date = db.Column(db.Date, index=True)

    status = db.Column(db.String(24), nullable=False, default=STATUS_PENDING_SUPERVISOR)

    supervisor_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    supervisor_verdict = db.Column(db.String(12))  # ELIGIBLE / INELIGIBLE
    supervisor_remarks = db.Column(db.String(500))
    supervisor_decided_at = db.Column(db.DateTime)

    manager_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    manager_verdict = db.Column(db.String(12))  # APPROVED / REJECTED
    manager_remarks = db.Column(db.String(500))
    manager_decided_at = db.Column(db.DateTime)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def is_open(self) -> bool:
        return self.status in (STATUS_PENDING_SUPERVISOR, STATUS_PENDING_MANAGER)

    def final_eligible(self):
        """Returns True/False once the Manager has decided, else None."""
        if self.status == STATUS_APPROVED_ELIGIBLE:
            return True
        if self.status == STATUS_APPROVED_INELIGIBLE:
            return False
        return None

    def __repr__(self):
        return f"<ExceptionCase {self.id} {self.source_type} {self.status}>"
