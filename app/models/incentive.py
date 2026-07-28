from datetime import datetime, timezone

from app.extensions import db

STATUS_ELIGIBLE = "ELIGIBLE"
STATUS_INELIGIBLE = "INELIGIBLE"
STATUS_PENDING_EXCEPTION = "PENDING_EXCEPTION"

SOURCE_DT = "DT"
SOURCE_WT = "WT"

PAYMENT_PENDING_APPROVAL = "PENDING_APPROVAL"
PAYMENT_APPROVED = "APPROVED"
PAYMENT_DISBURSED = "DISBURSED"

# Fixed, reusable reason codes (kept literal per policy: "Always use same reason")
REASON_EMPLOYEE_NOT_INCENTIVE_ELIGIBLE = "Employee designated as non-incentive eligible."
REASON_DT_NOT_CLOSED = "DT Status is not Closed."
REASON_WT_NOT_CLOSED = "WT Status is not Closed."
REASON_HARD_INELIGIBLE_COMPLAINT = "Hard ineligible complaint on DT: {reason}"
REASON_NON_INCENTIVIZED_TYPE = "Delivery type is non-incentivized (OTHERS)."
REASON_CONDITIONAL_RESOLVED = "Conditional complaint resolved within SLA window."
REASON_PENDING_SUPERVISOR = "Pending Supervisor/Manager exception review."
REASON_EXCEPTION_REJECTED = "Exception case decided Ineligible by Manager."
REASON_CRM_MISMATCH_REJECTED = "CRM cross-check exception decided Ineligible by Manager."
REASON_DT_EXISTS = "DT Exists"
REASON_HIGHER_WT_APPLIED = "Higher WT Applied"
REASON_ELIGIBLE = "Eligible"


class CalculationBatch(db.Model):
    """Marks a single run of the incentive engine over a date range, so
    reprocessing/versioning can be tracked without mutating history silently.
    """

    __tablename__ = "calculation_batches"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    period_start = db.Column(db.Date, nullable=False)
    period_end = db.Column(db.Date, nullable=False)
    run_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    run_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    notes = db.Column(db.String(255))


class IncentiveResult(db.Model):
    """One row per (employee, DT-or-WT document) evaluated by the engine.

    Multiple rows can exist for the same employee/work_date (one per DT/WT
    trip they were crewed on that day) but the DT-vs-WT / multi-WT conflict
    engine guarantees at most one of them carries status=ELIGIBLE with a
    non-zero payable_amount for a given (emp_id, work_date) pair - the "one
    incentive per employee per day" rule.
    """

    __tablename__ = "incentive_results"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    batch_id = db.Column(db.Integer, db.ForeignKey("calculation_batches.id"))
    emp_id = db.Column(db.String(20), db.ForeignKey("employees.emp_id"), nullable=False, index=True)
    employee = db.relationship("Employee")
    work_date = db.Column(db.Date, nullable=False, index=True)
    source_type = db.Column(db.String(2), nullable=False)  # DT / WT
    source_no = db.Column(db.String(20), nullable=False)
    delivery_type = db.Column(db.String(64))
    local_or_upc = db.Column(db.String(10))

    rate_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    payable_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    status = db.Column(db.String(20), nullable=False, default=STATUS_INELIGIBLE)
    reason_code = db.Column(db.String(255))
    payment_status = db.Column(db.String(20), nullable=False, default="PENDING_APPROVAL")

    exception_case_id = db.Column(db.Integer, db.ForeignKey("exception_cases.id"))
    calculated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        db.UniqueConstraint("emp_id", "work_date", "source_type", "source_no",
                             name="uq_incentive_result_key"),
    )

    def __repr__(self):
        return f"<IncentiveResult {self.emp_id} {self.work_date} {self.source_type}/{self.source_no} {self.status}>"
