import os
import uuid

from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import current_user

from app.models.audit import UploadLog
from app.routes.decorators import roles_required
from app.services import excel_import

uploads_bp = Blueprint("uploads", __name__, url_prefix="/uploads")

ALLOWED_EXTENSIONS = {".xlsx", ".xlsm"}

IMPORTERS = {
    "DT": excel_import.import_dt_lines,
    "WT": excel_import.import_wt,
    "CRM": excel_import.import_crm_complaints,
}


@uploads_bp.route("/")
@roles_required("ADMIN", "SUPERVISOR")
def upload_center():
    logs = UploadLog.query.order_by(UploadLog.uploaded_at.desc()).limit(50).all()
    return render_template("uploads/index.html", logs=logs)


@uploads_bp.route("/<file_type>", methods=["POST"])
@roles_required("ADMIN", "SUPERVISOR")
def upload_file(file_type):
    if file_type not in IMPORTERS:
        flash("Unknown upload type.", "danger")
        return redirect(url_for("uploads.upload_center"))

    uploaded = request.files.get("file")
    if not uploaded or not uploaded.filename:
        flash("No file selected.", "danger")
        return redirect(url_for("uploads.upload_center"))

    ext = os.path.splitext(uploaded.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        flash("Only .xlsx/.xlsm files are supported.", "danger")
        return redirect(url_for("uploads.upload_center"))

    safe_name = f"{file_type}_{uuid.uuid4().hex}{ext}"
    save_path = os.path.join(current_app.config["UPLOAD_FOLDER"], safe_name)
    uploaded.save(save_path)

    try:
        log = IMPORTERS[file_type](save_path, uploaded_by=current_user.id)
        log.filename = uploaded.filename
        from app.extensions import db
        db.session.commit()
        flash(f"{file_type} upload complete: {log.rows_success}/{log.rows_total} rows imported "
              f"({log.rows_failed} failed).", "success" if log.rows_failed == 0 else "warning")
    except Exception as e:
        flash(f"Upload failed: {e}", "danger")

    return redirect(url_for("uploads.upload_center"))


@uploads_bp.route("/logs/<int:log_id>")
@roles_required("ADMIN", "SUPERVISOR")
def view_log(log_id):
    from app.extensions import db
    log = db.session.get(UploadLog, log_id)
    if log is None:
        flash("Upload log not found.", "danger")
        return redirect(url_for("uploads.upload_center"))
    return render_template("uploads/log_detail.html", log=log)
