from datetime import datetime, timezone

from app.extensions import db

INCENTIVE_YES = "YES"
INCENTIVE_NO = "NO"


class Employee(db.Model):
    """Employee Master. The `incentive_flag` is the global override switch:
    when set to NO, the employee is excluded from every incentive engine,
    regardless of trip data, per the source policy ("This rule overrides everything else").
    """

    __tablename__ = "employees"

    emp_id = db.Column(db.String(20), primary_key=True)
    emp_name = db.Column(db.String(128), nullable=False)
    designation = db.Column(db.String(128))
    incentive_flag = db.Column(db.String(3), nullable=False, default=INCENTIVE_YES)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def is_incentive_eligible(self) -> bool:
        return (self.incentive_flag or "").upper() == INCENTIVE_YES

    def __repr__(self):
        return f"<Employee {self.emp_id} {self.emp_name}>"
