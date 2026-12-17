import os
import re
from datetime import datetime, date
from flask import (
    Blueprint, request, redirect, url_for, session, render_template,
    send_file, abort, jsonify
)
from db import query_one, query_all, execute, insert_id, get_db
from security import hash_password
from session_helpers import current_role, patient_required
from utils import (
    patient_photo_path, doctor_photo_path, medicine_image_path,
    create_appointment_number, create_order_number, create_lab_booking_number,
    save_upload_file, format_currency, format_date, format_datetime, status_class,
    validate_utr_id, validate_upi_transaction_id, validate_and_hash_payment_screenshot
)
import config

patient_bp = Blueprint("patient", __name__)

ALLOWED_PAYMENT_APPS = {
    "phonepe": "PhonePe",
    "gpay": "GPay",
    "paytm": "Paytm",
}
ALLOWED_REMINDER_DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def _normalize_payment_method(raw_value):
    """Maps a submitted payment app name to an allowed payment_method label."""
    key = (raw_value or "").strip().lower()
    return ALLOWED_PAYMENT_APPS.get(key, "Online Payment")


def _format_reminder_time(raw_time):
    """Formats a DB TIME/timedelta/str value into (HH:MM, 12h display string)."""
    if hasattr(raw_time, "total_seconds"):
        total_secs = int(raw_time.total_seconds())
        hours = (total_secs // 3600) % 24
        minutes = (total_secs % 3600) // 60
        time_24 = f"{hours:02d}:{minutes:02d}"
    else:
        parts = str(raw_time or "08:00").split(":")
        hours = int(parts[0]) % 24
        minutes = int(parts[1]) if len(parts) > 1 else 0
        time_24 = f"{hours:02d}:{minutes:02d}"

    dt = datetime.strptime(time_24, "%H:%M")
    return time_24, dt.strftime("%I:%M %p")


def _serialize_reminder(row):
    """Normalizes a medicine_reminders DB row for template rendering and JSON."""
    time_24, time_display = _format_reminder_time(row.get("reminder_time"))
    days_raw = [d.strip() for d in str(row.get("reminder_days") or "").split(",") if d.strip()]
    return {
        "reminder_id": row["reminder_id"],
        "medicine_name": row.get("medicine_name", ""),
        "quantity_ml": row.get("quantity_ml", ""),
        "time_24": time_24,
        "time_display": time_display,
        "days_list": days_raw,
        "reminder_days": ", ".join(days_raw),
        "is_daily": len(days_raw) == 7,
        "is_active": bool(row.get("is_active", 1)),
    }


# ------------------------------------------------------------
# 1. ROOT & STATIC INFO PAGES
# ------------------------------------------------------------
@patient_bp.route("/")
@patient_bp.route("/index.php")
def root_redirect():
    return redirect("/home")


@patient_bp.route("/home")
@patient_bp.route("/home.php")
def home():
    is_logged_in = False
    patient_name = "Patient"
    photo = config.DEFAULT_PATIENT_PHOTO

    if current_role() == "patient" and session.get("patient_id"):
        is_logged_in = True
        patient = query_one("SELECT username, photo FROM patients WHERE patient_id = %s", (session["patient_id"],))
        if patient:
            patient_name = patient.get("username", "Patient")
            photo = patient_photo_path(patient.get("photo"))

    sql = """
    SELECT d.doctor_id, d.doctor_name, d.specialization, d.experience_years,
           CASE WHEN COUNT(ar.review_id) > 0 THEN ROUND(AVG(ar.rating),1) ELSE d.rating END AS rating,
           COUNT(ar.review_id) AS review_count,
           d.short_info, d.photo, d.availability_status, d.availability_reason
    FROM doctors d
    LEFT JOIN appointment_reviews ar ON ar.doctor_id = d.doctor_id
    GROUP BY d.doctor_id, d.doctor_name, d.specialization, d.experience_years, d.rating, d.short_info, d.photo, d.availability_status, d.availability_reason
    ORDER BY d.doctor_id ASC
    """
    doctors = query_all(sql)
    for doc in doctors:
        doc["photo_path"] = doctor_photo_path(doc.get("photo"))

    return render_template(
        "home.html",
        isLoggedIn=is_logged_in,
        patientName=patient_name,
        photo=photo,
        doctors=doctors,
        currentPage="home.php"
    )


@patient_bp.route("/about")
@patient_bp.route("/about.php")
def about():
    return render_template("about.html", currentPage="about.php")


@patient_bp.route("/services")
@patient_bp.route("/services.php")
@patient_bp.route("/service")
@patient_bp.route("/service.php")
def services():
    return render_template("services.html", currentPage="service.php")


@patient_bp.route("/contact")
@patient_bp.route("/contact.php")
def contact():
    return render_template("contact.html", currentPage="contact.php")


# ------------------------------------------------------------
# 2. PATIENT PROFILE, UPDATE PROFILE & DOCUMENTS
# ------------------------------------------------------------

# Cards shown on the profile page (port of the PHP $historyGroups array).
HISTORY_GROUPS = {
    "Doctor Appointment": {"id": "doctor-history", "title": "Doctor Appointments",
                           "text": "Your previous doctor visits and appointment records.", "class": "doctor-history"},
    "Lab Testing": {"id": "lab-history", "title": "Lab Testing",
                    "text": "Your previous laboratory test booking records.", "class": "lab-history"},
    "Medicine Order": {"id": "medicine-history", "title": "Medicine Orders",
                       "text": "Your medicine purchase and order records.", "class": "medicine-history"},
    "Online Chat": {"id": "chat-history", "title": "Online Chat",
                    "text": "Your previous online consultation chat records.", "class": "chat-history"},
}

@patient_bp.route("/profile")
@patient_bp.route("/profile.php")
@patient_required
def profile():
    patient_id = session["patient_id"]
    patient = query_one("SELECT username, email, mobile, photo, created_at FROM patients WHERE patient_id = %s", (patient_id,))
    if not patient:
        return redirect("/home")

    name = patient.get("username", "Patient")
    email = patient.get("email", "")
    mobile = patient.get("mobile", "")
    photo = patient_photo_path(patient.get("photo"))

    # Healthcare History
    history = {
        "Doctor Appointment": [],
        "Lab Testing": [],
        "Medicine Order": [],
        "Online Chat": []
    }

    # Appointments
    app_sql = """
    SELECT a.appointment_id, a.appointment_number, a.doctor_name, a.doctor_id,
           a.appointment_type, a.appointment_date, a.appointment_time,
           a.payment_amount, a.payment_status, a.utr_id, a.upi_transaction_id,
           a.payment_screenshot, a.status, a.description,
           ar.review_id, ar.rating AS review_rating, ar.review AS review_text
    FROM appointments a
    LEFT JOIN appointment_reviews ar ON ar.appointment_id = a.appointment_id
    WHERE a.patient_id = %s
    ORDER BY a.appointment_date DESC, a.appointment_time DESC, a.appointment_id DESC
    """
    appointments = query_all(app_sql, (patient_id,))
    for row in appointments:
        st = (row.get("status") or "Pending").lower()
        history["Doctor Appointment"].append({
            "id": row["appointment_id"],
            "title": f"Appointment with Dr. {row.get('doctor_name', '')}",
            "details": f"{row.get('appointment_type', '')} | Appointment No. {row.get('appointment_number') or 'Not assigned'}",
            "history_date": f"{row.get('appointment_date')} {row.get('appointment_time')}",
            "status": row.get("status") or "Pending",
            "payment_status": row.get("payment_status") or "Pending",
            "payment_amount": row.get("payment_amount"),
            "utr_id": row.get("utr_id") or "",
            "upi_transaction_id": row.get("upi_transaction_id") or "",
            "payment_screenshot": row.get("payment_screenshot") or "",
            "cancel_allowed": st not in ("completed", "cancelled"),
            "doctor_id": row.get("doctor_id"),
            "review_id": row.get("review_id") or 0,
            "review_rating": row.get("review_rating") or 0,
            "review_text": row.get("review_text") or "",
            "raw": row
        })

    # Lab Bookings
    lab_sql = """
    SELECT b.booking_id, b.booking_number, b.test_name, b.collection_type,
           b.test_date, b.test_time, b.payment_status, b.status, b.report_path,
           r.report_id, r.report_type_name
    FROM lab_test_bookings b
    LEFT JOIN lab_test_reports r ON r.booking_id = b.booking_id
    WHERE b.patient_id = %s
    ORDER BY b.test_date DESC, b.test_time DESC
    """
    lab_bookings = query_all(lab_sql, (patient_id,))
    for row in lab_bookings:
        history["Lab Testing"].append({
            "id": row["booking_id"],
            "title": row.get("test_name", ""),
            "details": f"{row.get('collection_type', '')} | Booking No. {row.get('booking_number') or 'Not assigned'}",
            "history_date": f"{row.get('test_date')} {row.get('test_time')}",
            "status": row.get("status") or "Pending",
            "payment_status": row.get("payment_status") or "Pending",
            "report_id": row.get("report_id") or 0,
            "report_type_name": row.get("report_type_name") or "",
            "report_path": row.get("report_path") or "",
            "raw": row
        })

    # Medicine Orders
    order_sql = """
    SELECT o.order_id, o.order_number, o.total_amount, o.payment_status,
           o.order_status, o.order_date, b.bill_file
    FROM medicine_orders o
    LEFT JOIN medicine_order_bills b ON b.order_id = o.order_id
    WHERE o.patient_id = %s
    ORDER BY o.order_date DESC
    """
    orders = query_all(order_sql, (patient_id,))
    for row in orders:
        history["Medicine Order"].append({
            "id": row["order_id"],
            "title": f"Medicine Order #{row.get('order_number')}",
            "details": f"Total Amount: ₹{format_currency(row.get('total_amount', 0))} | Payment: {row.get('payment_status', 'Pending')}",
            "history_date": str(row.get("order_date")),
            "status": row.get("order_status") or "Pending",
            "payment_status": row.get("payment_status") or "Pending",
            "bill_file": row.get("bill_file"),
            "raw": row
        })

    # Online chat consultations
    chats = query_all(
        """
        SELECT c.consultation_id, c.problem, c.status, c.started_at, c.updated_at,
               d.doctor_name, d.specialization
        FROM online_consultations c
        INNER JOIN doctors d ON d.doctor_id = c.doctor_id
        WHERE c.patient_id = %s
        ORDER BY c.updated_at DESC, c.consultation_id DESC
        """,
        (patient_id,),
    )
    for row in chats:
        preview = (row.get("problem") or "").strip()
        if preview == "":
            preview = "Problem details were shared inside the chat."
        elif len(preview) > 90:
            preview = preview[:87] + "..."
        history["Online Chat"].append({
            "id": row["consultation_id"],
            "title": f"Chat with Dr. {row.get('doctor_name', '')}",
            "details": f"{row.get('specialization') or 'Doctor'} | {preview}",
            "history_date": str(row.get("updated_at") or row.get("started_at")),
            "status": row.get("status") or "Active",
        })

    # Documents
    doc_sql = "SELECT document_id, document_name, document_type, file_path, uploaded_at FROM patient_documents WHERE patient_id = %s ORDER BY uploaded_at DESC"
    documents = query_all(doc_sql, (patient_id,))

    rem_row = query_one(
        "SELECT COUNT(*) AS cnt FROM medicine_reminders WHERE patient_id = %s AND is_active = 1",
        (patient_id,)
    )
    reminder_count = int(rem_row["cnt"]) if rem_row else 0

    appointment_error = session.pop("appointment_error", "")
    appointment_success = session.pop("appointment_success", "")

    return render_template(
        "profile.html",
        patient=patient,
        name=name,
        email=email,
        mobile=mobile,
        photo=photo,
        patientId=patient_id,
        history=history,
        historyGroups=HISTORY_GROUPS,
        totalHistory=sum(len(items) for items in history.values()),
        documents=documents,
        reminderCount=reminder_count,
        appointment_error=appointment_error,
        appointment_success=appointment_success
    )


@patient_bp.route("/update_profile", methods=["GET", "POST"])
@patient_bp.route("/update_profile.php", methods=["GET", "POST"])
@patient_required
def update_profile():
    patient_id = session["patient_id"]
    message = ""
    message_type = ""

    if request.method == "POST":
        name = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        mobile = request.form.get("mobile", "").strip()
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not name or not email or not mobile:
            message = "Please fill all basic profile fields."
            message_type = "error"
        elif not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            message = "Please enter a valid email address."
            message_type = "error"
        elif not re.match(r"^[0-9+() -]{10,15}$", mobile):
            message = "Please enter a valid mobile number."
            message_type = "error"
        elif (new_password or confirm_password) and (not new_password or not confirm_password):
            message = "Fill both new password fields to change your password."
            message_type = "error"
        elif new_password and len(new_password) < 6:
            message = "New password must contain at least 6 characters."
            message_type = "error"
        elif new_password != confirm_password:
            message = "New password and confirm password do not match."
            message_type = "error"
        else:
            # Handle photo upload
            photo_file = request.files.get("profile_photo")
            new_photo_path = None
            if photo_file and photo_file.filename:
                new_photo_path = save_upload_file(
                    photo_file, "patients", prefix=f"patient_{patient_id}",
                    allowed_extensions=config.ALLOWED_IMAGE_EXTENSIONS
                )
                if not new_photo_path:
                    message = "Please upload a valid JPG, PNG, or WEBP image up to 2 MB."
                    message_type = "error"

            if not message:
                try:
                    if new_photo_path:
                        execute(
                            "UPDATE patients SET username = %s, email = %s, mobile = %s, photo = %s WHERE patient_id = %s",
                            (name, email, mobile, new_photo_path, patient_id)
                        )
                    else:
                        execute(
                            "UPDATE patients SET username = %s, email = %s, mobile = %s WHERE patient_id = %s",
                            (name, email, mobile, patient_id)
                        )

                    if new_password:
                        hashed = hash_password(new_password)
                        execute("UPDATE patients SET password = %s WHERE patient_id = %s", (hashed, patient_id))

                    session["patient_username"] = name
                    return redirect("/profile")
                except Exception:
                    message = "This email may already be used by another patient."
                    message_type = "error"

    patient = query_one("SELECT username, email, mobile, photo, created_at FROM patients WHERE patient_id = %s", (patient_id,))
    if not patient:
        return redirect("/home")

    name = patient.get("username", "Patient")
    email = patient.get("email", "")
    mobile = patient.get("mobile", "")
    photo = patient_photo_path(patient.get("photo"))

    filled = sum([bool(name), bool(email), bool(mobile), bool(patient.get("photo"))])
    profile_percent = round((filled / 4) * 100)

    return render_template(
        "update_profile.html",
        patient=patient,
        patientId=patient_id,
        name=name,
        email=email,
        mobile=mobile,
        photo=photo,
        profilePercent=profile_percent,
        message=message,
        messageType=message_type,
        upiId=config.UPI_ID,
        upiMerchantName=config.UPI_MERCHANT_NAME
    )


@patient_bp.route("/upload_document", methods=["POST"])
@patient_bp.route("/upload_document.php", methods=["POST"])
@patient_required
def upload_document():
    patient_id = session["patient_id"]
    document_type = request.form.get("document_type", "General Document")
    doc_file = request.files.get("document_file")

    if doc_file and doc_file.filename:
        file_path = save_upload_file(
            doc_file, "patient_documents", prefix=f"patient_{patient_id}",
            allowed_extensions=config.ALLOWED_DOC_EXTENSIONS
        )
        if file_path:
            orig_name = os.path.basename(doc_file.filename)
            execute(
                "INSERT INTO patient_documents (patient_id, document_name, document_type, file_path) VALUES (%s, %s, %s, %s)",
                (patient_id, orig_name, document_type, file_path)
            )

    return redirect("/profile")


# ------------------------------------------------------------
# 3. APPOINTMENT BOOKING, CANCEL & REVIEW
# ------------------------------------------------------------
@patient_bp.route("/appointment-booking", methods=["GET", "POST"])
@patient_bp.route("/appointment-booking.php", methods=["GET", "POST"])
@patient_required
def appointment_booking():
    patient_id = session["patient_id"]
    doctor_id = int(request.args.get("doctor_id") or request.form.get("doctor_id") or 0)

    # Fetch doctor details
    doctor_sql = """
    SELECT d.doctor_id, d.doctor_name, d.specialization, d.qualification, d.experience_years,
           CASE WHEN COUNT(ar.review_id) > 0 THEN ROUND(AVG(ar.rating),1) ELSE d.rating END AS rating,
           COUNT(ar.review_id) AS review_count,
           d.fee, d.languages, d.short_info, d.clinic_address
    FROM doctors d
    LEFT JOIN appointment_reviews ar ON ar.doctor_id = d.doctor_id
    WHERE d.doctor_id = %s
    GROUP BY d.doctor_id, d.doctor_name, d.specialization, d.qualification, d.experience_years, d.rating, d.fee, d.languages, d.short_info, d.clinic_address
    """
    doctor = query_one(doctor_sql, (doctor_id,))
    if not doctor:
        session["message"] = "Doctor not found."
        return redirect("/home#doctors")

    patient = query_one("SELECT username, email, mobile, photo FROM patients WHERE patient_id = %s", (patient_id,))
    patient_name = patient.get("username", "") if patient else ""
    patient_email = patient.get("email", "") if patient else ""
    patient_mobile = patient.get("mobile", "") if patient else ""
    patient_photo = patient_photo_path(patient.get("photo") if patient else "")

    app_type = "New Appointment"
    app_date = ""
    app_time = ""
    description = ""
    utr_id = ""
    upi_transaction_id = ""
    selected_payment_app = "Online Payment"
    message = ""
    message_type = ""

    if request.method == "POST" and "book_appointment" in request.form:
        p_name = request.form.get("patient_name", "").strip()
        p_email = request.form.get("patient_email", "").strip()
        p_mobile = request.form.get("patient_mobile", "").strip()
        app_type = request.form.get("appointment_type", "New Appointment")
        app_date = request.form.get("appointment_date", "")
        app_time = request.form.get("appointment_time", "")
        description = request.form.get("description", "").strip()
        payment_confirmed = request.form.get("payment_confirmed") == "Yes"
        selected_payment_app = request.form.get("payment_app", "Online Payment").strip() or "Online Payment"
        payment_method = _normalize_payment_method(selected_payment_app)
        utr_id = request.form.get("utr_id", "").strip()
        upi_transaction_id = request.form.get("upi_transaction_id", "").strip()
        payment_screenshot_file = request.files.get("payment_screenshot")

        patient_name = p_name or patient_name
        patient_email = p_email or patient_email
        patient_mobile = p_mobile or patient_mobile

        if app_type not in ["New Appointment", "Follow-up Appointment"]:
            app_type = "New Appointment"

        today_str = date.today().strftime("%Y-%m-%d")

        if not all([p_name, p_email, p_mobile, app_date, app_time]):
            message = "Please fill all required fields."
            message_type = "error"
        elif not re.match(r"[^@]+@[^@]+\.[^@]+", p_email):
            message = "Please enter a valid email address."
            message_type = "error"
        elif not payment_confirmed:
            message = "Please confirm that the appointment payment has been completed."
            message_type = "error"
        elif app_date < today_str:
            message = "Please select today or a future appointment date."
            message_type = "error"
        else:
            utr_ok, utr_result = validate_utr_id(utr_id)
            txn_ok, txn_result = validate_upi_transaction_id(upi_transaction_id)
            if not utr_ok:
                message = utr_result
                message_type = "error"
            elif not txn_ok:
                message = txn_result
                message_type = "error"
            else:
                normalized_utr = utr_result
                normalized_txn = txn_result
                utr_id = normalized_utr
                upi_transaction_id = normalized_txn

                # Block duplicate UTR / UPI Transaction IDs across non-cancelled bookings
                dup_txn = query_one(
                    """
                    SELECT appointment_id FROM appointments
                    WHERE (utr_id = %s OR upi_transaction_id = %s) AND status != 'Cancelled'
                    LIMIT 1
                    """,
                    (normalized_utr, normalized_txn),
                )
                if dup_txn:
                    message = "This UTR ID or UPI Transaction ID was already used for another booking. Please enter your new payment details."
                    message_type = "error"
                else:
                    img_ok, img_result = validate_and_hash_payment_screenshot(payment_screenshot_file)
                    if not img_ok:
                        message = img_result
                        message_type = "error"
                    else:
                        screenshot_hash = img_result
                        dup_img = query_one(
                            """
                            SELECT appointment_id FROM appointments
                            WHERE payment_screenshot_hash = %s AND status != 'Cancelled'
                            LIMIT 1
                            """,
                            (screenshot_hash,),
                        )
                        if dup_img:
                            message = "This payment screenshot was already used for another booking. Please upload a new payment receipt."
                            message_type = "error"
                        else:
                            # Check slot conflict
                            conflict = query_one(
                                "SELECT appointment_id FROM appointments WHERE doctor_id = %s AND appointment_date = %s AND appointment_time = %s AND status != 'Cancelled'",
                                (doctor_id, app_date, app_time)
                            )
                            if conflict:
                                message = "This time slot is already booked. Please choose another time."
                                message_type = "error"
                            else:
                                screenshot_path = save_upload_file(
                                    payment_screenshot_file,
                                    "payment_proofs",
                                    prefix=f"app_pay_{patient_id}",
                                    allowed_extensions=config.ALLOWED_IMAGE_EXTENSIONS,
                                )
                                if not screenshot_path:
                                    message = "Please upload a valid payment screenshot image (PNG, JPG, JPEG, or WEBP)."
                                    message_type = "error"
                                else:
                                    # Fee is always taken strictly from the doctor's database record.
                                    locked_fee = doctor["fee"]
                                    app_id = insert_id(
                                        """
                                        INSERT INTO appointments
                                        (patient_id, doctor_id, doctor_name, patient_name, patient_email,
                                         patient_mobile, appointment_type, appointment_date, appointment_time,
                                         description, payment_method, payment_amount, payment_status,
                                         utr_id, upi_transaction_id, payment_screenshot, payment_screenshot_hash,
                                         payment_verification_note, status)
                                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'Pending Verification', %s, %s, %s, %s, 'Awaiting receipt verification', 'Pending')
                                        """,
                                        (patient_id, doctor_id, doctor["doctor_name"], p_name, p_email,
                                         p_mobile, app_type, app_date, app_time, description, payment_method,
                                         locked_fee, normalized_utr, normalized_txn, screenshot_path, screenshot_hash)
                                    )

                                    if app_id:
                                        app_num = create_appointment_number(app_id, doctor_id)
                                        execute("UPDATE appointments SET appointment_number = %s WHERE appointment_id = %s", (app_num, app_id))

                                        # History entry
                                        hist_title = f"Appointment with Dr. {doctor['doctor_name']}"
                                        hist_details = f"{doctor['specialization']} | Appointment No. {app_num} | UTR: {normalized_utr} (Pending Verification)"
                                        hist_datetime = f"{app_date} {app_time}:00"
                                        execute(
                                            "INSERT INTO patient_history (patient_id, history_type, title, details, history_date) VALUES (%s, 'Doctor Appointment', %s, %s, %s)",
                                            (patient_id, hist_title, hist_details, hist_datetime)
                                        )

                                        session["appointment_success"] = (
                                            f"Appointment #{app_num} submitted. Payment Status: Pending Verification (UTR: {normalized_utr})."
                                        )
                                        return redirect("/profile#doctor-history")
                                    else:
                                        message = "Appointment could not be saved."
                                        message_type = "error"

    return render_template(
        "appointment-booking.html",
        doctor=doctor,
        doctorId=doctor_id,
        patientName=patient_name,
        patientEmail=patient_email,
        patientMobile=patient_mobile,
        patientPhoto=patient_photo,
        appointmentType=app_type,
        appointmentDate=app_date,
        appointmentTime=app_time,
        description=description,
        utrId=utr_id,
        upiTransactionId=upi_transaction_id,
        selectedPaymentApp=selected_payment_app,
        message=message,
        messageType=message_type,
        upiId=config.UPI_ID,
        upiMerchantName=config.UPI_MERCHANT_NAME
    )


@patient_bp.route("/cancel_appointment", methods=["POST"])
@patient_bp.route("/cancel_appointment.php", methods=["POST"])
@patient_required
def cancel_appointment():
    patient_id = session["patient_id"]
    app_id = int(request.form.get("appointment_id") or 0)

    if app_id <= 0:
        session["appointment_error"] = "Invalid appointment selected."
        return redirect("/profile#doctor-history")

    app_rec = query_one("SELECT status FROM appointments WHERE appointment_id = %s AND patient_id = %s LIMIT 1", (app_id, patient_id))
    if not app_rec:
        session["appointment_error"] = "Appointment not found."
        return redirect("/profile#doctor-history")

    curr_st = (app_rec.get("status") or "pending").lower()
    if curr_st in ["completed", "cancelled"]:
        session["appointment_error"] = "This appointment cannot be cancelled now."
        return redirect("/profile#doctor-history")

    execute("UPDATE appointments SET status = 'Cancelled' WHERE appointment_id = %s AND patient_id = %s", (app_id, patient_id))
    session["appointment_success"] = "Appointment cancelled successfully."
    return redirect("/profile#doctor-history")


@patient_bp.route("/submit_appointment_review", methods=["POST"])
@patient_bp.route("/submit_appointment_review.php", methods=["POST"])
@patient_required
def submit_appointment_review():
    patient_id = session["patient_id"]
    app_id = int(request.form.get("appointment_id") or 0)
    rating = int(request.form.get("rating") or 0)
    review_text = request.form.get("review", "").strip()

    if app_id < 1 or rating < 1 or rating > 5:
        session["appointment_error"] = "Please select a rating from 1 to 5."
        return redirect("/profile")

    app_rec = query_one(
        "SELECT doctor_id FROM appointments WHERE appointment_id = %s AND patient_id = %s AND LOWER(status) = 'completed' LIMIT 1",
        (app_id, patient_id)
    )
    if not app_rec:
        session["appointment_error"] = "Only your completed appointments can be reviewed."
        return redirect("/profile")

    doctor_id = app_rec["doctor_id"]
    execute(
        """
        INSERT INTO appointment_reviews (appointment_id, patient_id, doctor_id, rating, review)
        VALUES (%s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE rating = VALUES(rating), review = VALUES(review), created_at = CURRENT_TIMESTAMP
        """,
        (app_id, patient_id, doctor_id, rating, review_text)
    )

    # Recalculate doctor average
    avg_rec = query_one("SELECT AVG(rating) AS avg_rating FROM appointment_reviews WHERE doctor_id = %s", (doctor_id,))
    if avg_rec and avg_rec.get("avg_rating") is not None:
        real_avg = round(float(avg_rec["avg_rating"]), 1)
        execute("UPDATE doctors SET rating = %s WHERE doctor_id = %s", (real_avg, doctor_id))

    session["appointment_success"] = "Thank you. Your review and rating were saved."
    return redirect("/profile")


@patient_bp.route("/patient_online_consultation")
@patient_bp.route("/patient_online_consultation.php")
def patient_online_consultation():
    return render_template("patient_online_consultation.html")


# ------------------------------------------------------------
# 4. LAB TESTS, BOOKING & REPORTS
# ------------------------------------------------------------
@patient_bp.route("/lab-testing")
@patient_bp.route("/lab-testing.php")
@patient_required
def lab_testing():
    tests = query_all("SELECT test_id, test_name, test_type, description, test_icon, price FROM lab_test_catalog WHERE status = 'Available' ORDER BY test_type ASC, test_name ASC")
    regular_tests = [t for t in tests if (t.get("test_type") or "Regular") != "Specific"]
    specific_tests = [t for t in tests if (t.get("test_type") or "Regular") == "Specific"]

    return render_template(
        "lab-testing.html",
        regularTests=regular_tests,
        specificTests=specific_tests
    )


@patient_bp.route("/lab-booking", methods=["GET", "POST"])
@patient_bp.route("/lab-booking.php", methods=["GET", "POST"])
@patient_required
def lab_booking():
    """Book a lab test (ported from lab-booking.php)."""
    patient_id = session["patient_id"]
    is_custom = "custom" in request.args or request.form.get("test_type") == "Custom"
    test_name = (request.args.get("test") or request.form.get("test_name") or "").strip()
    test_type = (request.args.get("type") or request.form.get("test_type") or "Regular").strip()

    # Tests currently offered by lab assistants; the price comes from this catalog.
    catalog = query_all("SELECT test_name, test_type, price FROM lab_test_catalog WHERE status = 'Available'")
    test_fees = {t["test_name"]: float(t["price"]) for t in catalog}
    allowed_tests = list(test_fees)

    if is_custom:
        test_type = "Custom"
    else:
        if test_name not in allowed_tests:
            return redirect("/lab-testing")
        if test_type not in ("Regular", "Specific"):
            test_type = "Regular"

    patient = query_one("SELECT username, email, mobile FROM patients WHERE patient_id = %s LIMIT 1", (patient_id,))
    if not patient:
        return redirect("/home")

    patient_name = patient.get("username") or ""
    patient_email = patient.get("email") or ""
    patient_mobile = patient.get("mobile") or ""
    collection_type = "Home Collection"
    test_date = test_time = ""
    collection_address = address_city = address_state = address_pincode = ""
    payment_confirmed = False
    lab_fee = float(test_fees.get(test_name, 300))      # price is controlled by the lab catalog
    custom_test_name = test_name if is_custom else ""
    message = ""
    message_type = ""

    if request.method == "POST" and "book_lab_test" in request.form:
        form = request.form
        if is_custom:
            custom_test_name = form.get("custom_test_name", "").strip()
            test_name = custom_test_name
        patient_name = form.get("patient_name", "").strip()
        patient_email = form.get("patient_email", "").strip()
        patient_mobile = form.get("patient_mobile", "").strip()
        collection_type = form.get("collection_type", "Home Collection")
        test_date = form.get("test_date", "")
        test_time = form.get("test_time", "")
        collection_address = form.get("collection_address", "").strip()
        address_city = form.get("address_city", "").strip()
        address_state = form.get("address_state", "").strip()
        address_pincode = form.get("address_pincode", "").strip()
        payment_confirmed = form.get("payment_confirmed", "") == "Yes"

        if collection_type not in ("Home Collection", "Lab Visit"):
            collection_type = "Home Collection"

        if is_custom and not (2 <= len(custom_test_name) <= 150):
            message = "Please enter a valid test name (2 to 150 characters)."
            message_type = "error"

        # Address is required only for Home Collection.
        if collection_type == "Home Collection" and not all(
            [collection_address, address_city, address_state, address_pincode]
        ):
            message = "Please enter your complete home address for sample collection."
            message_type = "error"
        elif not payment_confirmed:
            message = "Please confirm that the lab test payment has been completed."
            message_type = "error"

        if message:
            pass  # keep the existing error message
        elif not all([patient_name, patient_email, patient_mobile, test_date, test_time]):
            message = "Please fill all required fields."
            message_type = "error"
        elif not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", patient_email):
            message = "Please enter a valid email address."
            message_type = "error"
        elif test_date < date.today().strftime("%Y-%m-%d"):
            message = "Please select today or a future test date."
            message_type = "error"
        else:
            # Prevent the same test slot from being booked twice.
            taken = query_one(
                "SELECT booking_id FROM lab_test_bookings WHERE test_name = %s AND test_date = %s AND test_time = %s LIMIT 1",
                (test_name, test_date, test_time),
            )
            if taken:
                message = "This test time is already booked. Please choose another time."
                message_type = "error"
            else:
                full_address = f"{collection_address}, {address_city}, {address_state} - {address_pincode}"
                if collection_type == "Lab Visit":
                    full_address = "Laboratory Visit"

                # Assign to the active lab assistant with the fewest open bookings (NULL if none).
                assistant = query_one(
                    """
                    SELECT la.lab_assistant_id
                    FROM lab_assistants la
                    LEFT JOIN (
                        SELECT lab_assistant_id, COUNT(*) AS open_bookings
                        FROM lab_test_bookings
                        WHERE status NOT IN ('Delivered', 'Cancelled') AND lab_assistant_id IS NOT NULL
                        GROUP BY lab_assistant_id
                    ) lb ON lb.lab_assistant_id = la.lab_assistant_id
                    WHERE la.status = 'Active'
                    ORDER BY COALESCE(lb.open_bookings, 0) ASC, la.lab_assistant_id ASC
                    LIMIT 1
                    """
                )
                assistant_id = assistant["lab_assistant_id"] if assistant else None

                try:
                    booking_id = insert_id(
                        """
                        INSERT INTO lab_test_bookings
                        (patient_id, lab_assistant_id, patient_name, patient_mobile, test_name,
                         collection_type, collection_address, test_date, test_time,
                         payment_method, payment_amount, payment_status, status)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'Online Payment', %s, 'Paid', 'Pending')
                        """,
                        (patient_id, assistant_id, patient_name, patient_mobile, test_name,
                         collection_type, full_address, test_date, test_time, lab_fee),
                    )
                except Exception:
                    booking_id = None

                if booking_id:
                    booking_num = create_lab_booking_number(booking_id)
                    execute("UPDATE lab_test_bookings SET booking_number = %s WHERE booking_id = %s",
                            (booking_num, booking_id))
                    execute(
                        "INSERT INTO patient_history (patient_id, history_type, title, details, history_date) "
                        "VALUES (%s, 'Lab Testing', %s, %s, %s)",
                        (patient_id, test_name,
                         f"{collection_type} | Booking No. {booking_num} | Paid \u20b9{lab_fee:,.2f}",
                         f"{test_date} {test_time}:00"),
                    )
                    session["lab_booking_success"] = f"Lab test booked successfully. Booking No.: {booking_num}"
                    return redirect("/profile#lab-history")

                message = "Lab test could not be booked. Please try again."
                message_type = "error"

    return render_template(
        "lab-booking.html",
        catalog=catalog, allowedTests=allowed_tests,
        testName=test_name, testType=test_type, isCustomTest=is_custom,
        patientName=patient_name, patientEmail=patient_email, patientMobile=patient_mobile,
        collectionType=collection_type, testDate=test_date, testTime=test_time,
        collectionAddress=collection_address, addressCity=address_city,
        addressState=address_state, addressPincode=address_pincode,
        paymentConfirmed=payment_confirmed, labFee=lab_fee, customTestName=custom_test_name,
        message=message, messageType=message_type,
    )


@patient_bp.route("/patient_lab_report")
@patient_bp.route("/patient_lab_report.php")
@patient_required
def patient_lab_report():
    patient_id = session["patient_id"]
    booking_id = int(request.args.get("booking") or 0)

    report = query_one(
        """
        SELECT b.booking_number, b.test_name, b.patient_name, r.report_type_name,
               r.report_title, r.report_notes, r.report_file
        FROM lab_test_bookings b
        INNER JOIN lab_test_reports r ON r.booking_id = b.booking_id
        WHERE b.booking_id = %s AND b.patient_id = %s
        LIMIT 1
        """,
        (booking_id, patient_id)
    )

    if not report or not report.get("report_file"):
        abort(404, description="Laboratory report not found.")

    rel_path = report["report_file"].replace("\\", "/").lstrip("/")
    abs_path = os.path.join(config.BASE_DIR, rel_path)

    if not os.path.isfile(abs_path):
        abort(404, description="Report file not found on disk.")

    return send_file(abs_path, as_attachment=False)


# ------------------------------------------------------------
# 5. MEDICINE STORE, CART, CHECKOUT & ORDERS
# ------------------------------------------------------------
@patient_bp.route("/medicine-store", methods=["GET", "POST"])
@patient_bp.route("/medicine-store.php", methods=["GET", "POST"])
@patient_required
def medicine_store():
    patient_id = session["patient_id"]
    search = request.args.get("search", "").strip()
    message = ""
    error = ""

    # Prescription Upload
    if request.method == "POST" and "upload_prescription" in request.form:
        file = request.files.get("prescription_file")
        if not file or not file.filename:
            error = "Please select a prescription file."
        else:
            rel_path = save_upload_file(
                file, "prescriptions", prefix=f"prescription_{patient_id}",
                allowed_extensions=config.ALLOWED_DOC_EXTENSIONS
            )
            if rel_path:
                execute("INSERT INTO medicine_prescriptions (patient_id, file_path) VALUES (%s, %s)", (patient_id, rel_path))
                message = "Prescription uploaded successfully."
            else:
                error = "Prescription upload failed. Allowed types: JPG, PNG, PDF up to 5 MB."

    sql = "SELECT medicine_id, medicine_name, category, company_name, medicine_image, price, stock_quantity, status FROM medicine_add WHERE status = 'Available'"
    params = []
    if search:
        sql += " AND (medicine_name LIKE %s OR category LIKE %s OR company_name LIKE %s)"
        like = f"%{search}%"
        params.extend([like, like, like])
    sql += " ORDER BY medicine_name ASC"

    medicines = query_all(sql, params)
    for m in medicines:
        m["image_path"] = medicine_image_path(m.get("medicine_image"))

    return render_template(
        "medicine-store.html",
        medicines=medicines,
        search=search,
        message=message,
        error=error
    )


@patient_bp.route("/medicine-details")
@patient_bp.route("/medicine-details.php")
@patient_required
def medicine_details():
    med_id = int(request.args.get("id") or 0)
    medicine = query_one(
        "SELECT medicine_id, store_owner_id, medicine_name, category, company_name, medicine_image, price, stock_quantity, status FROM medicine_add WHERE medicine_id = %s LIMIT 1",
        (med_id,)
    )
    if not medicine:
        return redirect("/medicine-store")

    medicine["image_path"] = medicine_image_path(medicine.get("medicine_image"))
    return render_template("medicine-details.html", medicine=medicine)


@patient_bp.route("/medicine-cart", methods=["GET", "POST"])
@patient_bp.route("/medicine-cart.php", methods=["GET", "POST"])
@patient_required
def medicine_cart():
    if "medicine_cart" not in session:
        session["medicine_cart"] = {}

    cart = session["medicine_cart"]

    if request.method == "POST":
        if "remove_id" in request.form:
            rem_id = str(request.form.get("remove_id"))
            cart.pop(rem_id, None)
            session["medicine_cart"] = cart
            session.modified = True
            return redirect("/medicine-cart")

        if "add_to_cart" in request.form or "buy_now" in request.form:
            med_id = int(request.form.get("medicine_id") or 0)
            qty = max(1, int(request.form.get("quantity") or 1))

            med = query_one("SELECT medicine_id, stock_quantity, status FROM medicine_add WHERE medicine_id = %s LIMIT 1", (med_id,))
            if med and med.get("status") == "Available" and med.get("stock_quantity", 0) > 0:
                current_qty = cart.get(str(med_id), 0)
                new_qty = min(current_qty + qty, med["stock_quantity"])
                cart[str(med_id)] = new_qty
                session["medicine_cart"] = cart
                session.modified = True

            if "buy_now" in request.form:
                return redirect("/medicine-checkout")
            return redirect("/medicine-cart")

    # Fetch cart items
    items = []
    total = 0.0
    if cart:
        ids = [int(k) for k in cart.keys() if cart[k] > 0]
        if ids:
            placeholders = ",".join(["%s"] * len(ids))
            rows = query_all(
                f"SELECT medicine_id, store_owner_id, medicine_name, category, price, stock_quantity FROM medicine_add WHERE medicine_id IN ({placeholders})",
                tuple(ids)
            )
            for r in rows:
                mid = str(r["medicine_id"])
                q = min(int(cart.get(mid, 1)), int(r["stock_quantity"]))
                r["qty"] = q
                r["line_total"] = q * float(r["price"])
                items.append(r)
                total += r["line_total"]

    return render_template("medicine-cart.html", items=items, total=total)


@patient_bp.route("/medicine-checkout", methods=["GET", "POST"])
@patient_bp.route("/medicine-checkout.php", methods=["GET", "POST"])
@patient_required
def medicine_checkout():
    patient_id = session["patient_id"]
    cart = session.get("medicine_cart", {})

    if not cart:
        return redirect("/medicine-store")

    # Get items & calculate total
    items = []
    total = 0.0
    store_owner_id = None
    ids = [int(k) for k in cart.keys() if cart[k] > 0]

    if ids:
        placeholders = ",".join(["%s"] * len(ids))
        rows = query_all(
            f"SELECT medicine_id, store_owner_id, medicine_name, price, stock_quantity, status FROM medicine_add WHERE medicine_id IN ({placeholders})",
            tuple(ids)
        )
        for med in rows:
            if med.get("status") != "Available" or med.get("stock_quantity", 0) <= 0:
                continue
            mid = str(med["medicine_id"])
            q = min(int(cart.get(mid, 1)), int(med["stock_quantity"]))
            if q <= 0:
                continue
            med["qty"] = q
            med["line_total"] = q * float(med["price"])
            items.append(med)
            total += med["line_total"]
            if not store_owner_id:
                store_owner_id = med["store_owner_id"]

    patient = query_one("SELECT username, email, mobile FROM patients WHERE patient_id = %s LIMIT 1", (patient_id,))
    error = ""

    if "medicine_checkout_token" not in session:
        session["medicine_checkout_token"] = os.urandom(16).hex()
    checkout_token = session["medicine_checkout_token"]

    if request.method == "POST":
        address = request.form.get("address", "").strip()
        city = request.form.get("city", "").strip()
        state_name = request.form.get("state", "").strip()
        pin = request.form.get("pin", "").strip()
        confirm_payment = "payment_confirmed" in request.form
        posted_token = request.form.get("checkout_token", "")
        payment_method = _normalize_payment_method(request.form.get("payment_app"))

        if posted_token != session.get("medicine_checkout_token"):
            error = "This checkout request was already processed. Please review your cart."
        elif not all([address, city, state_name, pin, confirm_payment]):
            error = "Please complete the delivery address and payment confirmation."
        elif not items or not store_owner_id:
            error = "Your cart has no available medicines."
        else:
            db_conn = get_db()
            try:
                db_conn.begin()
                with db_conn.cursor() as cur:
                    # Lock and verify stock
                    for med in items:
                        cur.execute("SELECT stock_quantity, status FROM medicine_add WHERE medicine_id = %s FOR UPDATE", (med["medicine_id"],))
                        stock_row = cur.fetchone()
                        if not stock_row or stock_row["status"] != "Available" or stock_row["stock_quantity"] < med["qty"]:
                            raise Exception("Medicine stock changed. Please review your cart.")

                    p_name = patient.get("username", "Patient") if patient else "Patient"
                    mobile = patient.get("mobile", "") if patient else ""
                    order_num = create_order_number()
                    full_address = f"{address}, {city}, {state_name} - {pin}"

                    cur.execute(
                        """
                        INSERT INTO medicine_orders
                        (order_number, store_owner_id, patient_id, patient_name, patient_mobile,
                         total_amount, payment_status, order_status, delivery_address, payment_method)
                        VALUES (%s, %s, %s, %s, %s, %s, 'Paid', 'Pending', %s, %s)
                        """,
                        (order_num, store_owner_id, patient_id, p_name, mobile, total, full_address, payment_method)
                    )
                    order_id = cur.lastrowid

                    for med in items:
                        cur.execute(
                            """
                            INSERT INTO medicine_order_items
                            (order_id, medicine_id, medicine_name, quantity, price, line_total)
                            VALUES (%s, %s, %s, %s, %s, %s)
                            """,
                            (order_id, med["medicine_id"], med["medicine_name"], med["qty"], med["price"], med["line_total"])
                        )
                        cur.execute(
                            "UPDATE medicine_add SET stock_quantity = stock_quantity - %s WHERE medicine_id = %s",
                            (med["qty"], med["medicine_id"])
                        )

                    hist_title = f"Medicine Order #{order_num}"
                    hist_details = f"Total Amount: ₹{format_currency(total)} | Payment: Paid ({payment_method})"
                    cur.execute(
                        "INSERT INTO patient_history (patient_id, history_type, title, details) VALUES (%s, 'Medicine Order', %s, %s)",
                        (patient_id, hist_title, hist_details)
                    )

                db_conn.commit()
                session.pop("medicine_checkout_token", None)
                session["medicine_cart"] = {}
                session["medicine_last_order"] = order_num
                session.modified = True
                return redirect("/profile#medicine-history")
            except Exception as e:
                db_conn.rollback()
                error = str(e)

    return render_template(
        "medicine-checkout.html",
        items=items,
        total=total,
        patient=patient,
        error=error,
        checkoutToken=checkout_token,
        upiId=config.UPI_ID,
        upiMerchantName=config.UPI_MERCHANT_NAME
    )


# ------------------------------------------------------------
# 6. MEDICINE REMINDERS
# ------------------------------------------------------------
@patient_bp.route("/medicine-reminders")
@patient_bp.route("/medicine-reminders.php")
@patient_required
def medicine_reminders():
    patient_id = session["patient_id"]
    patient = query_one("SELECT username, photo FROM patients WHERE patient_id = %s LIMIT 1", (patient_id,))
    patient_name = patient.get("username", "Patient") if patient else "Patient"
    patient_photo = patient_photo_path(patient.get("photo") if patient else "")

    rows = query_all(
        """
        SELECT reminder_id, medicine_name, quantity_ml, reminder_time, reminder_days, is_active, created_at
        FROM medicine_reminders
        WHERE patient_id = %s
        ORDER BY is_active DESC, reminder_time ASC, reminder_id DESC
        """,
        (patient_id,)
    )
    reminders = [_serialize_reminder(r) for r in rows]
    active_count = sum(1 for r in reminders if r["is_active"])

    message = session.pop("reminder_success", "")
    error = session.pop("reminder_error", "")
    ask_notification_permission = bool(session.pop("ask_notification_permission", False))

    return render_template(
        "medicine-reminders.html",
        patientName=patient_name,
        patientPhoto=patient_photo,
        reminders=reminders,
        activeCount=active_count,
        allDays=ALLOWED_REMINDER_DAYS,
        message=message,
        error=error,
        askNotificationPermission=ask_notification_permission
    )


@patient_bp.route("/medicine-reminders/add", methods=["POST"])
@patient_required
def add_medicine_reminder():
    patient_id = session["patient_id"]
    medicine_name = request.form.get("medicine_name", "").strip()
    quantity_ml = request.form.get("quantity_ml", "").strip()
    reminder_time = request.form.get("reminder_time", "").strip()
    selected_days = [d for d in request.form.getlist("reminder_days") if d in ALLOWED_REMINDER_DAYS]

    if not medicine_name or not quantity_ml or not reminder_time:
        session["reminder_error"] = "Please enter medicine name, quantity / ml, and reminder time."
        return redirect("/medicine-reminders")

    if not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", reminder_time):
        session["reminder_error"] = "Please enter a valid reminder time (HH:MM)."
        return redirect("/medicine-reminders")

    if not selected_days:
        session["reminder_error"] = "Please select at least one day for the reminder."
        return redirect("/medicine-reminders")

    days_str = ", ".join(selected_days)
    insert_id(
        """
        INSERT INTO medicine_reminders (patient_id, medicine_name, quantity_ml, reminder_time, reminder_days, is_active)
        VALUES (%s, %s, %s, %s, %s, 1)
        """,
        (patient_id, medicine_name[:150], quantity_ml[:80], f"{reminder_time}:00", days_str)
    )
    session["reminder_success"] = f"Reminder added for {medicine_name} ({quantity_ml}) at {reminder_time}."
    session["ask_notification_permission"] = True
    return redirect("/medicine-reminders")


@patient_bp.route("/medicine-reminders/toggle", methods=["POST"])
@patient_required
def toggle_medicine_reminder():
    patient_id = session["patient_id"]
    reminder_id = int(request.form.get("reminder_id") or 0)
    row = query_one(
        "SELECT reminder_id, is_active FROM medicine_reminders WHERE reminder_id = %s AND patient_id = %s LIMIT 1",
        (reminder_id, patient_id)
    )
    if not row:
        session["reminder_error"] = "Reminder not found."
        return redirect("/medicine-reminders")

    new_state = 0 if row.get("is_active") else 1
    execute(
        "UPDATE medicine_reminders SET is_active = %s WHERE reminder_id = %s AND patient_id = %s",
        (new_state, reminder_id, patient_id)
    )
    session["reminder_success"] = "Reminder activated." if new_state else "Reminder paused."
    return redirect("/medicine-reminders")


@patient_bp.route("/medicine-reminders/delete", methods=["POST"])
@patient_required
def delete_medicine_reminder():
    patient_id = session["patient_id"]
    reminder_id = int(request.form.get("reminder_id") or 0)
    deleted = execute(
        "DELETE FROM medicine_reminders WHERE reminder_id = %s AND patient_id = %s",
        (reminder_id, patient_id)
    )
    if deleted:
        session["reminder_success"] = "Medicine reminder removed."
    else:
        session["reminder_error"] = "Reminder not found."
    return redirect("/medicine-reminders")


@patient_bp.route("/api/patient/medicine-reminders")
@patient_required
def api_patient_medicine_reminders():
    patient_id = session["patient_id"]
    rows = query_all(
        """
        SELECT reminder_id, medicine_name, quantity_ml, reminder_time, reminder_days, is_active
        FROM medicine_reminders
        WHERE patient_id = %s AND is_active = 1
        ORDER BY reminder_time ASC
        """,
        (patient_id,)
    )
    return jsonify({"success": True, "reminders": [_serialize_reminder(r) for r in rows]})


@patient_bp.route("/medicine-order-history")
@patient_bp.route("/medicine-order-history.php")
@patient_required
def medicine_order_history():
    patient_id = session["patient_id"]
    patient_name = session.get("patient_username", "Patient")

    sql = """
    SELECT o.order_id, o.order_number, o.total_amount, o.payment_status, o.order_status, o.order_date,
           b.bill_file, b.uploaded_at
    FROM medicine_orders o
    LEFT JOIN medicine_order_bills b ON b.order_id = o.order_id
    WHERE o.patient_id = %s
    ORDER BY o.order_date DESC, o.order_id DESC
    """
    orders = query_all(sql, (patient_id,))
    for o in orders:
        o["status_class"] = status_class(o.get("order_status"))

    return render_template("medicine-order-history.html", orders=orders, patientName=patient_name)
