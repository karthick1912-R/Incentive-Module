from app.extensions import db

DOC_DT = "DT"
DOC_WT = "WT"

OUTCOME_ELIGIBLE = "ELIGIBLE"
OUTCOME_INELIGIBLE = "INELIGIBLE"
OUTCOME_CONDITIONAL = "CONDITIONAL"


class RateMaster(db.Model):
    """Flat incentive rate per DT/WT header, keyed by document type + delivery type.

    `aliases` holds pipe-separated alternate spellings seen in real trip data
    (e.g. rate table says "Project Del.-IE" but live WT data says "Project delivery")
    so the matcher can normalize either to the same rate row.
    """

    __tablename__ = "rate_master"

    id = db.Column(db.Integer, primary_key=True)
    document_type = db.Column(db.String(2), nullable=False)  # DT or WT
    delivery_type = db.Column(db.String(64), nullable=False)
    aliases = db.Column(db.String(255), default="")
    used_for = db.Column(db.String(128))
    local_rate = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    upc_rate = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    active = db.Column(db.Boolean, default=True)

    def alias_list(self):
        return [a.strip() for a in (self.aliases or "").split("|") if a.strip()]

    def rate_for(self, local_or_upc: str):
        if (local_or_upc or "").strip().upper() == "UPC":
            return self.upc_rate
        return self.local_rate

    def __repr__(self):
        return f"<RateMaster {self.document_type}/{self.delivery_type}>"


class EligibilityRule(db.Model):
    """Direct mirror of the 'Eligibility Grid' from the Rules sheet:
    (Invoice Status, Delivery Status, Complaint Reason) -> (Exception?, Outcome).

    complaint_reason is nullable: a NULL row matches lines that carry no
    complaint reason at all for that (invoice_status, delivery_status) pair.
    """

    __tablename__ = "eligibility_rules"

    id = db.Column(db.Integer, primary_key=True)
    invoice_status = db.Column(db.String(20), nullable=False)
    delivery_status = db.Column(db.String(20), nullable=False)
    complaint_reason = db.Column(db.String(128), nullable=True)
    requires_exception = db.Column(db.Boolean, nullable=False, default=False)
    outcome = db.Column(db.String(12), nullable=False)  # ELIGIBLE/INELIGIBLE/CONDITIONAL
    is_hard_ineligible = db.Column(db.Boolean, nullable=False, default=False)

    __table_args__ = (
        db.UniqueConstraint(
            "invoice_status", "delivery_status", "complaint_reason",
            name="uq_eligibility_rule_key",
        ),
    )

    def __repr__(self):
        return f"<EligibilityRule {self.invoice_status}/{self.delivery_status}/{self.complaint_reason} -> {self.outcome}>"


class SystemSetting(db.Model):
    __tablename__ = "system_settings"

    key = db.Column(db.String(64), primary_key=True)
    value = db.Column(db.String(255), nullable=False)
    description = db.Column(db.String(255))


class Holiday(db.Model):
    __tablename__ = "holidays"

    date = db.Column(db.Date, primary_key=True)
    description = db.Column(db.String(128))
