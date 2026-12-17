import os
from datetime import datetime, date
from flask import Blueprint, request, redirect, url_for, session, render_template
from db import query_one, query_all, execute
from security import hash_password
from session_helpers import doctor_required
from utils import (
    doctor_photo_path, format_currency, format_date, format_datetime,
    status_class, save_upload_file
)
import config

doctor_bp = Blueprint("doctor", __name__)


# ------------------------------------------------------------
# 1. PUBLIC DOCTOR PROFILE (Accessible to anyone/patients)
# ------------------------------------------------------------
@doctor_bp.route("/doctor")
@doctor_bp.route("/doctor.php")
def public_doctor_profile():
    doctor_id = int(request.args.get("doctor_id") or 0)
    if doctor_id < 1:
        return redirect("/home#doctors")

    sql = """
    SELECT d.doctor_id, d.doctor_name, d.specialization, d.qualification,
           d.experience_years, d.rating, d.fee, d.languages, d.short_info,
           d.full_info, d.clinic_address, d.photo, d.availability_status,
           COUNT(ar.review_id) AS review_count,
           COALESCE(AVG(ar.rating), d.rating) AS real_rating
    FROM doctors d
    LEFT JOIN appointment_reviews ar ON ar.doctor_id = d.doctor_id
    WHERE d.doctor_id = %s
    GROUP BY d.doctor_id, d.doctor_name, d.specialization, d.qualification,
             d.experience_years, d.rating, d.fee, d.languages, d.short_info,
             d.full_info, d.clinic_address, d.photo, d.availability_status
    LIMIT 1
    """
    doctor = query_one(sql, (doctor_id,))
    if not doctor:
        return redirect("/home#doctors")

    reviews_sql = """
    SELECT ar.rating, ar.review, ar.created_at, a.patient_name
    FROM appointment_reviews ar
    INNER JOIN appointments a ON a.appointment_id = ar.appointment_id
    WHERE ar.doctor_id = %s
    ORDER BY ar.created_at DESC, ar.review_id DESC
    """
    reviews = query_all(reviews_sql, (doctor_id,))
    real_rating = f"{float(doctor.get('real_rating', 4.5)):.1f}"
    review_count = int(doctor.get("review_count", 0))
    photo = doctor_photo_path(doctor.get("photo"))

    return render_template(
        "doctor.html",
        doctor=doctor,
        reviews=reviews,
        realRating=real_rating,
        reviewCount=review_count,
        photo=photo,
        doctorId=doctor_id
    )


# ------------------------------------------------------------
# 2. DOCTOR DASHBOARD
# ------------------------------------------------------------
@doctor_bp.route("/doctor_dashboard")
@doctor_bp.route("/doctor_dashboard.php")
@doctor_required
def dashboard():
    doctor_id = session["staff_id"]

    doctor = query_one(
        """
        SELECT doctor_name, email, specialization, qualification, experience_years,
               rating, fee, languages, short_info, clinic_address, photo,
               availability_status, availability_reason
        FROM doctors WHERE doctor_id = %s LIMIT 1
        """,
        (doctor_id,)
    ) or {}

    doctor_name = doctor.get("doctor_name", "Doctor")
    specialization = doctor.get("specialization", "Medical Specialist")
    qualification = doctor.get("qualification", "Medical Professional")
    fee = doctor.get("fee", "0.00")
    experience = doctor.get("experience_years", 0)
    clinic_address = doctor.get("clinic_address", "Clinic address not available")
    doctor_photo = doctor_photo_path(doctor.get("photo"))
    availability_status = doctor.get("availability_status", "Available")
    availability_reason = doctor.get("availability_reason", "")

    # Reviews and rating
    rating_row = query_one(
        "SELECT COALESCE(AVG(rating),0) AS avg_rating, COUNT(*) AS total_reviews FROM appointment_reviews WHERE doctor_id = %s",
        (doctor_id,)
    ) or {}
    review_count = int(rating_row.get("total_reviews", 0))
    rating = f"{float(rating_row.get('avg_rating', 0)):.1f}" if review_count > 0 else str(doctor.get("rating", "4.5"))

    # Counts
    total_appointments = query_one("SELECT COUNT(*) AS total FROM appointments WHERE doctor_id = %s", (doctor_id,))["total"]
    today_appointments = query_one("SELECT COUNT(*) AS total FROM appointments WHERE doctor_id = %s AND appointment_date = CURDATE()", (doctor_id,))["total"]
    pending_appointments = query_one("SELECT COUNT(*) AS total FROM appointments WHERE doctor_id = %s AND status = 'Pending'", (doctor_id,))["total"]
    completed_appointments = query_one("SELECT COUNT(*) AS total FROM appointments WHERE doctor_id = %s AND status = 'Completed'", (doctor_id,))["total"]
    patient_count = query_one("SELECT COUNT(DISTINCT patient_id) AS total FROM appointments WHERE doctor_id = %s", (doctor_id,))["total"]

    # Recent patients
    patients = query_all(
        """
        SELECT a.patient_id, MAX(a.appointment_date) AS last_visit,
               SUBSTRING_INDEX(GROUP_CONCAT(a.patient_name ORDER BY a.appointment_date DESC, a.appointment_id DESC SEPARATOR '||'), '||', 1) AS patient_name,
               SUBSTRING_INDEX(GROUP_CONCAT(a.patient_email ORDER BY a.appointment_date DESC, a.appointment_id DESC SEPARATOR '||'), '||', 1) AS patient_email,
               SUBSTRING_INDEX(GROUP_CONCAT(a.patient_mobile ORDER BY a.appointment_date DESC, a.appointment_id DESC SEPARATOR '||'), '||', 1) AS patient_mobile
        FROM appointments a
        WHERE a.doctor_id = %s
        GROUP BY a.patient_id
        ORDER BY last_visit DESC
        LIMIT 5
        """,
        (doctor_id,)
    )

    # Upcoming/recent appointments
    appointments = query_all(
        """
        SELECT appointment_id, appointment_number, patient_name, patient_mobile,
               appointment_date, appointment_time, appointment_type,
               payment_amount, payment_status, status
        FROM appointments
        WHERE doctor_id = %s
        ORDER BY appointment_date DESC, appointment_time DESC
        LIMIT 4
        """,
        (doctor_id,)
    )

    return render_template(
        "doctor_dashboard.html",
        doctor=doctor,
        doctorName=doctor_name,
        doctorEmail=doctor.get("email", ""),
        specialization=specialization,
        qualification=qualification,
        rating=rating,
        averageReviewRating=rating,
        doctorReviewCount=review_count,
        reviewCount=review_count,
        fee=fee,
        experience=experience,
        clinicAddress=clinic_address,
        doctorPhoto=doctor_photo,
        availabilityStatus=availability_status,
        availabilityReason=availability_reason,
        totalAppointments=total_appointments,
        todayAppointments=today_appointments,
        pendingAppointments=pending_appointments,
        completedAppointments=completed_appointments,
        patientCount=patient_count,
        patients=patients,
        appointments=appointments
    )


# ------------------------------------------------------------
# 3. DOCTOR APPOINTMENTS & ACTIONS
# ------------------------------------------------------------
@doctor_bp.route("/doctor_appointments")
@doctor_bp.route("/doctor_appointments.php")
@doctor_required
def appointments():
    doctor_id = session["staff_id"]
    doctor = query_one("SELECT doctor_name, photo FROM doctors WHERE doctor_id = %s LIMIT 1", (doctor_id,)) or {}
    doctor_name = doctor.get("doctor_name", "Doctor")
    doctor_photo = doctor_photo_path(doctor.get("photo"))

    message = session.pop("doctor_appointment_message", "")
    message_type = session.pop("doctor_appointment_message_type", "")

    sql = """
    SELECT appointment_id, appointment_number, patient_name, patient_email, patient_mobile,
           appointment_type, appointment_date, appointment_time, payment_amount,
           payment_status, payment_method, utr_id, upi_transaction_id, payment_screenshot,
           status, description
    FROM appointments
    WHERE doctor_id = %s
    ORDER BY appointment_date DESC, appointment_time DESC, appointment_id DESC
    """
    appointments_list = query_all(sql, (doctor_id,))
    for app in appointments_list:
        app["status_class"] = status_class(app.get("status"))

    return render_template(
        "doctor_appointments.html",
        appointments=appointments_list,
        doctorName=doctor_name,
        doctorPhoto=doctor_photo,
        message=message,
        messageType=message_type
    )


@doctor_bp.route("/doctor_appointment_action", methods=["POST"])
@doctor_bp.route("/doctor_appointment_action.php", methods=["POST"])
@doctor_required
def appointment_action():
    doctor_id = session["staff_id"]
    app_id = int(request.form.get("appointment_id") or 0)
    action = request.form.get("action", "").lower().strip()

    if app_id <= 0 or action not in ["accept", "cancel", "complete", "reschedule", "verify_payment", "reject_payment"]:
        session["doctor_appointment_message"] = "Invalid appointment action."
        session["doctor_appointment_message_type"] = "error"
        return redirect("/doctor_appointments")

    app_rec = query_one("SELECT status FROM appointments WHERE appointment_id = %s AND doctor_id = %s LIMIT 1", (app_id, doctor_id))
    if not app_rec:
        session["doctor_appointment_message"] = "Appointment not found."
        session["doctor_appointment_message_type"] = "error"
        return redirect("/doctor_appointments")

    current_st = (app_rec.get("status") or "pending").lower()

    if action == "verify_payment":
        execute(
            "UPDATE appointments SET payment_status = 'Paid', payment_verification_note = 'Payment verified by doctor' WHERE appointment_id = %s AND doctor_id = %s",
            (app_id, doctor_id)
        )
        msg, typ = "Payment verified and marked as Paid.", "success"
    elif action == "reject_payment":
        execute(
            "UPDATE appointments SET payment_status = 'Rejected', status = 'Cancelled', payment_verification_note = 'Rejected: Invalid or unmatched payment proof' WHERE appointment_id = %s AND doctor_id = %s",
            (app_id, doctor_id)
        )
        msg, typ = "Invalid payment rejected and appointment cancelled.", "error"
    elif action == "reschedule":
        new_date = request.form.get("new_date", "").strip()
        new_time = request.form.get("new_time", "").strip()
        today_str = date.today().strftime("%Y-%m-%d")

        if not new_date or not new_time:
            msg, typ = "Please select a new date and time.", "error"
        elif new_date < today_str:
            msg, typ = "The new appointment date cannot be in the past.", "error"
        elif current_st in ["completed", "cancelled"]:
            msg, typ = "This appointment cannot be rescheduled.", "error"
        else:
            busy = query_one(
                "SELECT appointment_id FROM appointments WHERE doctor_id = %s AND appointment_date = %s AND appointment_time = %s AND appointment_id != %s AND status NOT IN ('Cancelled', 'Completed') LIMIT 1",
                (doctor_id, new_date, new_time, app_id)
            )
            if busy:
                msg, typ = "That new date and time is already booked.", "error"
            else:
                execute(
                    "UPDATE appointments SET appointment_date = %s, appointment_time = %s, status = 'Rescheduled' WHERE appointment_id = %s AND doctor_id = %s",
                    (new_date, new_time, app_id, doctor_id)
                )
                msg, typ = "Appointment rescheduled successfully.", "success"
    else:
        status_map = {"accept": "Accepted", "cancel": "Cancelled", "complete": "Completed"}
        new_status = status_map[action]
        allowed = False
        if action == "accept":
            allowed = current_st in ["pending", "rescheduled"]
        elif action == "complete":
            allowed = current_st in ["accepted", "rescheduled"]
        elif action == "cancel":
            allowed = current_st not in ["completed", "cancelled"]

        if not allowed:
            msg, typ = f"This appointment cannot be marked as {new_status}.", "error"
        else:
            execute("UPDATE appointments SET status = %s WHERE appointment_id = %s AND doctor_id = %s", (new_status, app_id, doctor_id))
            msg, typ = f"Appointment marked as {new_status}.", "success"

    session["doctor_appointment_message"] = msg
    session["doctor_appointment_message_type"] = typ
    return redirect("/doctor_appointments")


# ------------------------------------------------------------
# 4. AVAILABILITY & LEAVE
# ------------------------------------------------------------
@doctor_bp.route("/doctor_availability", methods=["GET", "POST"])
@doctor_bp.route("/doctor_availability.php", methods=["GET", "POST"])
@doctor_required
def availability():
    doctor_id = session["staff_id"]
    message = ""
    message_type = ""

    if request.method == "POST":
        action = request.form.get("action", "")
        if action == "status":
            avail = request.form.get("availability_status", "Available")
            reason = request.form.get("availability_reason", "").strip()
            if avail not in ["Available", "Not Available"]:
                avail = "Available"
            execute(
                "UPDATE doctors SET availability_status = %s, availability_reason = %s WHERE doctor_id = %s",
                (avail, reason, doctor_id)
            )
            message = "Your availability status was updated."
            message_type = "success"

        elif action == "leave":
            leave_title = request.form.get("leave_title", "Medical Leave").strip()
            start_date = request.form.get("start_date", "")
            end_date = request.form.get("end_date", "")
            reason = request.form.get("leave_reason", "").strip()
            application = request.form.get("leave_application", "").strip()

            if not all([start_date, end_date, reason, application]):
                message = "Please complete all leave application fields."
                message_type = "error"
            elif end_date < start_date:
                message = "End date cannot be before start date."
                message_type = "error"
            else:
                dup = query_one(
                    """
                    SELECT leave_id FROM doctor_leave_requests
                    WHERE doctor_id = %s AND leave_title = %s AND start_date = %s AND end_date = %s AND short_reason = %s
                    LIMIT 1
                    """,
                    (doctor_id, leave_title, start_date, end_date, reason)
                )
                if dup:
                    message = "This leave application has already been submitted."
                    message_type = "error"
                else:
                    execute(
                        """
                        INSERT INTO doctor_leave_requests
                        (doctor_id, leave_title, start_date, end_date, short_reason, leave_application, status)
                        VALUES (%s, %s, %s, %s, %s, %s, 'Pending')
                        """,
                        (doctor_id, leave_title, start_date, end_date, reason, application)
                    )
                    message = "Leave application submitted for admin review."
                    message_type = "success"

    doctor = query_one("SELECT availability_status, availability_reason, doctor_name, photo FROM doctors WHERE doctor_id = %s LIMIT 1", (doctor_id,)) or {}
    leaves = query_all("SELECT * FROM doctor_leave_requests WHERE doctor_id = %s ORDER BY created_at DESC", (doctor_id,))

    return render_template(
        "doctor_availability.html",
        doctor=doctor,
        doctorName=doctor.get("doctor_name", "Doctor"),
        doctorPhoto=doctor_photo_path(doctor.get("photo")),
        availabilityStatus=doctor.get("availability_status", "Available"),
        availabilityReason=doctor.get("availability_reason", ""),
        leaves=leaves,
        requests=leaves,
        message=message,
        messageType=message_type
    )


# ------------------------------------------------------------
# 5. DOCTOR PROFILE, UPDATE PROFILE & REVIEWS
# ------------------------------------------------------------
@doctor_bp.route("/doctor_profile")
@doctor_bp.route("/doctor_profile.php")
@doctor_required
def profile():
    doctor_id = session["staff_id"]
    doctor = query_one("SELECT * FROM doctors WHERE doctor_id = %s LIMIT 1", (doctor_id,))
    if not doctor:
        return redirect("/logout")

    rating_row = query_one("SELECT COALESCE(AVG(rating),0) AS avg_rating, COUNT(*) AS total_reviews FROM appointment_reviews WHERE doctor_id = %s", (doctor_id,)) or {}
    review_count = int(rating_row.get("total_reviews", 0))
    rating = f"{float(rating_row.get('avg_rating', 0)):.1f}" if review_count > 0 else str(doctor.get("rating", "4.5"))
    photo = doctor_photo_path(doctor.get("photo"))

    message = session.pop("doctor_profile_message", "")
    message_type = session.pop("doctor_profile_message_type", "")

    return render_template(
        "doctor_profile.html",
        doctor=doctor,
        doctorName=doctor.get("doctor_name", "Doctor"),
        email=doctor.get("email", ""),
        specialization=doctor.get("specialization", ""),
        qualification=doctor.get("qualification", ""),
        experience=doctor.get("experience_years", 0),
        rating=rating,
        reviewCount=review_count,
        fee=doctor.get("fee", "0.00"),
        languages=doctor.get("languages", ""),
        shortInfo=doctor.get("short_info", ""),
        fullInfo=doctor.get("full_info", ""),
        clinicAddress=doctor.get("clinic_address", ""),
        photo=photo,
        doctorPhoto=photo,
        doctorId=doctor_id,
        status=doctor.get("status") or "Active",
        createdAt=doctor.get("created_at"),
        message=message,
        messageType=message_type
    )


@doctor_bp.route("/doctor_update_profile", methods=["GET", "POST"])
@doctor_bp.route("/doctor_update_profile.php", methods=["GET", "POST"])
@doctor_required
def update_profile():
    doctor_id = session["staff_id"]
    current_doctor = query_one("SELECT * FROM doctors WHERE doctor_id = %s LIMIT 1", (doctor_id,)) or {}

    message = ""
    message_type = ""

    if request.method == "POST" and "update_profile" in request.form:
        d_name = request.form.get("doctor_name", "").strip()
        email = request.form.get("email", "").strip()
        spec = request.form.get("specialization", "").strip()
        qual = request.form.get("qualification", "").strip()
        exp = int(request.form.get("experience_years") or 0)
        fee = float(request.form.get("fee") or 0)
        langs = request.form.get("languages", "").strip()
        short_info = request.form.get("short_info", "").strip()
        full_info = request.form.get("full_info", "").strip()
        clinic = request.form.get("clinic_address", "").strip()
        new_pass = request.form.get("new_password", "")
        conf_pass = request.form.get("confirm_password", "")

        photo_file = request.files.get("profile_photo")
        new_photo = None
        if photo_file and photo_file.filename:
            new_photo = save_upload_file(
                photo_file, "doctor_profiles", prefix=f"doctor_{doctor_id}",
                allowed_extensions=config.ALLOWED_IMAGE_EXTENSIONS
            )

        if not d_name or not email or not spec or not qual or not clinic:
            message = "Please fill all required profile fields."
            message_type = "error"
        elif (new_pass or conf_pass) and (new_pass != conf_pass or len(new_pass) < 6):
            message = "New password must match confirm password and contain at least 6 characters."
            message_type = "error"
        else:
            final_photo = new_photo or current_doctor.get("photo") or config.DEFAULT_DOCTOR_PHOTO
            execute(
                """
                UPDATE doctors SET doctor_name = %s, email = %s, specialization = %s, qualification = %s,
                       experience_years = %s, fee = %s, languages = %s, short_info = %s, full_info = %s,
                       clinic_address = %s, photo = %s
                WHERE doctor_id = %s
                """,
                (d_name, email, spec, qual, exp, fee, langs, short_info, full_info, clinic, final_photo, doctor_id)
            )

            if new_pass:
                hashed = hash_password(new_pass)
                execute("UPDATE doctors SET password = %s WHERE doctor_id = %s", (hashed, doctor_id))

            session["staff_name"] = d_name
            session["staff_email"] = email
            session["doctor_profile_message"] = "Profile updated successfully."
            session["doctor_profile_message_type"] = "success"
            return redirect("/doctor_profile")

    return render_template(
        "doctor_update_profile.html",
        doctor=current_doctor,
        doctorPhoto=doctor_photo_path(current_doctor.get("photo")),
        message=message,
        messageType=message_type
    )


@doctor_bp.route("/doctor_reviews")
@doctor_bp.route("/doctor_reviews.php")
@doctor_required
def reviews():
    doctor_id = session["staff_id"]
    doctor = query_one("SELECT doctor_name, photo FROM doctors WHERE doctor_id = %s LIMIT 1", (doctor_id,)) or {}

    reviews_list = query_all(
        """
        SELECT ar.review_id, ar.rating, ar.review, ar.created_at,
               a.patient_name, a.appointment_number, a.appointment_date, a.appointment_time
        FROM appointment_reviews ar
        INNER JOIN appointments a ON a.appointment_id = ar.appointment_id
        WHERE ar.doctor_id = %s
        ORDER BY ar.created_at DESC, ar.review_id DESC
        """,
        (doctor_id,)
    )

    avg_row = query_one("SELECT COALESCE(AVG(rating),0) avg_rating, COUNT(*) total FROM appointment_reviews WHERE doctor_id = %s", (doctor_id,)) or {}
    avg_rating = float(avg_row.get("avg_rating", 0))
    total_reviews = int(avg_row.get("total", 0))

    return render_template(
        "doctor_reviews.html",
        reviews=reviews_list,
        doctorName=doctor.get("doctor_name", "Doctor"),
        doctorPhoto=doctor_photo_path(doctor.get("photo")),
        avg=avg_rating,
        total=total_reviews
    )


@doctor_bp.route("/doctor_online_consultation")
@doctor_bp.route("/doctor_online_consultation.php")
@doctor_required
def online_consultation():
    return render_template("doctor_online_consultation.html")