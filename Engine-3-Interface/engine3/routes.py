"""Engine 3: Web Interface, Routing, Authentication, and Role-Based Access Control."""

from datetime import date
from io import BytesIO
import re

from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from openpyxl import Workbook
from werkzeug.security import check_password_hash, generate_password_hash

from database.connection import DatabaseConstraintError, DatabaseError
from database.crud import (
    count_users,
    create_assignment,
    create_department,
    create_employee,
    create_license,
    create_software,
    create_user,
    delete_license as db_delete_license,
    delete_software as db_delete_software,
    get_all_assignments,
    get_all_departments,
    get_all_employees,
    get_all_licenses,
    get_all_software,
    get_all_usage_records,
    get_all_users,
    get_department_by_id,
    get_department_report,
    get_license_by_id,
    get_software_by_id,
    get_total_expenditure,
    get_user_by_username,
    release_assignment as db_release_assignment,
    toggle_user_active_status,
    update_license,
    update_software,
    upsert_usage_record,
)
from engine2.database_adapter import fetch_license_records
from engine2.expiry import track_expirations
from engine2.reports import generate_report, get_dashboard_summary

from .auth import VALID_ROLES, get_scoped_department_id, role_required


engine3_bp = Blueprint(
    "engine3",
    __name__,
    template_folder="templates",
    static_folder="static",
    static_url_path="/engine3-static",
)


def _is_valid_iso_date(value):
    """Validate YYYY-MM-DD format."""
    if not value:
        return False
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def _validate_license_form(form):
    """Validate Add/Edit License form inputs and return (cleaned_data, error_message)."""
    product_id_raw = form.get("product_id", "").strip()
    license_type = form.get("license_type", "").strip() or "Multi User"
    license_reference = form.get("license_reference", "").strip()
    purchased_raw = form.get("purchased", "").strip()
    purchase_date = form.get("purchase_date", "").strip()
    expiry_date = form.get("expiry_date", "").strip() or None
    cost_raw = form.get("cost", "0").strip() or "0"
    status = form.get("status", "Active").strip() or "Active"

    try:
        product_id = int(product_id_raw)
    except (ValueError, TypeError):
        return None, "Please select a valid software product."

    if not get_software_by_id(product_id):
        return None, "Selected software product does not exist."

    try:
        purchased_qty = int(purchased_raw)
        if purchased_qty <= 0:
            return None, "Purchased quantity must be greater than zero."
    except (ValueError, TypeError):
        return None, "Please enter a valid positive integer for purchased quantity."

    try:
        cost = float(cost_raw)
        if cost < 0:
            return None, "Cost cannot be negative."
    except (ValueError, TypeError):
        return None, "Please enter a valid non-negative cost."

    if not _is_valid_iso_date(purchase_date):
        return None, "Please enter a valid purchase date."

    if expiry_date is not None:
        if not _is_valid_iso_date(expiry_date):
            return None, "Please enter a valid expiry date."
        if date.fromisoformat(expiry_date) < date.fromisoformat(purchase_date):
            return None, "Expiry date cannot be earlier than purchase date."

    if status not in ("Active", "Expired", "Pending"):
        return None, "Please select a valid license status."

    return {
        "product_id": product_id,
        "purchased_qty": purchased_qty,
        "purchase_date": purchase_date,
        "expiry_date": expiry_date,
        "cost": round(cost, 2),
        "license_type": license_type,
        "license_reference": license_reference,
        "status": status,
    }, None


def _build_report_context(args):
    """Collect report filter parameters, enforce RBAC department scope, and run Engine 2."""
    role = session.get("role")
    scoped_dept_id = get_scoped_department_id()

    if role == "Department Head":
        if scoped_dept_id is None:
            abort(403)
        dept_row = get_department_by_id(scoped_dept_id)
        if not dept_row:
            abort(403)

    report_type = args.get("report_type", "all").strip().lower()
    if report_type not in (
        "all",
        "utilization",
        "unused",
        "underutilized",
        "expenditure",
        "expiry",
    ):
        report_type = "all"

    from_date = args.get("from_date", "").strip()
    to_date = args.get("to_date", "").strip()
    department_filter = args.get("department", "all").strip()
    software_filter = args.get("software", "all").strip()

    if role == "Department Head":
        department_filter = "all"

    report_filters = {
        "report_type": report_type,
        "from_date": from_date,
        "to_date": to_date,
        "department": department_filter,
        "software": software_filter,
    }

    records = fetch_license_records(department_id=scoped_dept_id)
    departments_list = get_all_departments()
    software_list = sorted({item["name"] for item in get_all_software()})

    engine2_filters = {}
    if software_filter and software_filter.lower() != "all":
        engine2_filters["software_name"] = software_filter
    if role != "Department Head" and department_filter and department_filter.lower() != "all":
        engine2_filters["department"] = department_filter
    if from_date:
        engine2_filters["from_date"] = from_date
    if to_date:
        engine2_filters["to_date"] = to_date

    report_error = None
    try:
        report = generate_report(records, filters=engine2_filters or None)
    except ValueError as exc:
        report_error = str(exc)
        report = generate_report([])

    report_records = report["records"]
    unused_and_underutilized = report["unused_and_underutilized"]

    if report_type == "unused":
        unused_and_underutilized = [r for r in report_records if r["is_unused"]]
    elif report_type == "underutilized":
        unused_and_underutilized = [r for r in report_records if r["is_underutilized"]]

    return {
        "report_filters": report_filters,
        "report_error": report_error,
        "summary": report["summary"],
        "report_records": report_records,
        "unused_and_underutilized": unused_and_underutilized,
        "departments": departments_list,
        "software_names": software_list,
    }


# ==========================================
# HOME, CACHE CONTROL & AUTHENTICATION
# ==========================================

@engine3_bp.after_request
def add_no_cache_headers(response):
    """Prevent cached authenticated pages from displaying after logout."""
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


@engine3_bp.route("/")
def index():
    if not session.get("user_id"):
        return redirect(url_for("engine3.login"))
    return redirect(url_for("engine3.dashboard"))


@engine3_bp.route("/setup-admin", methods=["GET", "POST"])
def setup_admin():
    """Create the first administrator account only when no users exist."""
    if count_users() > 0:
        return "Administrator setup is already completed.", 403

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if len(username) < 3 or len(password) < 8:
            return (
                "Username must contain at least 3 characters "
                "and password at least 8 characters.",
                400,
            )

        password_hash = generate_password_hash(password)
        create_user(
            username=username,
            password_hash=password_hash,
            role="Administrator",
            full_name=full_name or username,
        )
        return redirect(url_for("engine3.login"))

    return """
        <h2>Create First Administrator</h2>
        <form method="POST">
            <label>Full Name</label>
            <input name="full_name">
            <br><br>
            <label>Username</label>
            <input name="username" minlength="3" required>
            <br><br>
            <label>Password (minimum 8 characters)</label>
            <input type="password" name="password" minlength="8" required>
            <br><br>
            <button type="submit">Create Administrator</button>
        </form>
    """


@engine3_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("engine3.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            return render_template(
                "login.html",
                message="Please enter both username and password.",
            )

        try:
            user = get_user_by_username(username)
        except DatabaseError:
            return render_template(
                "login.html",
                message="Database connection error. Please contact your administrator.",
            )

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["user_id"]
            session["username"] = user["username"]
            session["full_name"] = user.get("full_name") or user["username"]
            session["role"] = user["role"]
            session["department_id"] = user["department_id"]
            return redirect(url_for("engine3.dashboard"))

        return render_template(
            "login.html",
            message="Invalid username or password.",
        )

    return render_template("login.html", message="")


@engine3_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("engine3.login"))


# ==========================================
# ROLE-BASED DASHBOARD
# ==========================================

@engine3_bp.route("/dashboard")
@role_required("Administrator", "License Manager", "Department Head", "Management")
def dashboard():
    role = session.get("role")

    if role in ("Administrator", "License Manager", "Management"):
        records = fetch_license_records()
        summary = get_dashboard_summary(records)
        expenditure = get_total_expenditure()
        return render_template(
            "dashboard.html",
            summary=summary,
            expenditure=expenditure,
            department_name=None,
            active_page="dashboard",
        )

    # Department Head dashboard scoped to assigned department
    department_id = session.get("department_id")
    if department_id is None:
        abort(403)

    department = get_department_by_id(department_id)
    if not department:
        abort(403)

    records = fetch_license_records(department_id=department_id)
    department_summary = get_dashboard_summary(records)

    return render_template(
        "dashboard.html",
        summary=department_summary,
        expenditure=0,
        department_name=department["department_name"],
        active_page="dashboard",
    )


# ==========================================
# SOFTWARE MANAGEMENT (Administrator & License Manager)
# ==========================================

@engine3_bp.route("/software", methods=["GET", "POST"])
@role_required("Administrator", "License Manager")
def software():
    if request.method == "POST":
        name = request.form.get("software_name", "").strip()
        vendor = request.form.get("vendor", "").strip()
        version = request.form.get("version", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()

        if not name or not vendor or not category:
            flash("Please fill all required fields (Software Name, Vendor, Category).", "error")
            return redirect(url_for("engine3.software"))

        try:
            create_software(name, vendor, version, category, description)
            flash("Software added successfully!", "success")
        except (DatabaseConstraintError, DatabaseError) as exc:
            flash(str(exc), "error")
        return redirect(url_for("engine3.software"))

    records = get_all_software()
    return render_template(
        "software.html",
        software_records=records,
        active_page="software",
    )


@engine3_bp.route("/add-product", methods=["GET", "POST"])
@role_required("Administrator", "License Manager")
def add_product():
    """Legacy route preserved and protected; delegates to Software Management."""
    if request.method == "POST":
        name = request.form.get("product_name", "").strip()
        vendor = request.form.get("vendor", "").strip() or "Unknown"
        category = request.form.get("category", "").strip() or "Other"
        version = request.form.get("version", "").strip()
        if not name:
            flash("Product name is required.", "error")
            return redirect(url_for("engine3.software"))
        create_software(name, vendor, version, category, "")
        flash("Software added successfully!", "success")
    return redirect(url_for("engine3.software"))


@engine3_bp.route("/software/edit/<int:software_id>", methods=["GET", "POST"])
@role_required("Administrator", "License Manager")
def edit_software(software_id):
    record = get_software_by_id(software_id)
    if not record:
        abort(404)

    if request.method == "POST":
        name = request.form.get("software_name", "").strip()
        vendor = request.form.get("vendor", "").strip()
        version = request.form.get("version", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()

        if not name or not vendor or not category:
            flash("Please fill all required fields.", "error")
            return redirect(url_for("engine3.edit_software", software_id=software_id))

        try:
            update_software(software_id, name, vendor, version, category, description)
            flash("Software updated successfully!", "success")
            return redirect(url_for("engine3.software"))
        except (DatabaseConstraintError, DatabaseError) as exc:
            flash(str(exc), "error")
            return redirect(url_for("engine3.edit_software", software_id=software_id))

    return render_template(
        "edit_software.html",
        record=record,
        active_page="software",
    )


@engine3_bp.route("/software/delete/<int:software_id>", methods=["POST"])
@role_required("Administrator", "License Manager")
def delete_software(software_id):
    try:
        deleted = db_delete_software(software_id)
        if not deleted:
            abort(404)
        flash("Software deleted successfully!", "success")
    except DatabaseConstraintError as exc:
        flash(str(exc), "error")
    except DatabaseError as exc:
        flash(f"Could not delete software: {exc}", "error")
    return redirect(url_for("engine3.software"))


# ==========================================
# LICENSE MANAGEMENT (Admin & License Manager)
# ==========================================

@engine3_bp.route("/licenses", methods=["GET", "POST"])
@role_required("Administrator", "License Manager")
def license_page():
    if request.method == "POST":
        cleaned, error_msg = _validate_license_form(request.form)
        if error_msg:
            flash(error_msg, "error")
            return redirect(url_for("engine3.license_page"))

        try:
            create_license(**cleaned)
            flash("License added successfully!", "success")
        except (DatabaseConstraintError, DatabaseError) as exc:
            flash(str(exc), "error")
        return redirect(url_for("engine3.license_page"))

    license_records = get_all_licenses()
    software_products = get_all_software()
    return render_template(
        "license.html",
        license_records=license_records,
        software_products=software_products,
        active_page="licenses",
    )


@engine3_bp.route("/add-license", methods=["GET", "POST"])
@role_required("Administrator", "License Manager")
def add_license():
    """Legacy route preserved and protected; delegates to License Management."""
    if request.method == "POST":
        form_data = {
            "product_id": request.form.get("product_id", ""),
            "purchased": request.form.get("purchased_qty") or request.form.get("purchased", ""),
            "purchase_date": request.form.get("purchase_date", ""),
            "expiry_date": request.form.get("expiry_date", ""),
            "cost": request.form.get("cost", "0"),
            "license_type": request.form.get("license_type", "Multi User"),
            "license_reference": request.form.get("license_reference", ""),
            "status": request.form.get("status", "Active"),
        }
        cleaned, error_msg = _validate_license_form(form_data)
        if error_msg:
            flash(error_msg, "error")
        else:
            try:
                create_license(**cleaned)
                flash("License added successfully!", "success")
            except (DatabaseConstraintError, DatabaseError) as exc:
                flash(str(exc), "error")
    return redirect(url_for("engine3.license_page"))


@engine3_bp.route("/licenses/edit/<int:license_id>", methods=["GET", "POST"])
@role_required("Administrator", "License Manager")
def edit_license(license_id):
    record = get_license_by_id(license_id)
    if not record:
        abort(404)

    if request.method == "POST":
        cleaned, error_msg = _validate_license_form(request.form)
        if error_msg:
            flash(error_msg, "error")
            return redirect(url_for("engine3.edit_license", license_id=license_id))

        try:
            update_license(license_id=license_id, **cleaned)
            flash("License updated successfully!", "success")
            return redirect(url_for("engine3.license_page"))
        except DatabaseConstraintError as exc:
            flash(str(exc), "error")
            return redirect(url_for("engine3.edit_license", license_id=license_id))
        except DatabaseError as exc:
            flash(f"Could not update license: {exc}", "error")
            return redirect(url_for("engine3.edit_license", license_id=license_id))

    software_products = get_all_software()
    return render_template(
        "edit_license.html",
        record=record,
        software_products=software_products,
        active_page="licenses",
    )


@engine3_bp.route("/licenses/delete/<int:license_id>", methods=["POST"])
@role_required("Administrator", "License Manager")
def delete_license(license_id):
    try:
        deleted = db_delete_license(license_id)
        if not deleted:
            abort(404)
        flash("License deleted successfully!", "success")
    except DatabaseConstraintError as exc:
        flash(str(exc), "error")
    except DatabaseError as exc:
        flash(f"Could not delete license: {exc}", "error")
    return redirect(url_for("engine3.license_page"))


# ==========================================
# EMPLOYEES & DEPARTMENTS (Administrator Only)
# ==========================================

@engine3_bp.route("/employees", methods=["GET", "POST"])
@engine3_bp.route("/add-employee", methods=["GET", "POST"])
@role_required("Administrator")
def employees():
    if request.method == "POST":
        action = request.form.get("action", "add_employee")

        if action == "add_department":
            dept_name = request.form.get("department_name", "").strip()
            if not dept_name:
                flash("Department name is required.", "error")
            else:
                try:
                    create_department(dept_name)
                    flash("Department added successfully!", "success")
                except (DatabaseConstraintError, DatabaseError) as exc:
                    flash(str(exc), "error")
            return redirect(url_for("engine3.employees"))

        employee_name = request.form.get("employee_name", "").strip()
        email = request.form.get("email", "").strip() or None
        department_id_raw = request.form.get("department_id", "").strip()

        if not employee_name or not department_id_raw:
            flash("Employee name and department are required.", "error")
            return redirect(url_for("engine3.employees"))

        if email and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            flash("Please enter a valid email address.", "error")
            return redirect(url_for("engine3.employees"))

        try:
            department_id = int(department_id_raw)
        except ValueError:
            flash("Please select a valid department.", "error")
            return redirect(url_for("engine3.employees"))

        try:
            create_employee(employee_name, email, department_id)
            flash("Employee added successfully!", "success")
        except (DatabaseConstraintError, DatabaseError) as exc:
            flash(str(exc), "error")
        return redirect(url_for("engine3.employees"))

    return render_template(
        "employees.html",
        departments=get_all_departments(),
        employees_list=get_all_employees(),
        active_page="employees",
    )


# ==========================================
# LICENSE ASSIGNMENTS (Admin & License Manager)
# ==========================================

@engine3_bp.route("/assignments", methods=["GET", "POST"])
@engine3_bp.route("/assign-license", methods=["GET", "POST"])
@role_required("Administrator", "License Manager")
def assignments():
    if request.method == "POST":
        license_id_raw = request.form.get("license_id", "").strip()
        assignment_type = request.form.get("assignment_type", "").strip()
        quantity_raw = request.form.get("quantity", "").strip()

        employee_id = None
        department_id = None

        try:
            license_id = int(license_id_raw)
            quantity = int(quantity_raw)
            if quantity <= 0:
                flash("Assignment quantity must be greater than zero.", "error")
                return redirect(url_for("engine3.assignments"))
        except (ValueError, TypeError):
            flash("Please select a valid license and enter a positive quantity.", "error")
            return redirect(url_for("engine3.assignments"))

        if assignment_type == "department":
            try:
                department_id = int(request.form.get("department_id", ""))
            except (ValueError, TypeError):
                flash("Please select a valid department.", "error")
                return redirect(url_for("engine3.assignments"))
        elif assignment_type == "employee":
            try:
                employee_id = int(request.form.get("employee_id", ""))
            except (ValueError, TypeError):
                flash("Please select a valid employee.", "error")
                return redirect(url_for("engine3.assignments"))
        else:
            flash("Invalid assignment type.", "error")
            return redirect(url_for("engine3.assignments"))

        try:
            create_assignment(
                license_id=license_id,
                quantity=quantity,
                employee_id=employee_id,
                department_id=department_id,
            )
            flash("License assigned successfully!", "success")
        except DatabaseConstraintError as exc:
            flash(f"Assignment rejected: {exc}", "error")
        except DatabaseError as exc:
            flash(f"Assignment failed: {exc}", "error")
        return redirect(url_for("engine3.assignments"))

    return render_template(
        "assignments.html",
        licenses=get_all_licenses(),
        departments=get_all_departments(),
        employees=get_all_employees(),
        assignments_list=get_all_assignments(),
        active_page="assignments",
    )


@engine3_bp.route("/release-assignment", methods=["POST"])
@role_required("Administrator", "License Manager")
def release_assignment():
    assignment_id_raw = request.form.get("assignment_id", "").strip()
    try:
        assignment_id = int(assignment_id_raw)
    except (ValueError, TypeError):
        flash("Invalid assignment ID.", "error")
        return redirect(url_for("engine3.assignments"))

    try:
        released = db_release_assignment(assignment_id)
        if released:
            flash("License assignment released successfully!", "success")
        else:
            flash("Assignment was already released or not found.", "error")
    except DatabaseError as exc:
        flash(f"Could not release assignment: {exc}", "error")
    return redirect(url_for("engine3.assignments"))


# ==========================================
# USAGE TRACKING (View: All roles, Add: Admin & License Manager)
# ==========================================

@engine3_bp.route("/usage", methods=["GET", "POST"])
@role_required("Administrator", "License Manager", "Department Head", "Management")
def usage():
    role = session.get("role")
    scoped_dept_id = get_scoped_department_id()

    if request.method == "POST":
        if role not in ("Administrator", "License Manager"):
            return render_template(
                "403.html",
                required_roles=("Administrator", "License Manager"),
                current_role=role,
            ), 403

        assignment_id_raw = request.form.get("assignment_id", "").strip()
        usage_count_raw = request.form.get("usage_count", "").strip()
        licenses_used_raw = request.form.get("licenses_used", "").strip()
        reporting_period = request.form.get("reporting_period", "").strip()
        last_used = request.form.get("last_used", "").strip() or None

        try:
            assignment_id = int(assignment_id_raw)
            usage_count = int(usage_count_raw)
            licenses_used = int(licenses_used_raw)
            if usage_count < 0 or licenses_used < 0:
                flash("Usage count and licenses used cannot be negative.", "error")
                return redirect(url_for("engine3.usage"))
        except (ValueError, TypeError):
            flash("Please enter valid integers for assignment, usage count, and licenses used.", "error")
            return redirect(url_for("engine3.usage"))

        if not reporting_period:
            flash("Reporting period is required.", "error")
            return redirect(url_for("engine3.usage"))

        if last_used and not _is_valid_iso_date(last_used):
            flash("Please enter a valid Last Used date.", "error")
            return redirect(url_for("engine3.usage"))

        try:
            upsert_usage_record(
                assignment_id=assignment_id,
                usage_count=usage_count,
                licenses_used=licenses_used,
                reporting_period=reporting_period,
                last_used=last_used,
            )
            flash("Usage record saved successfully!", "success")
        except (DatabaseConstraintError, DatabaseError) as exc:
            flash(str(exc), "error")
        return redirect(url_for("engine3.usage"))

    if role == "Department Head" and scoped_dept_id is None:
        abort(403)

    active_assignments = (
        get_all_assignments(active_only=True)
        if role in ("Administrator", "License Manager")
        else []
    )

    return render_template(
        "usage.html",
        active_assignments=active_assignments,
        usage_records=get_all_usage_records(department_id=scoped_dept_id),
        can_edit_usage=role in ("Administrator", "License Manager"),
        active_page="usage",
    )


@engine3_bp.route("/add-usage", methods=["GET", "POST"])
@role_required("Administrator", "License Manager")
def add_usage():
    """Legacy route preserved and protected; delegates to Usage Tracking."""
    if request.method == "POST":
        return usage()
    return redirect(url_for("engine3.usage"))


# ==========================================
# REPORTS (All 4 Roles, Department Head Scoped)
# ==========================================

@engine3_bp.route("/reports")
@role_required("Administrator", "License Manager", "Department Head", "Management")
def reports():
    context = _build_report_context(request.args)
    context["active_page"] = "reports"
    return render_template("reports.html", **context)


@engine3_bp.route("/reports/export")
@role_required("Administrator", "License Manager", "Department Head", "Management")
def export_excel():
    context = _build_report_context(request.args)

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Utilization Report"

    headers = [
        "License ID",
        "Software Name",
        "Vendor",
        "Department",
        "Purchased",
        "Assigned",
        "Actually In Use",
        "Available",
        "Unused",
        "Utilization (%)",
        "Expiry Date",
        "Expiry Status",
        "Cost",
        "Cost Per License",
    ]
    sheet.append(headers)

    for item in context["report_records"]:
        sheet.append([
            item["license_id"],
            item["software_name"],
            item["vendor"],
            item.get("department") or "Unassigned",
            item["quantity_purchased"],
            item["quantity_assigned"],
            item["quantity_in_use"],
            item["available_licenses"],
            item["unused_licenses"],
            item["utilization_percentage"],
            item.get("expiry_date") or "No Expiry",
            item.get("expiry_label") or item.get("expiry_status"),
            item.get("cost", 0.0),
            item.get("cost_per_license", 0.0),
        ])

    summary_sheet = workbook.create_sheet("Summary")
    summary_sheet.append(["Metric", "Value"])
    for key, value in context["summary"].items():
        summary_sheet.append([key, value])

    output = BytesIO()
    workbook.save(output)
    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name="license_utilization_report.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@engine3_bp.route("/utilization")
@role_required("Administrator", "License Manager", "Department Head", "Management")
def utilization():
    """Legacy utilization report route redirected to integrated reports."""
    return redirect(url_for("engine3.reports", report_type="utilization"))


@engine3_bp.route("/departments")
@role_required("Administrator", "License Manager", "Department Head", "Management")
def departments():
    """Department allocation summary view."""
    scoped_dept_id = get_scoped_department_id()
    if session.get("role") == "Department Head" and scoped_dept_id is None:
        abort(403)
    dept_rows = get_department_report(department_id=scoped_dept_id)
    return render_template(
        "departments.html",
        department_rows=dept_rows,
        active_page="departments",
    )


# ==========================================
# EXPIRY TRACKING (All 4 Roles, Department Head Scoped)
# ==========================================

@engine3_bp.route("/expiry")
@engine3_bp.route("/expired-licenses")
@engine3_bp.route("/upcoming-expiry")
@role_required("Administrator", "License Manager", "Department Head", "Management")
def expiry():
    scoped_dept_id = get_scoped_department_id()
    if session.get("role") == "Department Head" and scoped_dept_id is None:
        abort(403)

    records = fetch_license_records(department_id=scoped_dept_id)
    tracked = track_expirations(records, warning_days=30)

    expiry_records = []
    active_count = 0
    expiring_count = 0
    expired_count = 0

    for item in tracked:
        status_code = item["expiry_status"]
        if status_code == "expired":
            expired_count += 1
        elif status_code == "expiring_soon":
            expiring_count += 1
        elif status_code in ("active", "no_expiry"):
            active_count += 1

        row = item.copy()
        row["expiry_status"] = item["expiry_label"]
        row["purchase_date"] = item.get("purchase_date") or "-"
        row["license_type"] = item.get("license_type") or "Multi User"
        expiry_records.append(row)

    return render_template(
        "expiry.html",
        active_count=active_count,
        expiring_count=expiring_count,
        expired_count=expired_count,
        expiry_records=expiry_records,
        active_page="expiry",
    )


# ==========================================
# USER MANAGEMENT (Administrator Only)
# ==========================================

@engine3_bp.route("/users", methods=["GET", "POST"])
@role_required("Administrator")
def users():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "").strip()
        department_id_raw = request.form.get("department_id", "").strip()

        if not full_name or not username or not password or not role:
            flash("Please fill all required fields.", "error")
            return redirect(url_for("engine3.users"))

        if len(username) < 3:
            flash("Username must be at least 3 characters long.", "error")
            return redirect(url_for("engine3.users"))

        if len(password) < 8:
            flash("Password must be at least 8 characters long.", "error")
            return redirect(url_for("engine3.users"))

        if role not in VALID_ROLES:
            flash("Please select a valid user role.", "error")
            return redirect(url_for("engine3.users"))

        department_id = None
        if role == "Department Head":
            if not department_id_raw:
                flash("Please select a department for Department Head.", "error")
                return redirect(url_for("engine3.users"))
            try:
                department_id = int(department_id_raw)
            except ValueError:
                flash("Invalid department selection.", "error")
                return redirect(url_for("engine3.users"))

        try:
            create_user(
                username=username,
                password_hash=generate_password_hash(password),
                role=role,
                full_name=full_name,
                department_id=department_id,
            )
            flash(f"User '{username}' created successfully!", "success")
        except (DatabaseConstraintError, DatabaseError) as exc:
            flash(str(exc), "error")
        return redirect(url_for("engine3.users"))

    return render_template(
        "users.html",
        users_list=get_all_users(),
        departments=get_all_departments(),
        active_page="users",
    )


@engine3_bp.route("/users/toggle/<int:user_id>", methods=["POST"])
@role_required("Administrator")
def toggle_user_status(user_id):
    if user_id == session.get("user_id"):
        flash("You cannot deactivate your own active administrator account.", "error")
        return redirect(url_for("engine3.users"))

    try:
        updated = toggle_user_active_status(user_id)
        if not updated:
            abort(404)
        flash("User account status updated.", "success")
    except DatabaseError as exc:
        flash(f"Could not update user status: {exc}", "error")
    return redirect(url_for("engine3.users"))
