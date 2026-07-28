from flask import Blueprint, render_template
from flask_login import login_required

from app.models.employee import Employee
from app.models.dt import DTHeader
from app.models.wt import WTHeader
from app.models.exception import ExceptionCase
from app.models.incentive import IncentiveResult, STATUS_ELIGIBLE, STATUS_PENDING_EXCEPTION

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@login_required
def index():
    stats = {
        "employees": Employee.query.count(),
        "dt_count": DTHeader.query.count(),
        "wt_count": WTHeader.query.count(),
        "open_exceptions": ExceptionCase.query.filter(
            ExceptionCase.status.in_(["PENDING_SUPERVISOR", "PENDING_MANAGER"])
        ).count(),
        "eligible_results": IncentiveResult.query.filter_by(status=STATUS_ELIGIBLE).count(),
        "pending_results": IncentiveResult.query.filter_by(status=STATUS_PENDING_EXCEPTION).count(),
        "total_payable": sum(
            float(r.payable_amount or 0)
            for r in IncentiveResult.query.filter_by(status=STATUS_ELIGIBLE).all()
        ),
    }
    return render_template("dashboard.html", stats=stats)
