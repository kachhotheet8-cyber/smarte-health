import os
from datetime import datetime, date
from flask import Blueprint, request, redirect, url_for, session, render_template
from db import query_one, query_all, execute, insert_id
from security import hash_password
from session_helpers import lab_required
from utils import (
    lab_photo_path, format_currency, format_date, format_datetime,
    status_class, save_upload_file
)
import config

lab_bp = Blueprint("lab", __name__)


# ------------------------------------------------------------
# 1. LAB ASSISTANT DASHBOARD
# ------------------------------------------------------------
@lab_bp.route("/lab_assistant_dashboard")
@lab_bp.route("/lab_assistant_dashboard.php")
@lab_required
def dashboard():
    assistant_id = session["staff_id"]
    assistant = query_one("SELECT * FROM lab_assistants WHERE lab_assistant_id = %s LIMIT 1", (assistant_id,)) or {}

    total_bookings = query_one("SELECT COUNT(*) total FROM lab_test_bookings WHERE lab_assistant_id = %s", (assistant_id,))["total"]
    today_bookings = query_one("SELECT COUNT(*) total FROM lab_test_bookings WHERE lab_assistant_id = %s AND DATE(test_date) = CURDATE()", (assistant_id,))["total"]
    pending_bookings = query_one("SELECT COUNT(*) total FROM lab_test_bookings WHERE lab_assistant_id = %s AND status = 'Pending'", (assistant_id,))["total"]
    completed_bookings = query_one("SELECT COUNT(*) total FROM lab_test_bookings WHERE lab_assistant_id = %s AND status = 'Delivered'", (assistant_id,))["total"]
    total_reports = query_one("SELECT COUNT(*) total FROM lab_test_reports WHERE lab_assistant_id = %s", (assistant_id,))["total"]

    recent_bookings = query_all(
        """
        SELECT booking_id, booking_number, patient_name, patient_mobile, test_name,
               collection_type, test_date, test_time, payment_amount, payment_status, status
        FROM lab_test_bookings
        WHERE lab_assistant_id = %s
        ORDER BY test_date DESC, test_time DESC
        LIMIT 5
        """,
        (assistant_id,)
    )

    photo = lab_photo_path(assistant.get("photo"))
    return render_template(
        "lab_assistant_dashboard.html",
        assistant=assistant,
        assistantName=assistant.get("assistant_name", "Lab Assistant"),
        assistantEmail=assistant.get("email", ""),
        department=assistant.get("department", "Laboratory"),
        qualification=assistant.get("qualification", "Laboratory Professional"),
        status=assistant.get("status", "Active"),
        photo=photo,
        totalBookings=total_bookings,
        todayBookings=today_bookings,
        pendingBookings=pending_bookings,
        completedBookings=completed_bookings,
        totalReports=total_reports,
        recentBookings=recent_bookings
    )


# ------------------------------------------------------------
# 2. LAB ASSISTANT PROFILE & UPDATE PROFILE
# ------------------------------------------------------------
@lab_bp.route("/lab_assistant_profile")
@lab_bp.route("/lab_assistant_profile.php")
@lab_required
def profile():
    assistant_id = session["staff_id"]
    assistant = query_one("SELECT * FROM lab_assistants WHERE lab_assistant_id = %s LIMIT 1", (assistant_id,))
    if not assistant:
        return redirect("/logout")

    message = session.pop("lab_profile_message", "")
    message_type = session.pop("lab_profile_message_type", "")

    return render_template(
        "lab_assistant_profile.html",
        assistant=assistant,
        photo=lab_photo_path(assistant.get("photo")),
        message=message,
        messageType=message_type
    )


@lab_bp.route("/lab_assistant_update_profile", methods=["GET", "POST"])
@lab_bp.route("/lab_assistant_update_profile.php", methods=["GET", "POST"])
@lab_required
def update_profile():
    assistant_id = session["staff_id"]
    assistant = query_one("SELECT * FROM lab_assistants WHERE lab_assistant_id = %s LIMIT 1", (assistant_id,)) or {}

    message = ""
    message_type = ""

    if request.method == "POST" and "save_profile" in request.form:
        name = request.form.get("assistant_name", "").strip()
        email = request.form.get("email", "").strip()
        mobile = request.form.get("mobile", "").strip()
        department = request.form.get("department", "").strip()
        qualification = request.form.get("qualification", "").strip()
        new_pass = request.form.get("new_password", "")
        conf_pass = request.form.get("confirm_password", "")

        photo_file = request.files.get("profile_photo")
        new_photo = None
        if photo_file and photo_file.filename:
            new_photo = save_upload_file(
                photo_file, "lab_assistants", prefix=f"lab_{assistant_id}",
                allowed_extensions=config.ALLOWED_IMAGE_EXTENSIONS
            )

        if not name or not email or not mobile:
            message = "Please fill all required profile fields."
            message_type = "error"
        elif (new_pass or conf_pass) and (new_pass != conf_pass or len(new_pass) < 6):
            message = "New password must match confirm password and contain at least 6 characters."
            message_type = "error"
        else:
            final_photo = new_photo or assistant.get("photo") or config.DEFAULT_LAB_PHOTO
            execute(
                """
                UPDATE lab_assistants SET assistant_name = %s, email = %s, mobile = %s,
                       department = %s, qualification = %s, photo = %s
                WHERE lab_assistant_id = %s
                """,
                (name, email, mobile, department, qualification, final_photo, assistant_id)
            )

            if new_pass:
                hashed = hash_password(new_pass)
                execute("UPDATE lab_assistants SET password = %s WHERE lab_assistant_id = %s", (hashed, assistant_id))

            session["staff_name"] = name
            session["staff_email"] = email
            session["lab_profile_message"] = "Profile updated successfully."
            session["lab_profile_message_type"] = "success"
            return redirect("/lab_assistant_profile")

    return render_template(
        "lab_assistant_update_profile.html",
        assistant=assistant,
        photo=lab_photo_path(assistant.get("photo")),
        message=message,
        messageType=message_type
    )


# ------------------------------------------------------------
# 3. LAB TEST MANAGEMENT (CATALOG)
# ------------------------------------------------------------
@lab_bp.route("/lab-test-management", methods=["GET", "POST"])
@lab_bp.route("/lab-test-management.php", methods=["GET", "POST"])
@lab_required
def test_management():
    """Lab test catalog: 'add' mode adds tests; 'manage' mode shows the coming-soon page."""
    assistant_id = session["staff_id"]
    mode = "add" if request.args.get("mode") == "add" else "manage"

    # Update / Delete is not available yet in this version (same as the original PHP page).
    if mode == "manage":
        return render_template("lab-test-management.html", mode=mode, editing=False)

    message = ""
    error = ""
    test_name, test_type, description = "", "Regular", ""
    test_icon, price, status = "\u2697", 0.0, "Available"

    if request.method == "POST":
        test_name = request.form.get("test_name", "").strip()
        test_type = request.form.get("test_type", "Regular")
        description = request.form.get("description", "").strip()
        test_icon = request.form.get("test_icon", "").strip() or "\u2697"
        status = request.form.get("status", "Available")
        try:
            price = float(request.form.get("price") or 0)
        except ValueError:
            price = 0.0

        if test_type not in ("Regular", "Specific"):
            test_type = "Regular"
        if status not in ("Available", "Unavailable"):
            status = "Available"

        if not test_name:
            error = "Please enter the test name."
        elif price < 0:
            error = "Price cannot be negative."
        elif request.form.get("action", "") == "add":
            execute(
                "INSERT INTO lab_test_catalog "
                "(lab_assistant_id, test_name, test_type, description, test_icon, price, status) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (assistant_id, test_name, test_type, description, test_icon, price, status),
            )
            # Post/Redirect/Get: stops a browser refresh from adding the same test twice.
            return redirect("/lab-test-management?mode=add&added=1")

    if request.args.get("added"):
        message = "Lab test added successfully. It is now available to patients."

    tests = query_all(
        "SELECT test_id, test_name, test_type, description, test_icon, price, status "
        "FROM lab_test_catalog WHERE lab_assistant_id = %s ORDER BY test_type, test_name",
        (assistant_id,),
    )

    return render_template(
        "lab-test-management.html",
        mode=mode, editing=False,
        tests=tests, message=message, error=error,
        testName=test_name, testType=test_type, description=description,
        testIcon=test_icon, price=price, status=status,
        totalCount=len(tests),
        availableCount=sum(1 for t in tests if t["status"] == "Available"),
        regularCount=sum(1 for t in tests if t["test_type"] == "Regular"),
        specificCount=sum(1 for t in tests if t["test_type"] == "Specific"),
    )


# ------------------------------------------------------------
# 4. LAB REPORT TYPES
# ------------------------------------------------------------
@lab_bp.route("/lab_report_types", methods=["GET", "POST"])
@lab_bp.route("/lab_report_types.php", methods=["GET", "POST"])
@lab_required
def report_types():
    assistant_id = session["staff_id"]
    message = ""
    error = ""

    # Seed defaults if not yet seeded
    seed_row = query_one("SELECT lab_assistant_id FROM lab_report_type_seed_log WHERE lab_assistant_id = %s", (assistant_id,))
    if not seed_row:
        defaults = [
            ("Blood Test Report", "CBC, blood count and other blood laboratory reports."),
            ("Urine Test Report", "Urine analysis and related laboratory reports."),
            ("Biochemistry Report", "Glucose, liver, kidney and chemistry reports."),
            ("Microbiology Report", "Culture, infection and microbiology reports."),
            ("General Laboratory Report", "Other laboratory reports and findings.")
        ]
        for name, desc in defaults:
            execute(
                "INSERT INTO lab_report_types (lab_assistant_id, report_type_name, description) VALUES (%s, %s, %s)",
                (assistant_id, name, desc)
            )
        execute("INSERT IGNORE INTO lab_report_type_seed_log (lab_assistant_id) VALUES (%s)", (assistant_id,))

    # Handle delete
    del_id = request.args.get("delete")
    if del_id:
        execute("DELETE FROM lab_report_types WHERE report_type_id = %s AND lab_assistant_id = %s", (int(del_id), assistant_id))
        return redirect("/lab_report_types")

    if request.method == "POST":
        action = request.form.get("action", "")
        name = request.form.get("report_type_name", "").strip()
        desc = request.form.get("description", "").strip()

        if action == "add":
            if not name:
                error = "Please enter report type name."
            else:
                execute(
                    "INSERT INTO lab_report_types (lab_assistant_id, report_type_name, description) VALUES (%s, %s, %s)",
                    (assistant_id, name, desc)
                )
                message = "Report type added successfully."

        elif action == "update":
            tid = int(request.form.get("report_type_id") or 0)
            st = request.form.get("status", "Active")
            execute(
                "UPDATE lab_report_types SET report_type_name = %s, description = %s, status = %s WHERE report_type_id = %s AND lab_assistant_id = %s",
                (name, desc, st, tid, assistant_id)
            )
            message = "Report type updated."

    types = query_all("SELECT * FROM lab_report_types WHERE lab_assistant_id = %s ORDER BY created_at ASC", (assistant_id,))

    return render_template(
        "lab_report_types.html",
        reportTypes=types,
        message=message,
        error=error
    )


# ------------------------------------------------------------
# 5. LAB BOOKINGS MANAGEMENT
# ------------------------------------------------------------
@lab_bp.route("/lab_bookings", methods=["GET", "POST"])
@lab_bp.route("/lab_bookings.php", methods=["GET", "POST"])
@lab_required
def bookings():
    assistant_id = session["staff_id"]
    message = ""
    error = ""

    valid_statuses = ["Pending", "Processing", "Shipped", "Delivered", "Cancelled"]

    if request.method == "POST":
        action = request.form.get("action", "")
        bid = int(request.form.get("booking_id") or 0)

        if action == "update_status" and bid > 0:
            new_st = request.form.get("status", "Pending")
            if new_st not in valid_statuses:
                new_st = "Pending"
            aff = execute(
                "UPDATE lab_test_bookings SET lab_assistant_id = %s, status = %s WHERE booking_id = %s AND (lab_assistant_id = %s OR lab_assistant_id IS NULL)",
                (assistant_id, new_st, bid, assistant_id)
            )
            if aff:
                message = "Lab booking status updated successfully."
            else:
                error = "This booking could not be updated."

        elif action == "claim" and bid > 0:
            aff = execute(
                "UPDATE lab_test_bookings SET lab_assistant_id = %s WHERE booking_id = %s AND lab_assistant_id IS NULL",
                (assistant_id, bid)
            )
            if aff:
                message = "Lab booking assigned to you."
            else:
                error = "This booking is already assigned to another lab assistant."

    filter_param = request.args.get("filter", "all").lower()

    base_sql = "SELECT * FROM lab_test_bookings WHERE 1=1"
    params = []

    if filter_param == "home":
        base_sql += " AND collection_type = 'Home Collection'"
    elif filter_param == "lab":
        base_sql += " AND collection_type = 'Lab Collection'"
    elif filter_param in ["pending", "processing", "shipped", "delivered", "cancelled"]:
        base_sql += " AND LOWER(status) = %s"
        params.append(filter_param)

    base_sql += " ORDER BY test_date DESC, test_time DESC"
    all_bookings = query_all(base_sql, params)

    return render_template(
        "lab_bookings.html",
        bookings=all_bookings,
        assistantId=assistant_id,
        currentFilter=filter_param,
        message=message,
        error=error
    )


# ------------------------------------------------------------
# 6. LAB REPORTS PUBLISHING
# ------------------------------------------------------------
@lab_bp.route("/lab_reports", methods=["GET", "POST"])
@lab_bp.route("/lab_reports.php", methods=["GET", "POST"])
@lab_required
def reports():
    assistant_id = session["staff_id"]
    message = ""
    error = ""
    open_booking = int(request.args.get("booking") or 0)

    if request.method == "POST":
        action = request.form.get("action", "")
        bid = int(request.form.get("booking_id") or 0)

        if action == "save_report" and bid > 0:
            type_id = int(request.form.get("report_type_id") or 0)
            title = request.form.get("report_title", "").strip()
            notes = request.form.get("report_notes", "").strip()

            booking = query_one(
                "SELECT booking_id, patient_id, patient_name, test_name, status, report_path FROM lab_test_bookings WHERE booking_id = %s AND lab_assistant_id = %s LIMIT 1",
                (bid, assistant_id)
            )

            if not booking:
                error = "This booking is not assigned to you."
            elif not title:
                error = "Please enter a report title."
            else:
                type_name = "Laboratory Report"
                if type_id > 0:
                    tr = query_one("SELECT report_type_name FROM lab_report_types WHERE report_type_id = %s AND lab_assistant_id = %s LIMIT 1", (type_id, assistant_id))
                    if tr:
                        type_name = tr["report_type_name"]

                file = request.files.get("report_file")
                rel_path = None
                if file and file.filename:
                    rel_path = save_upload_file(
                        file, "lab_reports", prefix=f"lab_rep_{bid}",
                        allowed_extensions=config.ALLOWED_DOC_EXTENSIONS
                    )

                if not rel_path and not booking.get("report_path"):
                    error = "Please upload a report document (PDF, JPG, PNG, WEBP)."
                else:
                    final_file = rel_path or booking.get("report_path")
                    execute(
                        """
                        INSERT INTO lab_test_reports
                        (booking_id, patient_id, lab_assistant_id, report_type_id, report_type_name, report_title, report_notes, report_file, report_status)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'Published')
                        ON DUPLICATE KEY UPDATE
                            report_type_id = VALUES(report_type_id),
                            report_type_name = VALUES(report_type_name),
                            report_title = VALUES(report_title),
                            report_notes = VALUES(report_notes),
                            report_file = VALUES(report_file),
                            report_status = 'Published'
                        """,
                        (bid, booking["patient_id"], assistant_id, type_id or None, type_name, title, notes, final_file)
                    )
                    execute(
                        "UPDATE lab_test_bookings SET status = 'Delivered', report_path = %s WHERE booking_id = %s",
                        (final_file, bid)
                    )
                    message = "Report published successfully. Booking marked as Delivered."

        elif action == "delete_report":
            rid = int(request.form.get("report_id") or 0)
            rep = query_one("SELECT report_id, booking_id, report_file FROM lab_test_reports WHERE report_id = %s AND lab_assistant_id = %s LIMIT 1", (rid, assistant_id))
            if rep:
                execute("DELETE FROM lab_test_reports WHERE report_id = %s", (rid,))
                execute("UPDATE lab_test_bookings SET report_path = '' WHERE booking_id = %s", (rep["booking_id"],))
                message = "Report removed."

    assigned_bookings = query_all(
        """
        SELECT b.booking_id, b.booking_number, b.patient_name, b.test_name, b.status,
               r.report_id, r.report_title, r.report_file, r.report_status, r.created_at AS report_date
        FROM lab_test_bookings b
        LEFT JOIN lab_test_reports r ON r.booking_id = b.booking_id
        WHERE b.lab_assistant_id = %s
        ORDER BY b.test_date DESC
        """,
        (assistant_id,)
    )

    types = query_all("SELECT * FROM lab_report_types WHERE lab_assistant_id = %s AND status = 'Active'", (assistant_id,))

    return render_template(
        "lab_reports.html",
        bookings=assigned_bookings,
        reportTypes=types,
        openBooking=open_booking,
        message=message,
        error=error
    )
