from functools import wraps
from flask import session, redirect, url_for, flash, request


def clear_all_role_sessions():
    """Removes old login and role information from the session."""
    keys_to_clear = [
        "patient_id", "patient_username",
        "admin_id", "admin_name", "admin_email", "admin_photo",
        "staff_id", "staff_name", "staff_email", "staff_role",
        "active_role", "message", "medicine_cart", "medicine_checkout_token"
    ]
    for key in keys_to_clear:
        session.pop(key, None)


def set_active_role(role: str):
    """Sets the active role in session."""
    session["active_role"] = role


def current_role() -> str:
    """Returns the currently active session role or 'guest'."""
    return session.get("active_role", "guest")


def role_dashboard_url() -> str:
    """Returns the URL path for the active user's dashboard."""
    role = current_role()
    if role == "patient":
        return "/home"
    if role == "admin":
        return "/admin_dashboard"
    if role == "doctor":
        return "/doctor_dashboard"
    if role == "lab_assistant":
        return "/lab_assistant_dashboard"
    if role == "store_owner":
        return "/store_owner_dashboard"
    return "/login_signup"


def role_required(*allowed_roles):
    """Decorator to protect routes for specific user roles."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            role = current_role()
            if role not in allowed_roles:
                session["message"] = "Please sign in to access this page."
                return redirect("/login_signup")
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def patient_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if current_role() != "patient" or not session.get("patient_id"):
            session["message"] = "Please sign in as a patient to access this page."
            return redirect("/login_signup")
        return fn(*args, **kwargs)
    return wrapper


def doctor_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if current_role() != "doctor" or not session.get("staff_id"):
            session["message"] = "Please sign in as a doctor to access this page."
            return redirect("/login_signup")
        return fn(*args, **kwargs)
    return wrapper


def lab_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if current_role() != "lab_assistant" or not session.get("staff_id"):
            session["message"] = "Please sign in as a lab assistant to access this page."
            return redirect("/login_signup")
        return fn(*args, **kwargs)
    return wrapper


def store_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if current_role() != "store_owner" or not session.get("staff_id"):
            session["message"] = "Please sign in as a store owner to access this page."
            return redirect("/login_signup")
        return fn(*args, **kwargs)
    return wrapper


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if current_role() != "admin" or not session.get("admin_id"):
            session["message"] = "Please sign in as an admin to access this page."
            return redirect("/login_signup")
        return fn(*args, **kwargs)
    return wrapper