-- DEFAULT PROFILE LOGO
-- All roles use uploads/smart-ehealth-logo.png when a profile photo is not set.

-- PURPOSE: Base database schema for the Smart E-Health Platform.
-- The tables below store patient, doctor and admin accounts.
-- CREATE TABLE IF NOT EXISTS prevents an existing table from being overwritten.
-- PATIENTS: login/signup/profile information for patient users.
CREATE TABLE IF NOT EXISTS patients (
    patient_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    mobile VARCHAR(15) NOT NULL,
    password VARCHAR(255) NOT NULL,
    photo VARCHAR(255) DEFAULT 'uploads/smart-ehealth-logo.png',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- DOCTORS: doctor profile, specialization, fee and clinic information.
CREATE TABLE IF NOT EXISTS doctors (
    doctor_id INT AUTO_INCREMENT PRIMARY KEY,
    doctor_name VARCHAR(120) NOT NULL,
    specialization VARCHAR(120) NOT NULL,
    qualification VARCHAR(150) NOT NULL,
    experience_years INT NOT NULL DEFAULT 0,
    rating DECIMAL(2,1) NOT NULL DEFAULT 4.5,
    fee DECIMAL(10,2) NOT NULL DEFAULT 500.00,
    languages VARCHAR(150) DEFAULT 'Hindi, English',
    short_info VARCHAR(255) NOT NULL,
    full_info TEXT NOT NULL,
    clinic_address VARCHAR(255) NOT NULL,
    photo VARCHAR(255) DEFAULT 'uploads/default-doctor.svg',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ADMINS: administrator accounts used for admin login.
CREATE TABLE IF NOT EXISTS admins (
    admin_id INT AUTO_INCREMENT PRIMARY KEY,
    admin_name VARCHAR(120) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    mobile VARCHAR(20) NULL,
    password VARCHAR(255) NOT NULL,
    photo VARCHAR(255) DEFAULT 'uploads/default-admin.svg',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Default admin account seed: inserts the initial admin only if the email does not already exist.
-- Email: admin@smarthealth.com
-- Password: admin123
INSERT INTO admins (admin_name, email, mobile, password)
SELECT 'Main Admin', 'admin@smarthealth.com', '9999999999', '$2y$12$8.ON09llum4wWi1LBk85/uLJlMrbm85i7lNl0Hmi1Rd/9iK9Exrei'
WHERE NOT EXISTS (SELECT 1 FROM admins WHERE email = 'admin@smarthealth.com');

-- Development/debug query: displays all patient rows in phpMyAdmin/MySQL client.
select * from patients;

-- ============================================================
-- PATIENT HISTORY
-- ============================================================
-- Stores appointment, lab, medicine and online chat history.
CREATE TABLE IF NOT EXISTS patient_history (
    history_id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT NOT NULL,
    history_type VARCHAR(50) NOT NULL,
    title VARCHAR(150) NOT NULL,
    details VARCHAR(255) DEFAULT '',
    history_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
        ON DELETE CASCADE
);

-- ============================================================
-- PATIENT DIGITAL DOCUMENTS
-- ============================================================
-- Stores the file name and path of reports, bills and other
-- hospital documents uploaded by the patient.
CREATE TABLE IF NOT EXISTS patient_documents (
    document_id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT NOT NULL,
    document_name VARCHAR(255) NOT NULL,
    document_type VARCHAR(50) NOT NULL,
    file_path VARCHAR(255) NOT NULL,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
        ON DELETE CASCADE
);

-- ============================================================
-- LAB TEST CATALOG
-- ============================================================
-- Lab assistants manage these tests. Patients see all Available tests.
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
);

-- ============================================================
-- LAB TEST BOOKINGS
-- ============================================================
-- Stores patient lab test bookings and the status updated by the lab assistant.
CREATE TABLE IF NOT EXISTS lab_test_bookings (
    booking_id INT AUTO_INCREMENT PRIMARY KEY,
    booking_number VARCHAR(30) UNIQUE NOT NULL,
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
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE,
    FOREIGN KEY (lab_assistant_id) REFERENCES lab_assistants(lab_assistant_id) ON DELETE SET NULL
);

-- ============================================================
-- APPOINTMENTS
-- ============================================================
-- Stores patient doctor appointment bookings.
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
    status VARCHAR(30) DEFAULT 'Pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE,
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id) ON DELETE CASCADE
);


-- ============================================================
-- ADMIN STAFF ACCOUNTS
-- These columns allow the admin-created doctor account to log in.
-- The ALTER statements are intended to be run once on an existing database.
-- ============================================================
ALTER TABLE doctors
    ADD COLUMN email VARCHAR(120) NULL AFTER doctor_name,
    ADD COLUMN password VARCHAR(255) NULL AFTER email,
    ADD COLUMN status VARCHAR(30) NOT NULL DEFAULT 'Active' AFTER clinic_address;

-- Doctor profile photo. Default logo is used until doctor uploads a photo.
ALTER TABLE doctors ADD COLUMN photo VARCHAR(255) NOT NULL DEFAULT 'uploads/smart-ehealth-logo.png' AFTER clinic_address;

-- Keep doctor emails unique. NULL is allowed for old doctor records.
ALTER TABLE doctors ADD UNIQUE KEY unique_doctor_email (email);

-- Lab assistants created by the admin.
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
);

-- Medical store owners created by the admin.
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
);

-- ============================================================
-- MEDICAL STORE MANAGEMENT
-- ============================================================
-- Stores medicines managed by a medical store owner.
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
    FOREIGN KEY (store_owner_id) REFERENCES medicine_store_owners(store_owner_id) ON DELETE CASCADE
);

-- Stores medicine orders handled by medical store owners.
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
    FOREIGN KEY (store_owner_id) REFERENCES medicine_store_owners(store_owner_id) ON DELETE CASCADE,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE SET NULL
);

-- Individual medicines inside each patient order.
CREATE TABLE IF NOT EXISTS medicine_order_items (
    order_item_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    medicine_id INT NULL,
    medicine_name VARCHAR(150) NOT NULL,
    quantity INT NOT NULL DEFAULT 1,
    price DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    line_total DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (order_id) REFERENCES medicine_orders(order_id) ON DELETE CASCADE,
    FOREIGN KEY (medicine_id) REFERENCES medicine_add(medicine_id) ON DELETE SET NULL
);

-- Stores the medicine bill uploaded by the medical store owner after delivery.
CREATE TABLE IF NOT EXISTS medicine_order_bills (
    bill_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL UNIQUE,
    patient_id INT NULL,
    store_owner_id INT NOT NULL,
    bill_file VARCHAR(255) NOT NULL,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (order_id) REFERENCES medicine_orders(order_id) ON DELETE CASCADE
);

-- ============================================================
-- DOCTOR PROFILE
-- ============================================================
-- Doctor profile and update page use the existing doctors table.
-- No extra table is required for this feature.

-- ============================================================
-- DOCTOR AVAILABILITY AND LEAVE APPLICATIONS
-- ============================================================
ALTER TABLE doctors ADD COLUMN availability_status VARCHAR(30) NOT NULL DEFAULT 'Available';
ALTER TABLE doctors ADD COLUMN availability_reason VARCHAR(180) NULL;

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
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id) ON DELETE CASCADE
);

-- Lab assistant leave applications are stored for the same admin Leave Applications page.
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
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- Lab assistant profile photo for the default logo / uploaded profile image.
ALTER TABLE lab_assistants ADD COLUMN photo VARCHAR(255) DEFAULT 'uploads/default-lab-assistant.svg' AFTER qualification;

-- Report types are managed by the lab assistant and used when publishing a report.
CREATE TABLE IF NOT EXISTS lab_report_types (
    report_type_id INT AUTO_INCREMENT PRIMARY KEY,
    lab_assistant_id INT NOT NULL,
    report_type_name VARCHAR(120) NOT NULL,
    description VARCHAR(255) DEFAULT '',
    status VARCHAR(30) NOT NULL DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_lab_report_type_assistant (lab_assistant_id),
    INDEX idx_lab_report_type_status (status)
);

-- Prevent default report types from being recreated after the lab assistant deletes them all.
CREATE TABLE IF NOT EXISTS lab_report_type_seed_log (
    lab_assistant_id INT PRIMARY KEY,
    seeded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Current laboratory report for each booking.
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
    INDEX idx_lab_report_assistant (lab_assistant_id),
    FOREIGN KEY (booking_id) REFERENCES lab_test_bookings(booking_id) ON DELETE CASCADE
);

-- Stores uploaded patient prescriptions for medicine requests.
CREATE TABLE IF NOT EXISTS medicine_prescriptions (
    prescription_id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT NOT NULL,
    file_path VARCHAR(255) NOT NULL,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE
);

-- Optional medicine order delivery/payment fields used by the patient checkout.
-- For an already-created database, medicine-checkout.php also creates these fields when needed.

-- ============================================================
-- ONLINE CONSULTATION CHAT
-- ============================================================
-- One consultation connects exactly one patient with one selected doctor.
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
    INDEX idx_oc_doctor (doctor_id),
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE,
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS online_consultation_messages (
    message_id INT AUTO_INCREMENT PRIMARY KEY,
    consultation_id INT NOT NULL,
    sender_role VARCHAR(20) NOT NULL,
    sender_id INT NOT NULL,
    message_text TEXT NOT NULL,
    attachment VARCHAR(255) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_ocm_consultation (consultation_id),
    FOREIGN KEY (consultation_id) REFERENCES online_consultations(consultation_id) ON DELETE CASCADE
);
