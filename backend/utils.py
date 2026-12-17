import hashlib
import io
import os
import re
import time
import secrets
from datetime import datetime, date
from werkzeug.utils import secure_filename
from PIL import Image, ImageStat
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


_DUMMY_SUBSTRINGS = ("test", "fake", "dummy", "sample", "wrong", "asdf", "qwerty", "abcd", "none", "null")
_SEQUENTIAL_RUNS = ("0123456789", "1234567890", "2345678901", "9876543210", "8765432109", "7654321098")


def _has_trivial_pattern(value):
    low = value.lower()
    if len(set(low)) < 4:
        return True
    if any(word in low for word in _DUMMY_SUBSTRINGS):
        return True
    if any(seq in low for seq in _SEQUENTIAL_RUNS):
        return True
    return False


def validate_utr_id(raw_utr):
    """Validates Indian UPI/IMPS (12-digit) or NEFT/RTGS bank UTR IDs and rejects dummy values."""
    val = (raw_utr or "").strip().upper()
    if not re.match(r"^(\d{12}|[A-Z]{4}[A-Z0-9]{12,18})$", val):
        return False, "Invalid UTR ID. Enter a valid 12-digit UPI UTR / RRN (e.g. 435118294012) or 16-22 character bank UTR."
    if _has_trivial_pattern(val):
        return False, "Invalid UTR ID. Please enter the real UTR number from your UPI payment receipt."
    if not val.isdigit() and sum(c.isdigit() for c in val) < 8:
        return False, "Invalid bank UTR ID. Please enter the real UTR number from your bank/UPI receipt."
    return True, val


def validate_upi_transaction_id(raw_txn):
    """Validates UPI Transaction IDs (GPay, PhonePe, Paytm, BHIM) and rejects dummy values."""
    val = (raw_txn or "").strip()
    if not re.match(r"^[A-Za-z0-9_-]{12,35}$", val):
        return False, "Invalid UPI Transaction ID. It must be 12 to 35 characters from your payment app receipt."
    if _has_trivial_pattern(val):
        return False, "Invalid UPI Transaction ID. Please enter the real Transaction ID from your UPI app."
    return True, val


def validate_and_hash_payment_screenshot(file_storage):
    """Validates that the uploaded payment proof is a genuine non-blank screenshot image and returns its SHA-256 hash."""
    if not file_storage or not file_storage.filename:
        return False, "Please upload your payment confirmation screenshot image."

    filename = secure_filename(file_storage.filename)
    if "." not in filename or filename.rsplit(".", 1)[1].lower() not in config.ALLOWED_IMAGE_EXTENSIONS:
        return False, "Payment screenshot must be a PNG, JPG, JPEG, or WEBP image."

    try:
        file_storage.stream.seek(0)
        raw_bytes = file_storage.read()
        file_storage.stream.seek(0)
    except Exception:
        return False, "Could not read the uploaded payment screenshot. Please try again."

    if len(raw_bytes) < 5 * 1024:
        return False, "Uploaded image is too small to be a valid payment screenshot."
    if len(raw_bytes) > 10 * 1024 * 1024:
        return False, "Uploaded payment screenshot must be smaller than 10 MB."

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img.verify()
        with Image.open(io.BytesIO(raw_bytes)) as img:
            fmt = (img.format or "").upper()
            if fmt not in ("PNG", "JPEG", "WEBP"):
                return False, "Payment screenshot must be a valid PNG, JPG, or WEBP image."
            width, height = img.size
            if width < 240 or height < 300:
                return False, "Image resolution is too small. Please upload a full UPI payment screenshot."
            stat = ImageStat.Stat(img.convert("L"))
            if not stat.stddev or stat.stddev[0] < 8.0:
                return False, "Uploaded image appears blank or solid-colored. Please upload a real payment screenshot."
    except Exception:
        return False, "The uploaded file is not a valid image. Please upload a real payment screenshot."

    return True, hashlib.sha256(raw_bytes).hexdigest()
