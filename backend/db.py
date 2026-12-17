import queue
import pymysql
import pymysql.cursors
from flask import g
import config
from security import hash_password

_DB_POOL = queue.LifoQueue(maxsize=10)


def get_db_connection():
    """Returns a standalone database connection."""
    params = dict(
        host=config.DB_HOST,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        database=config.DB_NAME,
        port=config.DB_PORT,
        charset=config.DB_CHARSET,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
        connect_timeout=10,
        read_timeout=15,
        write_timeout=15,
    )
    if config.DB_SSL:
        import certifi
        params["ssl"] = {"ca": certifi.where()}
    return pymysql.connect(**params)


def get_db():
    """Gets or reuses a pooled database connection for the current Flask request."""
    if "db" not in g:
        conn = None
        while True:
            try:
                pooled = _DB_POOL.get_nowait()
            except queue.Empty:
                break
            try:
                pooled.ping(reconnect=True)
                pooled.autocommit(True)
                conn = pooled
                break
            except Exception:
                try:
                    pooled.close()
                except Exception:
                    pass
        if conn is None:
            conn = get_db_connection()
        g.db = conn
    return g.db


def close_db(e=None):
    """Returns the request-bound database connection to the pool."""
    db = g.pop("db", None)
    if db is not None:
        try:
            if db.open:
                db.autocommit(True)
                _DB_POOL.put_nowait(db)
                return
        except Exception:
            pass
        try:
            db.close()
        except Exception:
            pass


def query_one(sql, params=None):
    """Executes a SELECT query and returns a single row as a dict, or None."""
    db = get_db()
    with db.cursor() as cursor:
        cursor.execute(sql, params or ())
        return cursor.fetchone()


def query_all(sql, params=None):
    """Executes a SELECT query and returns all matching rows as a list of dicts."""
    db = get_db()
    with db.cursor() as cursor:
        cursor.execute(sql, params or ())
        return cursor.fetchall()


def execute(sql, params=None):
    """Executes an INSERT, UPDATE, or DELETE query and returns the number of affected rows."""
    db = get_db()
    with db.cursor() as cursor:
        return cursor.execute(sql, params or ())


def insert_id(sql, params=None):
    """Executes an INSERT query and returns the last generated auto-increment ID."""
    db = get_db()
    with db.cursor() as cursor:
        cursor.execute(sql, params or ())
        return cursor.lastrowid


def _ensure_column(cur, table_name, column_name, column_definition):
    """Adds a column to an existing table if it does not already exist."""
    cur.execute(
        """
        SELECT COUNT(*) AS cnt
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s AND COLUMN_NAME = %s
        """,
        (table_name, column_name),
    )
    row = cur.fetchone() or {}
    if int(row.get("cnt", 0)) == 0:
        cur.execute(f"ALTER TABLE `{table_name}` ADD COLUMN `{column_name}` {column_definition}")


def init_db_schema():
    """Self-healing database initialization: mirrors db.php & doctor_helpers.php."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # 1. Base admins table
            cur.execute("""
            CREATE TABLE IF NOT EXISTS admins (
                admin_id INT AUTO_INCREMENT PRIMARY KEY,
                admin_name VARCHAR(120) NOT NULL,
                email VARCHAR(120) NOT NULL UNIQUE,
                mobile VARCHAR(20) NULL,
                password VARCHAR(255) NOT NULL,
                photo VARCHAR(255) DEFAULT 'uploads/default-admin.svg',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)

            # Seed default admin if missing
            cur.execute("SELECT admin_id FROM admins WHERE email = 'admin@smarthealth.com' LIMIT 1")
            if not cur.fetchone():
                admin_pw = hash_password("admin123")
                cur.execute(
                    "INSERT INTO admins (admin_name, email, mobile, password, photo) VALUES (%s, %s, %s, %s, %s)",
                    ('Main Admin', 'admin@smarthealth.com', '9999999999', admin_pw, 'uploads/default-admin.svg')
                )

            # 2. Patients table
            cur.execute("""
            CREATE TABLE IF NOT EXISTS patients (
                patient_id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(100) NOT NULL,
                email VARCHAR(120) NOT NULL UNIQUE,
                mobile VARCHAR(15) NOT NULL,
                password VARCHAR(255) NOT NULL,
                photo VARCHAR(255) DEFAULT 'uploads/smart-ehealth-logo.png',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)

            # 3. Doctors table
            cur.execute("""
            CREATE TABLE IF NOT EXISTS doctors (
                doctor_id INT AUTO_INCREMENT PRIMARY KEY,
                doctor_name VARCHAR(120) NOT NULL,
                email VARCHAR(120) NULL UNIQUE,
                password VARCHAR(255) NULL,
                specialization VARCHAR(120) NOT NULL,
                qualification VARCHAR(150) NOT NULL,
                experience_years INT NOT NULL DEFAULT 0,
                rating DECIMAL(2,1) NOT NULL DEFAULT 4.5,
                fee DECIMAL(10,2) NOT NULL DEFAULT 500.00,
                languages VARCHAR(150) DEFAULT 'Hindi, English',
                short_info VARCHAR(255) NOT NULL,
                full_info TEXT NOT NULL,
                clinic_address VARCHAR(255) NOT NULL,
                status VARCHAR(30) NOT NULL DEFAULT 'Active',
                photo VARCHAR(255) NOT NULL DEFAULT 'uploads/smart-ehealth-logo.png',
                availability_status VARCHAR(30) NOT NULL DEFAULT 'Available',
                availability_reason VARCHAR(180) NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)

            # 4. Lab Assistants table
            cur.execute("""
            CREATE TABLE IF NOT EXISTS lab_assistants (
                lab_assistant_id INT AUTO_INCREMENT PRIMARY KEY,
                assistant_name VARCHAR(120) NOT NULL,
                email VARCHAR(120) NOT NULL UNIQUE,
                mobile VARCHAR(20) NOT NULL,
                password VARCHAR(255) NOT NULL,
                department VARCHAR(120) DEFAULT 'Laboratory',
                qualification VARCHAR(150) DEFAULT '',
                photo VARCHAR(255) DEFAULT 'uploads/default-lab-assistant.svg',
                status VARCHAR(30) NOT NULL DEFAULT 'Active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)

            # 5. Medicine Store Owners table
            cur.execute("""
            CREATE TABLE IF NOT EXISTS medicine_store_owners (
                store_owner_id INT AUTO_INCREMENT PRIMARY KEY,
                owner_name VARCHAR(120) NOT NULL,
                email VARCHAR(120) NOT NULL UNIQUE,
                mobile VARCHAR(20) NOT NULL,
                password VARCHAR(255) NOT NULL,
                store_name VARCHAR(150) NOT NULL,
                store_address VARCHAR(255) NOT NULL,
                photo VARCHAR(255) DEFAULT 'uploads/default-store-owner.svg',
                status VARCHAR(30) NOT NULL DEFAULT 'Active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)

            # 6. Appointments table
            cur.execute("""
            CREATE TABLE IF NOT EXISTS appointments (
                appointment_id INT AUTO_INCREMENT PRIMARY KEY,
                appointment_number VARCHAR(20) UNIQUE,
                patient_id INT NOT NULL,
                doctor_id INT NOT NULL,
                doctor_name VARCHAR(120) NOT NULL,
                patient_name VARCHAR(100) NOT NULL,
                patient_email VARCHAR(120) NOT NULL,
                patient_mobile VARCHAR(20) NOT NULL,
                appointment_type VARCHAR(50) NOT NULL DEFAULT 'New Appointment',
                appointment_date DATE NOT NULL,
                appointment_time TIME NOT NULL,
                description TEXT,
                payment_method VARCHAR(50) DEFAULT 'Online Payment',
                payment_amount DECIMAL(10,2) NOT NULL DEFAULT 0.00,
                payment_status VARCHAR(30) DEFAULT 'Pending',
                utr_id VARCHAR(100) NULL,
                upi_transaction_id VARCHAR(120) NULL,
                payment_screenshot VARCHAR(255) NULL,
                payment_screenshot_hash VARCHAR(64) NULL,
                payment_verification_note VARCHAR(255) NULL,
                status VARCHAR(30) DEFAULT 'Pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_app_patient (patient_id),
                INDEX idx_app_doctor (doctor_id)
            )
            """)
            _ensure_column(cur, "appointments", "utr_id", "VARCHAR(100) NULL")
            _ensure_column(cur, "appointments", "upi_transaction_id", "VARCHAR(120) NULL")
            _ensure_column(cur, "appointments", "payment_screenshot", "VARCHAR(255) NULL")
            _ensure_column(cur, "appointments", "payment_screenshot_hash", "VARCHAR(64) NULL")
            _ensure_column(cur, "appointments", "payment_verification_note", "VARCHAR(255) NULL")

            # 7. Appointment Reviews
            cur.execute("""
            CREATE TABLE IF NOT EXISTS appointment_reviews (
                review_id INT AUTO_INCREMENT PRIMARY KEY,
                appointment_id INT NOT NULL UNIQUE,
                patient_id INT NOT NULL,
                doctor_id INT NOT NULL,
                rating TINYINT NOT NULL,
                review TEXT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_doctor_reviews (doctor_id),
                INDEX idx_patient_reviews (patient_id)
            )
            """)

            # 8. Doctor Leave Requests
            cur.execute("""
            CREATE TABLE IF NOT EXISTS doctor_leave_requests (
                leave_id INT AUTO_INCREMENT PRIMARY KEY,
                doctor_id INT NOT NULL,
                leave_title VARCHAR(100) NOT NULL,
                start_date DATE NOT NULL,
                end_date DATE NOT NULL,
                short_reason VARCHAR(180) NOT NULL,
                leave_application TEXT NOT NULL,
                status VARCHAR(30) NOT NULL DEFAULT 'Pending',
                admin_note VARCHAR(255) NULL,
                reviewed_at DATETIME NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_doc_leave (doctor_id)
            )
            """)

            # 9. Lab Assistant Leave Requests
            cur.execute("""
            CREATE TABLE IF NOT EXISTS lab_assistant_leave_requests (
                leave_id INT AUTO_INCREMENT PRIMARY KEY,
                lab_assistant_id INT NOT NULL,
                leave_title VARCHAR(100) NOT NULL,
                start_date DATE NOT NULL,
                end_date DATE NOT NULL,
                short_reason VARCHAR(180) NOT NULL,
                leave_application TEXT NOT NULL,
                status VARCHAR(30) NOT NULL DEFAULT 'Pending',
                admin_note VARCHAR(255) NULL,
                reviewed_at DATETIME NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_lab_leave (lab_assistant_id)
            )
            """)

            # 10. Medicine Add Table
            cur.execute("""
            CREATE TABLE IF NOT EXISTS medicine_add (
                medicine_id INT AUTO_INCREMENT PRIMARY KEY,
                store_owner_id INT NOT NULL,
                medicine_name VARCHAR(150) NOT NULL,
                category VARCHAR(100) NOT NULL DEFAULT 'General Medicine',
                company_name VARCHAR(150) DEFAULT '',
                medicine_image VARCHAR(255) DEFAULT 'uploads/default-medicine.svg',
                price DECIMAL(10,2) NOT NULL DEFAULT 0.00,
                stock_quantity INT NOT NULL DEFAULT 0,
                low_stock_limit INT NOT NULL DEFAULT 10,
                status VARCHAR(30) NOT NULL DEFAULT 'Available',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_medicine_add_owner (store_owner_id),
                INDEX idx_medicine_add_status (status)
            )
            """)

            # 11. Medicine Orders & Items & Bills & Prescriptions
            cur.execute("""
            CREATE TABLE IF NOT EXISTS medicine_orders (
                order_id INT AUTO_INCREMENT PRIMARY KEY,
                order_number VARCHAR(30) UNIQUE NOT NULL,
                store_owner_id INT NOT NULL,
                patient_id INT NULL,
                patient_name VARCHAR(120) NOT NULL,
                patient_mobile VARCHAR(20) DEFAULT '',
                total_amount DECIMAL(10,2) NOT NULL DEFAULT 0.00,
                payment_status VARCHAR(30) NOT NULL DEFAULT 'Pending',
                order_status VARCHAR(30) NOT NULL DEFAULT 'Pending',
                order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                delivery_address VARCHAR(500) DEFAULT '',
                payment_method VARCHAR(50) DEFAULT 'Online Payment',
                INDEX idx_medicine_orders_owner (store_owner_id),
                INDEX idx_medicine_orders_patient (patient_id),
                INDEX idx_medicine_orders_status (order_status)
            )
            """)

            cur.execute("""
            CREATE TABLE IF NOT EXISTS medicine_order_items (
                order_item_id INT AUTO_INCREMENT PRIMARY KEY,
                order_id INT NOT NULL,
                medicine_id INT NULL,
                medicine_name VARCHAR(150) NOT NULL,
                quantity INT NOT NULL DEFAULT 1,
                price DECIMAL(10,2) NOT NULL DEFAULT 0.00,
                line_total DECIMAL(10,2) NOT NULL DEFAULT 0.00,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_order_items_order (order_id),
                INDEX idx_order_items_medicine (medicine_id)
            )
            """)

            cur.execute("""
            CREATE TABLE IF NOT EXISTS medicine_order_bills (
                bill_id INT AUTO_INCREMENT PRIMARY KEY,
                order_id INT NOT NULL UNIQUE,
                patient_id INT NULL,
                store_owner_id INT NOT NULL,
                bill_file VARCHAR(255) NOT NULL,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_bill_order (order_id)
            )
            """)

            cur.execute("""
            CREATE TABLE IF NOT EXISTS medicine_prescriptions (
                prescription_id INT AUTO_INCREMENT PRIMARY KEY,
                patient_id INT NOT NULL,
                file_path VARCHAR(255) NOT NULL,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_prescr_patient (patient_id)
            )
            """)

            # 12. Lab Test Catalog, Bookings, Report Types, Reports
            cur.execute("""
            CREATE TABLE IF NOT EXISTS lab_test_catalog (
                test_id INT AUTO_INCREMENT PRIMARY KEY,
                lab_assistant_id INT NOT NULL,
                test_name VARCHAR(150) NOT NULL,
                test_type VARCHAR(30) NOT NULL DEFAULT 'Regular',
                description VARCHAR(500) DEFAULT '',
                test_icon VARCHAR(20) DEFAULT '⚗',
                price DECIMAL(10,2) NOT NULL DEFAULT 0.00,
                status VARCHAR(30) NOT NULL DEFAULT 'Available',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_lab_catalog_assistant (lab_assistant_id),
                INDEX idx_lab_catalog_status (status)
            )
            """)

            cur.execute("""
            CREATE TABLE IF NOT EXISTS lab_test_bookings (
                booking_id INT AUTO_INCREMENT PRIMARY KEY,
                booking_number VARCHAR(30) NULL UNIQUE,
                patient_id INT NOT NULL,
                lab_assistant_id INT NULL,
                patient_name VARCHAR(120) NOT NULL,
                patient_mobile VARCHAR(20) DEFAULT '',
                test_name VARCHAR(150) NOT NULL,
                collection_type VARCHAR(50) NOT NULL DEFAULT 'Lab Collection',
                collection_address VARCHAR(500) DEFAULT '',
                payment_method VARCHAR(50) DEFAULT 'Online Payment',
                test_date DATE NOT NULL,
                test_time TIME NOT NULL,
                payment_amount DECIMAL(10,2) NOT NULL DEFAULT 0.00,
                payment_status VARCHAR(30) NOT NULL DEFAULT 'Pending',
                status VARCHAR(30) NOT NULL DEFAULT 'Pending',
                report_path VARCHAR(255) DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_lab_booking_assistant (lab_assistant_id),
                INDEX idx_lab_booking_patient (patient_id),
                INDEX idx_lab_booking_status (status)
            )
            """)

            cur.execute("""
            CREATE TABLE IF NOT EXISTS lab_report_types (
                report_type_id INT AUTO_INCREMENT PRIMARY KEY,
                lab_assistant_id INT NOT NULL,
                report_type_name VARCHAR(120) NOT NULL,
                description VARCHAR(255) DEFAULT '',
                status VARCHAR(30) NOT NULL DEFAULT 'Active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_lab_report_type_assistant (lab_assistant_id)
            )
            """)

            cur.execute("""
            CREATE TABLE IF NOT EXISTS lab_report_type_seed_log (
                lab_assistant_id INT PRIMARY KEY,
                seeded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)

            cur.execute("""
            CREATE TABLE IF NOT EXISTS lab_test_reports (
                report_id INT AUTO_INCREMENT PRIMARY KEY,
                booking_id INT NOT NULL UNIQUE,
                patient_id INT NOT NULL,
                lab_assistant_id INT NOT NULL,
                report_type_id INT NULL,
                report_type_name VARCHAR(120) NOT NULL DEFAULT 'Laboratory Report',
                report_title VARCHAR(180) NOT NULL,
                report_notes TEXT NULL,
                report_file VARCHAR(255) NOT NULL,
                report_status VARCHAR(30) NOT NULL DEFAULT 'Published',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_lab_report_patient (patient_id),
                INDEX idx_lab_report_assistant (lab_assistant_id)
            )
            """)

            # 13. Patient History & Documents
            cur.execute("""
            CREATE TABLE IF NOT EXISTS patient_history (
                history_id INT AUTO_INCREMENT PRIMARY KEY,
                patient_id INT NOT NULL,
                history_type VARCHAR(50) NOT NULL,
                title VARCHAR(150) NOT NULL,
                details VARCHAR(255) DEFAULT '',
                history_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_pat_history (patient_id)
            )
            """)

            cur.execute("""
            CREATE TABLE IF NOT EXISTS patient_documents (
                document_id INT AUTO_INCREMENT PRIMARY KEY,
                patient_id INT NOT NULL,
                document_name VARCHAR(255) NOT NULL,
                document_type VARCHAR(50) NOT NULL,
                file_path VARCHAR(255) NOT NULL,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_pat_docs (patient_id)
            )
            """)

            # 14. Online Consultations & Messages
            cur.execute("""
            CREATE TABLE IF NOT EXISTS online_consultations (
                consultation_id INT AUTO_INCREMENT PRIMARY KEY,
                patient_id INT NOT NULL,
                doctor_id INT NOT NULL,
                problem TEXT NOT NULL,
                prescription_file VARCHAR(255) NULL,
                status VARCHAR(30) NOT NULL DEFAULT 'Active',
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_oc_patient (patient_id),
                INDEX idx_oc_doctor (doctor_id)
            )
            """)

            cur.execute("""
            CREATE TABLE IF NOT EXISTS online_consultation_messages (
                message_id INT AUTO_INCREMENT PRIMARY KEY,
                consultation_id INT NOT NULL,
                sender_role VARCHAR(20) NOT NULL,
                sender_id INT NOT NULL,
                message_text TEXT NOT NULL,
                attachment VARCHAR(255) NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_ocm_consultation (consultation_id)
            )
            """)

            # 15. Medicine Reminders
            cur.execute("""
            CREATE TABLE IF NOT EXISTS medicine_reminders (
                reminder_id INT AUTO_INCREMENT PRIMARY KEY,
                patient_id INT NOT NULL,
                medicine_name VARCHAR(150) NOT NULL,
                quantity_ml VARCHAR(80) NOT NULL,
                reminder_time TIME NOT NULL,
                reminder_days VARCHAR(120) NOT NULL,
                is_active TINYINT(1) NOT NULL DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_med_rem_patient (patient_id)
            )
            """)

    finally:
        conn.close()
