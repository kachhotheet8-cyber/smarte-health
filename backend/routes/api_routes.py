from flask import Blueprint, jsonify, request, session
from db import query_one, query_all
from session_helpers import current_role
from utils import doctor_photo_path, medicine_image_path

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/auth/status")
def auth_status():
    """Returns the current user session role and details."""
    role = current_role()
    data = {
        "authenticated": role != "guest",
        "role": role,
    }
    if role == "patient":
        data["patient_id"] = session.get("patient_id")
        data["username"] = session.get("patient_username")
    elif role in ["doctor", "lab_assistant", "store_owner"]:
        data["staff_id"] = session.get("staff_id")
        data["name"] = session.get("staff_name")
        data["email"] = session.get("staff_email")
    elif role == "admin":
        data["admin_id"] = session.get("admin_id")
        data["name"] = session.get("admin_name")
        data["email"] = session.get("admin_email")

    return jsonify({"success": True, "data": data})


@api_bp.route("/doctors")
def get_doctors():
    """Returns a list of doctors with their ratings and availability."""
    sql = """
    SELECT d.doctor_id, d.doctor_name, d.specialization, d.qualification,
           d.experience_years, d.fee, d.languages, d.short_info, d.clinic_address,
           d.photo, d.availability_status, d.availability_reason,
           CASE WHEN COUNT(ar.review_id) > 0 THEN ROUND(AVG(ar.rating),1) ELSE d.rating END AS rating,
           COUNT(ar.review_id) AS review_count
    FROM doctors d
    LEFT JOIN appointment_reviews ar ON ar.doctor_id = d.doctor_id
    GROUP BY d.doctor_id, d.doctor_name, d.specialization, d.qualification,
             d.experience_years, d.fee, d.languages, d.short_info, d.clinic_address,
             d.photo, d.availability_status, d.availability_reason
    ORDER BY d.doctor_id ASC
    """
    doctors = query_all(sql)
    for doc in doctors:
        doc["photo"] = doctor_photo_path(doc.get("photo"))
        doc["fee"] = float(doc.get("fee", 0))
        doc["rating"] = float(doc.get("rating", 4.5))

    return jsonify({"success": True, "count": len(doctors), "data": doctors})


@api_bp.route("/doctors/<int:doctor_id>")
def get_doctor_detail(doctor_id):
    """Returns detailed profile and patient reviews for a doctor."""
    doctor = query_one("SELECT * FROM doctors WHERE doctor_id = %s LIMIT 1", (doctor_id,))
    if not doctor:
        return jsonify({"success": False, "message": "Doctor not found"}), 404

    doctor.pop("password", None)
    doctor["photo"] = doctor_photo_path(doctor.get("photo"))

    reviews = query_all(
        """
        SELECT ar.review_id, ar.rating, ar.review, ar.created_at, a.patient_name
        FROM appointment_reviews ar
        INNER JOIN appointments a ON a.appointment_id = ar.appointment_id
        WHERE ar.doctor_id = %s
        ORDER BY ar.created_at DESC
        """,
        (doctor_id,)
    )

    return jsonify({"success": True, "data": doctor, "reviews": reviews})


@api_bp.route("/medicines")
def get_medicines():
    """Returns available medicines from the store with optional search query."""
    search = request.args.get("search", "").strip()
    sql = "SELECT * FROM medicine_add WHERE status = 'Available'"
    params = []
    if search:
        sql += " AND (medicine_name LIKE %s OR category LIKE %s OR company_name LIKE %s)"
        like = f"%{search}%"
        params.extend([like, like, like])
    sql += " ORDER BY medicine_name ASC"

    medicines = query_all(sql, params)
    for m in medicines:
        m["medicine_image"] = medicine_image_path(m.get("medicine_image"))
        m["price"] = float(m.get("price", 0))

    return jsonify({"success": True, "count": len(medicines), "data": medicines})


@api_bp.route("/lab-tests")
def get_lab_tests():
    """Returns available lab tests from the catalog."""
    tests = query_all("SELECT * FROM lab_test_catalog WHERE status = 'Available' ORDER BY test_name ASC")
    for t in tests:
        t["price"] = float(t.get("price", 0))
    return jsonify({"success": True, "count": len(tests), "data": tests})


@api_bp.route("/stats")
def get_stats():
    """Returns high-level statistics of the platform."""
    patients = query_one("SELECT COUNT(*) total FROM patients")["total"]
    doctors = query_one("SELECT COUNT(*) total FROM doctors")["total"]
    labs = query_one("SELECT COUNT(*) total FROM lab_assistants")["total"]
    stores = query_one("SELECT COUNT(*) total FROM medicine_store_owners")["total"]
    appointments = query_one("SELECT COUNT(*) total FROM appointments")["total"]
    orders = query_one("SELECT COUNT(*) total FROM medicine_orders")["total"]
    lab_bookings = query_one("SELECT COUNT(*) total FROM lab_test_bookings")["total"]

    return jsonify({
        "success": True,
        "data": {
            "patients": patients,
            "doctors": doctors,
            "lab_assistants": labs,
            "medicine_store_owners": stores,
            "total_appointments": appointments,
            "total_medicine_orders": orders,
            "total_lab_bookings": lab_bookings
        }
    })
