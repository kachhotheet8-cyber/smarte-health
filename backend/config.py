import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, ".."))
FRONTEND_DIR = os.path.join(PROJECT_ROOT, "frontend")

# Database settings
DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_USER = os.environ.get("DB_USER", "root")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
DB_NAME = os.environ.get("DB_NAME", "smart_ehealth")
DB_PORT = int(os.environ.get("DB_PORT", 3306))
DB_CHARSET = "utf8mb4"
# Cloud MySQL (TiDB Cloud etc.) needs TLS: set DB_SSL=true
DB_SSL = os.environ.get("DB_SSL", "false").lower() in ("1", "true", "yes")

# Application settings
# Set a long random SECRET_KEY in production (Render Environment tab).
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
MAX_CONTENT_LENGTH = 20 * 1024 * 1024  # 20 MB

# Subfolders for uploads
UPLOAD_SUBDIRS = {
    "patients": os.path.join(UPLOAD_FOLDER, "patients"),
    "doctors": os.path.join(UPLOAD_FOLDER, "doctors"),
    "doctor_profiles": os.path.join(UPLOAD_FOLDER, "doctor_profiles"),
    "admin_profiles": os.path.join(UPLOAD_FOLDER, "admin_profiles"),
    "admins": os.path.join(UPLOAD_FOLDER, "admins"),
    "lab_assistants": os.path.join(UPLOAD_FOLDER, "lab_assistants"),
    "store_owners": os.path.join(UPLOAD_FOLDER, "store_owners"),
    "medicines": os.path.join(UPLOAD_FOLDER, "medicines"),
    "medicine_images": os.path.join(UPLOAD_FOLDER, "medicine_images"),
    "medicine_bills": os.path.join(UPLOAD_FOLDER, "medicine_bills"),
    "bills": os.path.join(UPLOAD_FOLDER, "bills"),
    "lab_reports": os.path.join(UPLOAD_FOLDER, "lab_reports"),
    "prescriptions": os.path.join(UPLOAD_FOLDER, "prescriptions"),
    "patient_documents": os.path.join(UPLOAD_FOLDER, "patient_documents"),
    "payment_proofs": os.path.join(UPLOAD_FOLDER, "payment_proofs"),
}

# Ensure all upload subdirectories exist
for path in UPLOAD_SUBDIRS.values():
    os.makedirs(path, exist_ok=True)

# Allowed extensions
ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
ALLOWED_DOC_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "webp"}

# Defaults
DEFAULT_PATIENT_PHOTO = "uploads/smart-ehealth-logo.png"
DEFAULT_DOCTOR_PHOTO = "uploads/default-doctor.svg"
DEFAULT_ADMIN_PHOTO = "uploads/default-admin.svg"
DEFAULT_LAB_PHOTO = "uploads/default-lab-assistant.svg"
DEFAULT_STORE_PHOTO = "uploads/default-store-owner.svg"
DEFAULT_MEDICINE_IMAGE = "uploads/default-medicine.svg"

# UPI Payment App Configuration
UPI_ID = os.environ.get("UPI_ID", "kachhotheet17@okhdfcbank")
UPI_MERCHANT_NAME = os.environ.get("UPI_MERCHANT_NAME", "Kachhot Heet")
