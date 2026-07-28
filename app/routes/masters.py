from datetime import datetime

from flask import Blueprint, render_template, request, redirect, url_for, flash

from app.extensions import db
from app.models.masters import RateMaster, EligibilityRule, Holiday
from app.routes.decorators import roles_required
from app.services.settings_service import (
    get_setting, set_setting, DEFAULTS,
)

masters_bp = Blueprint("masters", __name__, url_prefix="/masters")


@masters_bp.route("/rates")
@roles_required("ADMIN", "SUPERVISOR", "MANAGER")
def rates():
    rate_rows = RateMaster.query.order_by(RateMaster.document_type, RateMaster.delivery_type).all()
    return render_template("masters/rates.html", rates=rate_rows)


@masters_bp.route("/rates/<int:rate_id>/edit", methods=["GET", "POST"])
@roles_required("ADMIN")
def edit_rate(rate_id):
    rate = db.session.get(RateMaster, rate_id)
    if rate is None:
        flash("Rate not found.", "danger")
        return redirect(url_for("masters.rates"))
    if request.method == "POST":
        rate.local_rate = request.form.get("local_rate", type=float) or 0
        rate.upc_rate = request.form.get("upc_rate", type=float) or 0
        rate.aliases = request.form.get("aliases", "").strip()
        rate.active = request.form.get("active") == "on"
        db.session.commit()
        flash("Rate updated.", "success")
        return redirect(url_for("masters.rates"))
    return render_template("masters/rate_form.html", rate=rate)


@masters_bp.route("/eligibility-grid")
@roles_required("ADMIN", "SUPERVISOR", "MANAGER")
def eligibility_grid():
    rules = EligibilityRule.query.order_by(
        EligibilityRule.invoice_status, EligibilityRule.delivery_status, EligibilityRule.complaint_reason
    ).all()
    return render_template("masters/eligibility_grid.html", rules=rules)


@masters_bp.route("/settings", methods=["GET", "POST"])
@roles_required("ADMIN")
def settings():
    if request.method == "POST":
        for key in DEFAULTS:
            value = request.form.get(key)
            if value is not None:
                set_setting(key, value.strip())
        flash("Settings updated.", "success")
        return redirect(url_for("masters.settings"))
    values = {key: get_setting(key) for key in DEFAULTS}
    return render_template("masters/settings.html", values=values, defaults=DEFAULTS)


@masters_bp.route("/holidays", methods=["GET", "POST"])
@roles_required("ADMIN")
def holidays():
    if request.method == "POST":
        date_str = request.form.get("date")
        description = request.form.get("description", "").strip()
        try:
            holiday_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            if not db.session.get(Holiday, holiday_date):
                db.session.add(Holiday(date=holiday_date, description=description))
                db.session.commit()
                flash("Holiday added.", "success")
            else:
                flash("Holiday already exists for that date.", "warning")
        except (TypeError, ValueError):
            flash("Invalid date.", "danger")
        return redirect(url_for("masters.holidays"))
    holiday_rows = Holiday.query.order_by(Holiday.date).all()
    return render_template("masters/holidays.html", holidays=holiday_rows)


@masters_bp.route("/holidays/<date_str>/delete", methods=["POST"])
@roles_required("ADMIN")
def delete_holiday(date_str):
    holiday_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    holiday = db.session.get(Holiday, holiday_date)
    if holiday:
        db.session.delete(holiday)
        db.session.commit()
        flash("Holiday removed.", "info")
    return redirect(url_for("masters.holidays"))
