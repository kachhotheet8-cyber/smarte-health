import os
import re
from datetime import datetime, date
from flask import Blueprint, request, redirect, url_for, session, render_template
from db import query_one, query_all, execute, insert_id
from security import hash_password
from session_helpers import admin_required
from utils import (
    admin_photo_path, format_currency, format_date, format_datetime,
    status_class, save_upload_file
)
import config

admin_bp = Blueprint("admin", __name__)


# ------------------------------------------------------------
# 1. ADMIN DASHBOARD
# ------------------------------------------------------------
@admin_bp.route("/admin_dashboard")
@admin_bp.route("/admin_dashboard.php")
@admin_required
def dashboard():
    admin_name = session.get("admin_name", "Admin")
    admin_email = session.get("admin_email", "")
    admin_photo = admin_photo_path(session.get("admin_photo"))

    patient_count = query_one("SELECT COUNT(*) total FROM patients")["total"]
    doctor_count = query_one("SELECT COUNT(*) total FROM doctors")["total"]
    lab_count = query_one("SELECT COUNT(*) total FROM lab_assistants")["total"]
    store_count = query_one("SELECT COUNT(*) total FROM medicine_store_owners")["total"]

    leave_count = query_one("SELECT COUNT(*) total FROM doctor_leave_requests WHERE status='Pending'")["total"]
    leave_lab = query_one("SELECT COUNT(*) total FROM lab_assistant_leave_requests WHERE status='Pending'")["total"]

    today_appointments = query_one("SELECT COUNT(*) total FROM appointments WHERE DATE(appointment_date) = CURDATE()")["total"]
    today_lab = query_one("SELECT COUNT(*) total FROM lab_test_bookings WHERE DATE(test_date) = CURDATE()")["total"]
    today_orders = query_one("SELECT COUNT(*) total FROM medicine_orders WHERE DATE(order_date) = CURDATE()")["total"]

    income_app = query_one("SELECT COALESCE(SUM(payment_amount),0) total FROM appointments WHERE DATE(appointment_date) = CURDATE() AND payment_status = 'Paid'")["total"]
    income_lab = query_one("SELECT COALESCE(SUM(payment_amount),0) total FROM lab_test_bookings WHERE DATE(test_date) = CURDATE() AND payment_status = 'Paid'")["total"]
    income_med = query_one("SELECT COALESCE(SUM(total_amount),0) total FROM medicine_orders WHERE DATE(order_date) = CURDATE() AND payment_status = 'Paid'")["total"]
    today_income = float(income_app) + float(income_lab) + float(income_med)

    return render_template(
        "admin_dashboard.html",
        adminName=admin_name,
        adminEmail=admin_email,
        adminPhoto=admin_photo,
        patientCount=patient_count,
        doctorCount=doctor_count,
        labCount=lab_count,
        storeCount=store_count,
        leaveCount=leave_count,
        leaveLab=leave_lab,
        todayAppointments=today_appointments,
        todayLab=today_lab,
        todayOrders=today_orders,
        todayIncome=today_income,
        currentPage="admin_dashboard.php"
    )


# ------------------------------------------------------------
# 2. ADD STAFF ACCOUNTS (DOCTOR, LAB ASSISTANT, STORE OWNER)
# ------------------------------------------------------------
@admin_bp.route("/admin_add_staff", methods=["GET", "POST"])
@admin_bp.route("/admin_add_staff.php", methods=["GET", "POST"])
@admin_required
def add_staff():
    admin_name = session.get("admin_name", "Admin")
    admin_photo = admin_photo_path(session.get("admin_photo"))
    message = ""
    message_type = ""
    selected_role = "doctor"

    if request.method == "POST" and "create_staff" in request.form:
        staff_role = request.form.get("staff_role", "").strip()
        selected_role = staff_role or "doctor"
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        mobile = request.form.get("mobile", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not all([staff_role, name, email, mobile, password, confirm_password]):
            message = "Please fill all required fields."
            message_type = "error"
        elif not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            message = "Please enter a valid email address."
            message_type = "error"
        elif password != confirm_password:
            message = "Password and confirm password do not match."
            message_type = "error"
        elif len(password) < 6:
            message = "Password must contain at least 6 characters."
            message_type = "error"
        else:
            hashed_pw = hash_password(password)

            if staff_role == "doctor":
                spec = request.form.get("specialization", "").strip()
                qual = request.form.get("qualification", "").strip()
                exp = int(request.form.get("experience_years") or 0)
                fee = float(request.form.get("fee") or 500)
                langs = request.form.get("languages", "Hindi, English").strip()
                short_info = request.form.get("short_info", "Experienced healthcare professional.").strip()
                full_info = request.form.get("full_info", "").strip()
                clinic = request.form.get("clinic_address", "").strip()

                if not spec or not qual or not clinic:
                    message = "Please fill specialization, qualification and clinic address."
                    message_type = "error"
                else:
                    existing = query_one("SELECT doctor_id FROM doctors WHERE email = %s LIMIT 1", (email,))
                    if existing:
                        message = "A doctor account with this email already exists."
                        message_type = "error"
                    else:
                        execute(
                            """
                            INSERT INTO doctors
                            (doctor_name, email, password, specialization, qualification,
                             experience_years, rating, fee, languages, short_info, full_info,
                             clinic_address, status, photo)
                            VALUES (%s, %s, %s, %s, %s, %s, 4.5, %s, %s, %s, %s, %s, 'Active', %s)
                            """,
                            (name, email, hashed_pw, spec, qual, exp, fee, langs, short_info, full_info, clinic, config.DEFAULT_DOCTOR_PHOTO)
                        )
                        message = "Doctor account created successfully."
                        message_type = "success"

            elif staff_role == "lab_assistant":
                department = request.form.get("department", "Laboratory").strip()
                qual = request.form.get("staff_qualification", "").strip()

                existing = query_one("SELECT lab_assistant_id FROM lab_assistants WHERE email = %s LIMIT 1", (email,))
                if existing:
                    message = "A lab assistant account with this email already exists."
                    message_type = "error"
                else:
                    execute(
                        """
                        INSERT INTO lab_assistants
                        (assistant_name, email, mobile, password, department, qualification, status, photo)
                        VALUES (%s, %s, %s, %s, %s, %s, 'Active', %s)
                        """,
                        (name, email, mobile, hashed_pw, department, qual, config.DEFAULT_LAB_PHOTO)
                    )
                    message = "Lab assistant account created successfully."
                    message_type = "success"

            elif staff_role == "store_owner":
                store_name = request.form.get("store_name", "").strip()
                store_address = request.form.get("store_address", "").strip()

                if not store_name or not store_address:
                    message = "Please fill medical store name and address."
                    message_type = "error"
                else:
                    existing = query_one("SELECT store_owner_id FROM medicine_store_owners WHERE email = %s LIMIT 1", (email,))
                    if existing:
                        message = "A store owner account with this email already exists."
                        message_type = "error"
                    else:
                        execute(
                            """
                            INSERT INTO medicine_store_owners
                            (owner_name, email, mobile, password, store_name, store_address, status, photo)
                            VALUES (%s, %s, %s, %s, %s, %s, 'Active', %s)
                            """,
                            (name, email, mobile, hashed_pw, store_name, store_address, config.DEFAULT_STORE_PHOTO)
                        )
                        message = "Medical store owner account created successfully."
                        message_type = "success"

    return render_template(
        "admin_add_staff.html",
        adminName=admin_name,
        adminPhoto=admin_photo,
        message=message,
        messageType=message_type,
        selectedRole=selected_role,
        currentPage="admin_add_staff.php"
    )


# ------------------------------------------------------------
# 3. LEAVE APPLICATIONS & ACTIONS
# ------------------------------------------------------------
@admin_bp.route("/admin_leave_applications")
@admin_bp.route("/admin_leave_applications.php")
@admin_required
def leave_applications():
    admin_name = session.get("admin_name", "Admin")
    admin_photo = admin_photo_path(session.get("admin_photo"))

    doctor_leaves = query_all(
        """
        SELECT r.leave_id, r.leave_title, r.start_date, r.end_date, r.short_reason,
               r.leave_application, r.status, r.admin_note, r.reviewed_at, r.created_at,
               d.doctor_name, d.specialization
        FROM doctor_leave_requests r
        INNER JOIN doctors d ON d.doctor_id = r.doctor_id
        ORDER BY r.created_at DESC, r.leave_id DESC
        """
    )

    lab_leaves = query_all(
        """
        SELECT r.leave_id, r.leave_title, r.start_date, r.end_date, r.short_reason,
               r.leave_application, r.status, r.admin_note, r.reviewed_at, r.created_at,
               l.assistant_name
        FROM lab_assistant_leave_requests r
        LEFT JOIN lab_assistants l ON l.lab_assistant_id = r.lab_assistant_id
        ORDER BY r.created_at DESC, r.leave_id DESC
        """
    )

    return render_template(
        "admin_leave_applications.html",
        doctorLeaves=doctor_leaves,
        labLeaves=lab_leaves,
        adminName=admin_name,
        adminPhoto=admin_photo,
        currentPage="admin_leave_applications.php"
    )


@admin_bp.route("/admin_leave_action", methods=["POST"])
@admin_bp.route("/admin_leave_action.php", methods=["POST"])
@admin_required
def leave_action():
    leave_id = int(request.form.get("leave_id") or 0)
    action = request.form.get("action", "")
    admin_note = request.form.get("admin_note", "").strip()

    if leave_id > 0 and action in ["approve", "reject"]:
        new_status = "Approved" if action == "approve" else "Rejected"
        execute(
            "UPDATE doctor_leave_requests SET status = %s, admin_note = %s, reviewed_at = NOW() WHERE leave_id = %s AND status = 'Pending'",
            (new_status, admin_note, leave_id)
        )

        if new_status == "Approved":
            execute(
                """
                UPDATE doctors d
                INNER JOIN doctor_leave_requests r ON d.doctor_id = r.doctor_id
                SET d.availability_status = 'Not Available', d.availability_reason = r.short_reason
                WHERE r.leave_id = %s
                """,
                (leave_id,)
            )

    return redirect("/admin_leave_applications#doctor-leaves")


# ------------------------------------------------------------
# 4. PLATFORM OVERVIEW
# ------------------------------------------------------------
@admin_bp.route("/admin_platform_overview")
@admin_bp.route("/admin_platform_overview.php")
@admin_required
def platform_overview():
    admin_name = session.get("admin_name", "Admin")
    admin_photo = admin_photo_path(session.get("admin_photo"))

    doctors = query_all(
        """
        SELECT d.doctor_id, d.doctor_name, d.email, d.mobile, d.specialization, d.qualification, d.fee,
               (SELECT COUNT(*) FROM appointments a WHERE a.doctor_id = d.doctor_id AND a.status = 'Completed') completed_count,
               (SELECT COUNT(*) FROM appointments a WHERE a.doctor_id = d.doctor_id AND a.status IN ('Pending','Accepted','Rescheduled')) pending_count,
               (SELECT COUNT(*) FROM appointments a WHERE a.doctor_id = d.doctor_id AND a.status = 'Cancelled') cancelled_count,
               (SELECT COALESCE(SUM(a.payment_amount), 0) FROM appointments a WHERE a.doctor_id = d.doctor_id AND a.appointment_date = CURDATE() AND a.payment_status = 'Paid' AND a.status <> 'Cancelled') today_income
        FROM doctors d ORDER BY d.doctor_name ASC
        """
    )

    labs = query_all(
        """
        SELECT la.lab_assistant_id, la.assistant_name, la.email, la.mobile, la.department, la.qualification,
               (SELECT COUNT(*) FROM lab_test_bookings b WHERE b.lab_assistant_id = la.lab_assistant_id AND b.status = 'Delivered') completed_count,
               (SELECT COUNT(*) FROM lab_test_bookings b WHERE b.lab_assistant_id = la.lab_assistant_id AND b.status IN ('Pending','Processing','Shipped')) pending_count,
               (SELECT COUNT(*) FROM lab_test_bookings b WHERE b.lab_assistant_id = la.lab_assistant_id AND b.status = 'Cancelled') cancelled_count,
               (SELECT COUNT(*) FROM lab_test_reports r WHERE r.lab_assistant_id = la.lab_assistant_id) report_count,
               (SELECT COALESCE(SUM(b.payment_amount), 0) FROM lab_test_bookings b WHERE b.lab_assistant_id = la.lab_assistant_id AND b.test_date = CURDATE() AND b.payment_status = 'Paid' AND b.status <> 'Cancelled') today_income
        FROM lab_assistants la ORDER BY la.assistant_name ASC
        """
    )

    stores = query_all(
        """
        SELECT s.store_owner_id, s.owner_name, s.email, s.mobile, s.store_name,
               (SELECT COUNT(*) FROM medicine_orders o WHERE o.store_owner_id = s.store_owner_id AND o.order_status = 'Delivered') completed_count,
               (SELECT COUNT(*) FROM medicine_orders o WHERE o.store_owner_id = s.store_owner_id AND o.order_status IN ('Pending','Processing','Shipped')) pending_count,
               (SELECT COUNT(*) FROM medicine_orders o WHERE o.store_owner_id = s.store_owner_id AND o.order_status = 'Cancelled') cancelled_count,
               (SELECT COALESCE(SUM(o.total_amount), 0) FROM medicine_orders o WHERE o.store_owner_id = s.store_owner_id AND DATE(o.order_date) = CURDATE() AND o.payment_status = 'Paid' AND o.order_status <> 'Cancelled') today_income
        FROM medicine_store_owners s ORDER BY s.owner_name ASC
        """
    )

    patients = query_all(
        """
        SELECT p.patient_id, p.username, p.email, p.mobile, p.created_at,
               (SELECT COUNT(*) FROM appointments a WHERE a.patient_id = p.patient_id) appointment_count,
               (SELECT COUNT(*) FROM lab_test_bookings b WHERE b.patient_id = p.patient_id) lab_count,
               (SELECT COUNT(*) FROM medicine_orders o WHERE o.patient_id = p.patient_id) medicine_count
        FROM patients p ORDER BY p.created_at DESC
        """
    )

    return render_template(
        "admin_platform_overview.html",
        doctors=doctors,
        labs=labs,
        stores=stores,
        patients=patients,
        adminName=admin_name,
        adminPhoto=admin_photo,
        currentPage="admin_platform_overview.php"
    )


# ------------------------------------------------------------
# 5. ADMIN PROFILE & UPDATE
# ------------------------------------------------------------
@admin_bp.route("/admin_profile", methods=["GET", "POST"])
@admin_bp.route("/admin_profile.php", methods=["GET", "POST"])
@admin_required
def profile():
    admin_id = session["admin_id"]
    admin = query_one("SELECT admin_name, email, mobile, photo FROM admins WHERE admin_id = %s LIMIT 1", (admin_id,)) or {}

    message = ""
    message_type = ""

    if request.method == "POST" and "update_profile" in request.form:
        name = request.form.get("admin_name", "").strip()
        email = request.form.get("email", "").strip()
        mobile = request.form.get("mobile", "").strip()
        new_pass = request.form.get("new_password", "")
        confirm = request.form.get("confirm_password", "")

        photo_file = request.files.get("profile_photo")
        new_photo = None
        if photo_file and photo_file.filename:
            new_photo = save_upload_file(
                photo_file, "admin_profiles", prefix=f"admin_{admin_id}",
                allowed_extensions=config.ALLOWED_IMAGE_EXTENSIONS
            )

        if not name or not email:
            message = "Name and email are required."
            message_type = "error"
        elif not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            message = "Please enter a valid email address."
            message_type = "error"
        elif new_pass and (new_pass != confirm or len(new_pass) < 6):
            message = "New password must match confirm password and contain at least 6 characters."
            message_type = "error"
        else:
            dup = query_one("SELECT admin_id FROM admins WHERE email = %s AND admin_id != %s LIMIT 1", (email, admin_id))
            if dup:
                message = "This email is already in use by another admin."
                message_type = "error"
            else:
                final_photo = new_photo or admin.get("photo") or config.DEFAULT_ADMIN_PHOTO
                execute(
                    "UPDATE admins SET admin_name = %s, email = %s, mobile = %s, photo = %s WHERE admin_id = %s",
                    (name, email, mobile, final_photo, admin_id)
                )

                if new_pass:
                    hashed = hash_password(new_pass)
                    execute("UPDATE admins SET password = %s WHERE admin_id = %s", (hashed, admin_id))

                session["admin_name"] = name
                session["admin_email"] = email
                session["admin_photo"] = final_photo
                message = "Admin profile updated successfully."
                message_type = "success"
                admin = query_one("SELECT admin_name, email, mobile, photo FROM admins WHERE admin_id = %s LIMIT 1", (admin_id,)) or {}

    return render_template(
        "admin_profile.html",
        admin=admin,
        adminName=admin.get("admin_name", "Admin"),
        email=admin.get("email", ""),
        mobile=admin.get("mobile", ""),
        photo=admin_photo_path(admin.get("photo")),
        message=message,
        messageType=message_type,
        currentPage="admin_profile.php"
    )
