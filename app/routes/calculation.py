from datetime import datetime

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import current_user

from app.models.incentive import CalculationBatch
from app.routes.decorators import roles_required
from app.services.incentive_calculator import run_calculation

calculation_bp = Blueprint("calculation", __name__, url_prefix="/calculation")


@calculation_bp.route("/")
@roles_required("ADMIN", "SUPERVISOR", "MANAGER")
def index():
    batches = CalculationBatch.query.order_by(CalculationBatch.run_at.desc()).limit(20).all()
    return render_template("calculation/index.html", batches=batches)


@calculation_bp.route("/run", methods=["POST"])
@roles_required("ADMIN", "SUPERVISOR")
def run():
    start_str = request.form.get("period_start")
    end_str = request.form.get("period_end")
    period_start = datetime.strptime(start_str, "%Y-%m-%d").date() if start_str else None
    period_end = datetime.strptime(end_str, "%Y-%m-%d").date() if end_str else None

    batch = run_calculation(period_start=period_start, period_end=period_end, run_by=current_user.id)
    flash(f"Calculation batch #{batch.id} completed.", "success")
    return redirect(url_for("calculation.index"))
