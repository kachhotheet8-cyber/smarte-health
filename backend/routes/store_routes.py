import os
from datetime import datetime, date
from flask import Blueprint, request, redirect, url_for, session, render_template
from db import query_one, query_all, execute, insert_id
from security import hash_password
from session_helpers import store_required
from utils import (
    store_photo_path, medicine_image_path, format_currency,
    format_date, format_datetime, status_class, save_upload_file
)
import config

store_bp = Blueprint("store", __name__)


# ------------------------------------------------------------
# 1. STORE OWNER DASHBOARD
# ------------------------------------------------------------
@store_bp.route("/store_owner_dashboard")
@store_bp.route("/store_owner_dashboard.php")
@store_required
def dashboard():
    owner_id = session["staff_id"]
    owner = query_one("SELECT * FROM medicine_store_owners WHERE store_owner_id = %s LIMIT 1", (owner_id,)) or {}

    total_medicines = query_one("SELECT COUNT(*) total FROM medicine_add WHERE store_owner_id = %s", (owner_id,))["total"]
    total_orders = query_one("SELECT COUNT(*) total FROM medicine_orders WHERE store_owner_id = %s", (owner_id,))["total"]
    pending_orders = query_one("SELECT COUNT(*) total FROM medicine_orders WHERE store_owner_id = %s AND order_status IN ('Pending', 'Processing')", (owner_id,))["total"]
    processing_orders = query_one("SELECT COUNT(*) total FROM medicine_orders WHERE store_owner_id = %s AND order_status = 'Processing'", (owner_id,))["total"]
    shipping_orders = query_one("SELECT COUNT(*) total FROM medicine_orders WHERE store_owner_id = %s AND order_status = 'Shipped'", (owner_id,))["total"]
    delivered_orders = query_one("SELECT COUNT(*) total FROM medicine_orders WHERE store_owner_id = %s AND order_status = 'Delivered'", (owner_id,))["total"]
    cancelled_orders = query_one("SELECT COUNT(*) total FROM medicine_orders WHERE store_owner_id = %s AND order_status = 'Cancelled'", (owner_id,))["total"]

    low_stock = query_one(
        "SELECT COUNT(*) total FROM medicine_add WHERE store_owner_id = %s AND stock_quantity <= low_stock_limit",
        (owner_id,)
    )["total"]

    revenue_row = query_one(
        "SELECT COALESCE(SUM(total_amount), 0) total FROM medicine_orders WHERE store_owner_id = %s AND order_status = 'Delivered'",
        (owner_id,)
    ) or {}
    total_revenue = float(revenue_row.get("total", 0))

    today_row = query_one(
        "SELECT COALESCE(SUM(total_amount), 0) total FROM medicine_orders WHERE store_owner_id = %s AND DATE(order_date) = CURDATE() AND order_status = 'Delivered'",
        (owner_id,)
    ) or {}
    today_revenue = float(today_row.get("total", 0))

    recent_orders = query_all(
        """
        SELECT order_id, order_number, patient_name, total_amount, payment_status, order_status, order_date
        FROM medicine_orders
        WHERE store_owner_id = %s
        ORDER BY order_date DESC
        LIMIT 5
        """,
        (owner_id,)
    )

    medicines = query_all(
        "SELECT * FROM medicine_add WHERE store_owner_id = %s ORDER BY medicine_name ASC",
        (owner_id,)
    )

    photo = store_photo_path(owner.get("photo"))

    return render_template(
        "store_owner_dashboard.html",
        owner=owner,
        ownerName=owner.get("owner_name", "Store Owner"),
        ownerEmail=owner.get("email", ""),
        storeName=owner.get("store_name", "Medical Store"),
        storeAddress=owner.get("store_address", "Store Address"),
        status=owner.get("status", "Active"),
        ownerPhoto=photo,
        totalMedicines=total_medicines,
        totalOrders=total_orders,
        pendingOrders=pending_orders,
        processingOrders=processing_orders,
        shippingOrders=shipping_orders,
        deliveredOrders=delivered_orders,
        cancelledOrders=cancelled_orders,
        lowStock=low_stock,
        totalRevenue=total_revenue,
        todayRevenue=today_revenue,
        recentOrders=recent_orders,
        medicines=medicines
    )


# ------------------------------------------------------------
# 2. STORE OWNER PROFILE & UPDATE PROFILE
# ------------------------------------------------------------
@store_bp.route("/store_owner_profile")
@store_bp.route("/store_owner_profile.php")
@store_required
def profile():
    owner_id = session["staff_id"]
    owner = query_one("SELECT * FROM medicine_store_owners WHERE store_owner_id = %s LIMIT 1", (owner_id,))
    if not owner:
        return redirect("/logout")

    message = session.pop("store_profile_message", "")
    message_type = session.pop("store_profile_message_type", "success")

    return render_template(
        "store_owner_profile.html",
        owner=owner,
        photo=store_photo_path(owner.get("photo")),
        message=message,
        messageType=message_type
    )


@store_bp.route("/store_owner_update_profile", methods=["GET", "POST"])
@store_bp.route("/store_owner_update_profile.php", methods=["GET", "POST"])
@store_required
def update_profile():
    owner_id = session["staff_id"]
    owner = query_one("SELECT * FROM medicine_store_owners WHERE store_owner_id = %s LIMIT 1", (owner_id,)) or {}

    message = ""
    message_type = ""

    if request.method == "POST" and "update_profile" in request.form:
        name = request.form.get("owner_name", "").strip()
        email = request.form.get("email", "").strip()
        mobile = request.form.get("mobile", "").strip()
        store_name = request.form.get("store_name", "").strip()
        store_address = request.form.get("store_address", "").strip()
        new_pass = request.form.get("new_password", "")
        conf_pass = request.form.get("confirm_password", "")

        photo_file = request.files.get("profile_photo")
        new_photo = None
        if photo_file and photo_file.filename:
            new_photo = save_upload_file(
                photo_file, "store_owners", prefix=f"store_{owner_id}",
                allowed_extensions=config.ALLOWED_IMAGE_EXTENSIONS
            )

        if not name or not email or not mobile or not store_name:
            message = "Please fill all required profile fields."
            message_type = "error"
        elif (new_pass or conf_pass) and (new_pass != conf_pass or len(new_pass) < 6):
            message = "New password must match confirm password and contain at least 6 characters."
            message_type = "error"
        else:
            final_photo = new_photo or owner.get("photo") or config.DEFAULT_STORE_PHOTO
            execute(
                """
                UPDATE medicine_store_owners SET owner_name = %s, email = %s, mobile = %s,
                       store_name = %s, store_address = %s, photo = %s
                WHERE store_owner_id = %s
                """,
                (name, email, mobile, store_name, store_address, final_photo, owner_id)
            )

            if new_pass:
                hashed = hash_password(new_pass)
                execute("UPDATE medicine_store_owners SET password = %s WHERE store_owner_id = %s", (hashed, owner_id))

            session["staff_name"] = name
            session["staff_email"] = email
            session["store_profile_message"] = "Profile updated successfully."
            session["store_profile_message_type"] = "success"
            return redirect("/store_owner_profile")

    return render_template(
        "store_owner_update_profile.html",
        owner=owner,
        photo=store_photo_path(owner.get("photo")),
        message=message,
        messageType=message_type
    )


# ------------------------------------------------------------
# 3. MEDICINE CRUD & INVENTORY
# ------------------------------------------------------------
@store_bp.route("/add-medicine")
@store_bp.route("/add-medicine.php")
@store_required
def add_medicine_shortcut():
    return redirect("/add-update-medicines?mode=add")


@store_bp.route("/add-update-medicines", methods=["GET", "POST"])
@store_bp.route("/add-update-medicines.php", methods=["GET", "POST"])
@store_required
def add_update_medicines():
    owner_id = session["staff_id"]
    mode = request.args.get("mode", "add")

    message = ""
    error = ""

    if request.method == "POST":
        med_name = request.form.get("medicine_name", "").strip()
        category = request.form.get("category", "General Medicine").strip()
        company = request.form.get("company_name", "").strip()
        price = float(request.form.get("price") or 0)
        stock = int(request.form.get("stock_quantity") or 0)
        limit = int(request.form.get("low_stock_limit") or 10)
        status = request.form.get("status", "Available")

        photo_file = request.files.get("medicine_image")
        img_path = None
        if photo_file and photo_file.filename:
            img_path = save_upload_file(
                photo_file, "medicine_images", prefix="med",
                allowed_extensions=config.ALLOWED_IMAGE_EXTENSIONS
            )

        if not med_name:
            error = "Please enter medicine name."
        elif price <= 0:
            error = "Please enter a valid price."
        else:
            final_img = img_path or config.DEFAULT_MEDICINE_IMAGE
            execute(
                """
                INSERT INTO medicine_add
                (store_owner_id, medicine_name, category, company_name, medicine_image, price, stock_quantity, low_stock_limit, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    category = VALUES(category),
                    company_name = VALUES(company_name),
                    medicine_image = VALUES(medicine_image),
                    price = VALUES(price),
                    stock_quantity = VALUES(stock_quantity),
                    low_stock_limit = VALUES(low_stock_limit),
                    status = VALUES(status)
                """,
                (owner_id, med_name, category, company, final_img, price, stock, limit, status)
            )
            message = "Medicine added to store catalog successfully."

    medicines = query_all("SELECT * FROM medicine_add WHERE store_owner_id = %s ORDER BY created_at DESC", (owner_id,))

    return render_template(
        "add-update-medicines.html",
        medicines=medicines,
        message=message,
        error=error,
        pageMode=mode
    )


@store_bp.route("/update-delete-medicines")
@store_bp.route("/update-delete-medicines.php")
@store_required
def update_delete_medicines():
    owner = query_one("SELECT owner_name FROM medicine_store_owners WHERE store_owner_id = %s LIMIT 1", (session["staff_id"],)) or {}
    return render_template("update-delete-medicines.html", ownerName=owner.get("owner_name", "Store Owner"))


# ------------------------------------------------------------
# 4. STORE ORDERS & ORDER ACTIONS
# ------------------------------------------------------------
@store_bp.route("/store_owner_orders")
@store_bp.route("/store_owner_orders.php")
@store_required
def orders():
    owner_id = session["staff_id"]
    owner = query_one("SELECT owner_name FROM medicine_store_owners WHERE store_owner_id = %s LIMIT 1", (owner_id,)) or {}

    selected_order_number = request.args.get("order", "").strip()

    orders_sql = """
    SELECT o.order_id, o.order_number, o.patient_name, o.patient_mobile, o.total_amount,
           o.payment_status, o.order_status, o.order_date, o.delivery_address, o.payment_method,
           b.bill_file, b.uploaded_at AS bill_uploaded_at
    FROM medicine_orders o
    LEFT JOIN medicine_order_bills b ON b.order_id = o.order_id
    WHERE o.store_owner_id = %s
    ORDER BY o.order_date DESC
    """
    all_orders = query_all(orders_sql, (owner_id,))

    # Attach items to each order
    for ord_row in all_orders:
        ord_row["items"] = query_all(
            "SELECT medicine_name, quantity, price, line_total FROM medicine_order_items WHERE order_id = %s",
            (ord_row["order_id"],)
        )
        ord_row["status_class"] = status_class(ord_row.get("order_status"))

    message = session.pop("store_order_message", "")
    message_type = session.pop("store_order_message_type", "")

    return render_template(
        "store_owner_orders.html",
        orders=all_orders,
        ownerName=owner.get("owner_name", "Store Owner"),
        selectedOrderNumber=selected_order_number,
        message=message,
        messageType=message_type
    )


@store_bp.route("/store_owner_order_action", methods=["POST"])
@store_bp.route("/store_owner_order_action.php", methods=["POST"])
@store_required
def order_action():
    owner_id = session["staff_id"]
    order_id = int(request.form.get("order_id") or 0)
    action = request.form.get("action", "").strip()
    return_order = request.form.get("return_order", "").strip()

    def do_redirect():
        target = "/store_owner_orders"
        if return_order:
            target += f"?order={return_order}"
        return redirect(target)

    if action == "upload_bill":
        bill_file = request.files.get("medicine_bill")
        if not bill_file or not bill_file.filename:
            session["store_order_message"] = "Please select a valid medicine bill file."
            session["store_order_message_type"] = "error"
            return do_redirect()

        order = query_one(
            "SELECT order_number, patient_id, order_status FROM medicine_orders WHERE order_id = %s AND store_owner_id = %s LIMIT 1",
            (order_id, owner_id)
        )
        if not order or order.get("order_status") != "Delivered":
            session["store_order_message"] = "Bill can be uploaded only for a delivered order."
            session["store_order_message_type"] = "error"
            return do_redirect()

        rel_path = save_upload_file(
            bill_file, "medicine_bills", prefix=f"bill_{order_id}",
            allowed_extensions=config.ALLOWED_DOC_EXTENSIONS
        )
        if rel_path:
            execute(
                """
                INSERT INTO medicine_order_bills (order_id, patient_id, store_owner_id, bill_file)
                VALUES (%s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE bill_file = VALUES(bill_file), uploaded_at = CURRENT_TIMESTAMP
                """,
                (order_id, order["patient_id"], owner_id, rel_path)
            )
            session["store_order_message"] = "Medicine invoice bill uploaded successfully."
            session["store_order_message_type"] = "success"
        else:
            session["store_order_message"] = "Bill upload failed. Allowed types: PDF, JPG, PNG up to 5 MB."
            session["store_order_message_type"] = "error"

    elif action == "update_status":
        new_status = request.form.get("status", "Pending")
        allowed_statuses = ["Pending", "Processing", "Shipped", "Delivered", "Cancelled"]
        if new_status in allowed_statuses:
            execute(
                "UPDATE medicine_orders SET order_status = %s WHERE order_id = %s AND store_owner_id = %s",
                (new_status, order_id, owner_id)
            )
            session["store_order_message"] = f"Order status updated to {new_status}."
            session["store_order_message_type"] = "success"

    return do_redirect()
