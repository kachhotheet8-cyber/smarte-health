import os
import time
import secrets
from datetime import datetime, date
from werkzeug.utils import secure_filename
import config


def patient_photo_path(photo):
    """Returns normalized patient photo path or default logo."""
    if not photo:
        return config.DEFAULT_PATIENT_PHOTO
    photo = str(photo).replace("\\", "/")
    if photo in ("uploads/smart-ehealth-logo.png", "uploads/default-patient.png"):
        return config.DEFAULT_PATIENT_PHOTO
    return photo


def doctor_photo_path(photo):
    """Returns normalized doctor photo path or default logo."""
    if not photo:
        return config.DEFAULT_DOCTOR_PHOTO
    photo = str(photo).replace("\\", "/")
    if photo.startswith("uploads/"):
        return photo
    return f"uploads/doctors/{os.path.basename(photo)}"


def admin_photo_path(photo):
    """Returns normalized admin photo path or default."""
    if not photo:
        return config.DEFAULT_ADMIN_PHOTO
    return str(photo).replace("\\", "/")


def lab_photo_path(photo):
    """Returns normalized lab assistant photo path or default."""
    if not photo:
        return config.DEFAULT_LAB_PHOTO
    return str(photo).replace("\\", "/")


def store_photo_path(photo):
    """Returns normalized store owner photo path or default."""
    if not photo:
        return config.DEFAULT_STORE_PHOTO
    return str(photo).replace("\\", "/")


def medicine_image_path(photo):
    """Returns normalized medicine image path or default."""
    if not photo:
        return config.DEFAULT_MEDICINE_IMAGE
    return str(photo).replace("\\", "/")


def format_currency(val):
    """Formats numeric value to 2 decimal places."""
    try:
        return f"{float(val):,.2f}"
    except (ValueError, TypeError):
        return "0.00"


def format_date(val, fmt="%d %b %Y"):
    """Formats date or datetime into readable string."""
    if not val:
        return ""
    if isinstance(val, (datetime, date)):
        return val.strftime(fmt)
    try:
        dt = datetime.strptime(str(val)[:10], "%Y-%m-%d")
        return dt.strftime(fmt)
    except Exception:
        return str(val)


def format_datetime(val, fmt="%d %b %Y, %I:%M %p"):
    """Formats datetime into readable string with time."""
    if not val:
        return ""
    if isinstance(val, datetime):
        return val.strftime(fmt)
    try:
        dt = datetime.strptime(str(val)[:19], "%Y-%m-%d %H:%M:%S")
        return dt.strftime(fmt)
    except Exception:
        return str(val)


def status_class(val):
    """Generates lowercase, hyphen-separated status class for CSS badges."""
    import re
    val = str(val or "pending").lower().strip()
    val = re.sub(r"[^a-z0-9]+", "-", val)
    return val.strip("-") or "pending"


def status_label(status):
    """Same wording on every history card (port of PHP statusLabel)."""
    status = str(status or "").strip()
    if status == "":
        return "Pending"
    lowered = status.lower()
    if lowered == "complete":
        return "Completed"
    if lowered == "reschedule":
        return "Rescheduled"
    if lowered == "cancel":
        return "Cancelled"
    return status


def history_icon(h_type):
    """Icon for a history group (port of PHP historyIcon)."""
    icons = {
        "Doctor Appointment": "\u2695",
        "Lab Testing": "\u2697",
        "Medicine Order": "\u25a3",
        "Online Chat": "\u260f",
    }
    return icons.get(h_type, "\u2022")


def document_icon(file_path):
    """Label for a document card, chosen from the file extension (port of PHP documentIcon)."""
    extension = os.path.splitext(str(file_path or ""))[1].lower().lstrip(".")
    if extension == "pdf":
        return "PDF"
    if extension in ("jpg", "jpeg"):
        return "JPG"
    if extension == "png":
        return "PNG"
    return "FILE"


def render_stars(rating):
    try:
        r = max(0, min(5, int(float(rating or 0))))
    except Exception:
        r = 0
    return "★" * r + "☆" * (5 - r)


def pad_id(num, length=4):
    try:
        return str(int(num)).zfill(length)
    except Exception:
        return str(num).zfill(length)


def create_appointment_number(appointment_id, doctor_id):
    """Generates appointment number matching PHP logic: YY00 + DocID(2) + AppID(4)."""
    year_code = datetime.now().strftime("%y") + "00"
    doc_code = str(doctor_id).zfill(2)[-2:]
    app_code = str(appointment_id).zfill(4)[-4:]
    return f"{year_code}{doc_code}{app_code}"


def create_order_number():
    """Generates medicine order number matching PHP logic: MED-YYYYMMDDHHMMSS-XXX."""
    now_str = datetime.now().strftime("%Y%m%d%H%M%S")
    rand_int = secrets.randbelow(900) + 100
    return f"MED-{now_str}-{rand_int}"


def create_lab_booking_number(booking_id):
    """Generates lab booking number: LAB-YYYYMMDD-XXXX."""
    date_code = datetime.now().strftime("%Y%m%d")
    code = str(booking_id).zfill(4)[-4:]
    return f"LAB-{date_code}-{code}"


def save_upload_file(file_storage, target_subdir_key, prefix="file", allowed_extensions=None):
    """
    Saves an uploaded file to the specified subdirectory.
    Returns relative path (e.g. 'uploads/patients/filename.ext') or None if failed.
    """
    if not file_storage or not file_storage.filename:
        return None
    
    filename = secure_filename(file_storage.filename)
    if "." not in filename:
        return None
    
    ext = filename.rsplit(".", 1)[1].lower()
    if allowed_extensions and ext not in allowed_extensions:
        return None
    
    folder = config.UPLOAD_SUBDIRS.get(target_subdir_key, config.UPLOAD_FOLDER)
    os.makedirs(folder, exist_ok=True)
    
    random_suffix = secrets.token_hex(4)
    timestamp = int(time.time())
    new_filename = f"{prefix}_{timestamp}_{random_suffix}.{ext}"
    full_path = os.path.join(folder, new_filename)
    file_storage.save(full_path)
    
    # Return path relative to project root with forward slashes
    rel_path = os.path.relpath(full_path, config.BASE_DIR).replace("\\", "/")
    return rel_path
