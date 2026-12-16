import re
from flask import Blueprint, request, redirect, url_for, session, render_template
from db import query_one, execute, insert_id
from security import hash_password, verify_password
from session_helpers import clear_all_role_sessions, set_active_role, current_role, role_dashboard_url
import config

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login_signup", methods=["GET"])
@auth_bp.route("/login_signup.php", methods=["GET"])
def login_signup_view():
    """Renders the login and registration page."""
    if current_role() != "guest":
        return redirect(role_dashboard_url())
    
    login_message = session.pop("message", "")
    return render_template("login_signup.html", login_message=login_message)


@auth_bp.route("/auth", methods=["POST"])
@auth_bp.route("/auth.php", methods=["POST"])
def auth_handler():
    """Handles patient signup and role-based login matching auth.php logic."""
    action = request.form.get("action", "").strip()

    # ======================================================
    # 1. PATIENT SIGNUP
    # ======================================================
    if action == "signup":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        mobile = request.form.get("mobile", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        # Check empty fields
        if not all([username, email, mobile, password, confirm_password]):
            session["message"] = "Please fill all signup fields."
            return redirect("/login_signup")

        # Validate Indian mobile: 10 digits starting with 6-9
        if not re.match(r"^[6-9][0-9]{9}$", mobile):
            session["message"] = "Please enter a valid 10-digit mobile number."
            return redirect("/login_signup")

        # Validate password strength: 8+ chars with uppercase, lowercase and number
        if len(password) < 8 or not re.search(r"[A-Z]", password) or not re.search(r"[a-z]", password) or not re.search(r"[0-9]", password):
            session["message"] = "Password must be at least 8 characters and include uppercase, lowercase and a number."
            return redirect("/login_signup")

        # Confirm password match
        if password != confirm_password:
            session["message"] = "Password and confirm password do not match."
            return redirect("/login_signup")

        # Check mobile uniqueness
        existing_mobile = query_one("SELECT patient_id FROM patients WHERE mobile = %s LIMIT 1", (mobile,))
        if existing_mobile:
            session["message"] = "This mobile number is already registered. Please use a different mobile number."
            return redirect("/login_signup")

        # Check email uniqueness
        existing_email = query_one("SELECT patient_id FROM patients WHERE email = %s LIMIT 1", (email,))
        if existing_email:
            session["message"] = "This email is already registered."
            return redirect("/login_signup")

        # Store hashed password
        hashed_pw = hash_password(password)
        patient_id = insert_id(
            "INSERT INTO patients (username, email, mobile, password, photo) VALUES (%s, %s, %s, %s, %s)",
            (username, email, mobile, hashed_pw, config.DEFAULT_PATIENT_PHOTO)
        )

        if patient_id:
            clear_all_role_sessions()
            set_active_role("patient")
            session["patient_id"] = patient_id
            session["patient_username"] = username
            session["message"] = "Signup successful."
            return redirect("/home")

        session["message"] = "Signup failed. Please try again."
        return redirect("/login_signup")

    # ======================================================
    # 2. LOGIN
    # ======================================================
    if action == "login":
        role = request.form.get("login_role", "patient").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not email or not password:
            session["message"] = "Please enter email and password."
            return redirect("/login_signup")

        # --------------------------------------------------
        # PATIENT LOGIN
        # --------------------------------------------------
        if role == "patient":
            patient = query_one("SELECT patient_id, username, password FROM patients WHERE email = %s LIMIT 1", (email,))
            if patient and verify_password(password, patient.get("password", "")):
                clear_all_role_sessions()
                set_active_role("patient")
                session["patient_id"] = patient["patient_id"]
                session["patient_username"] = patient["username"]
                return redirect("/home")
            session["message"] = "You entered the wrong email or password."
            return redirect("/login_signup")

        # --------------------------------------------------
        # ADMIN LOGIN
        # --------------------------------------------------
        if role == "admin":
            admin = query_one("SELECT admin_id, admin_name, email, password, photo FROM admins WHERE email = %s LIMIT 1", (email,))
            if admin and verify_password(password, admin.get("password", "")):
                clear_all_role_sessions()
                set_active_role("admin")
                session["admin_id"] = admin["admin_id"]
                session["admin_name"] = admin["admin_name"]
                session["admin_email"] = admin["email"]
                session["admin_photo"] = admin.get("photo") or config.DEFAULT_ADMIN_PHOTO
                return redirect("/admin_dashboard")
            session["message"] = "You entered the wrong email or password."
            return redirect("/login_signup")

        # --------------------------------------------------
        # DOCTOR LOGIN
        # --------------------------------------------------
        if role == "doctor":
            doctor = query_one("SELECT doctor_id, doctor_name, email, password, status FROM doctors WHERE email = %s LIMIT 1", (email,))
            if doctor and (doctor.get("status") == "Active" or doctor.get("status") is None):
                if verify_password(password, doctor.get("password", "")):
                    clear_all_role_sessions()
                    set_active_role("doctor")
                    session["staff_id"] = doctor["doctor_id"]
                    session["staff_name"] = doctor["doctor_name"]
                    session["staff_email"] = doctor["email"]
                    session["staff_role"] = "doctor"
                    return redirect("/doctor_dashboard")
            session["message"] = "You entered the wrong email or password."
            return redirect("/login_signup")

        # --------------------------------------------------
        # LAB ASSISTANT LOGIN
        # --------------------------------------------------
        if role == "lab_assistant":
            assistant = query_one("SELECT lab_assistant_id, assistant_name, email, password, status FROM lab_assistants WHERE email = %s LIMIT 1", (email,))
            if assistant and (assistant.get("status") == "Active" or assistant.get("status") is None):
                if verify_password(password, assistant.get("password", "")):
                    clear_all_role_sessions()
                    set_active_role("lab_assistant")
                    session["staff_id"] = assistant["lab_assistant_id"]
                    session["staff_name"] = assistant["assistant_name"]
                    session["staff_email"] = assistant["email"]
                    session["staff_role"] = "lab_assistant"
                    return redirect("/lab_assistant_dashboard")
            session["message"] = "You entered the wrong email or password."
            return redirect("/login_signup")

        # --------------------------------------------------
        # STORE OWNER LOGIN
        # --------------------------------------------------
        if role == "store_owner":
            owner = query_one("SELECT store_owner_id, owner_name, email, password, status FROM medicine_store_owners WHERE email = %s LIMIT 1", (email,))
            if owner and (owner.get("status") == "Active" or owner.get("status") is None):
                if verify_password(password, owner.get("password", "")):
                    clear_all_role_sessions()
                    set_active_role("store_owner")
                    session["staff_id"] = owner["store_owner_id"]
                    session["staff_name"] = owner["owner_name"]
                    session["staff_email"] = owner["email"]
                    session["staff_role"] = "store_owner"
                    return redirect("/store_owner_dashboard")
            session["message"] = "You entered the wrong email or password."
            return redirect("/login_signup")

        # Invalid login side
        session["message"] = "Please select a valid login side."
        return redirect("/login_signup")

    return redirect("/login_signup")


@auth_bp.route("/logout")
@auth_bp.route("/logout.php")
def logout_handler():
    """Logs the user out and clears all session data."""
    clear_all_role_sessions()
    session["message"] = "Logout successful. Please login again."
    return redirect("/login_signup")