PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS roles (
    role_id INTEGER PRIMARY KEY AUTOINCREMENT,
    role_name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS user_roles (
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    role_id INTEGER NOT NULL REFERENCES roles(role_id),
    PRIMARY KEY (user_id, role_id)
);
CREATE TABLE IF NOT EXISTS units (
    unit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    unit_name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS students (
    student_key TEXT PRIMARY KEY,
    level TEXT,
    college TEXT,
    first_gen TEXT,
    pell_eligible TEXT,
    race_ethnicity TEXT,
    residency TEXT,
    transfer TEXT
);
CREATE TABLE IF NOT EXISTS service_records (
    record_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_key TEXT NOT NULL REFERENCES students(student_key),
    unit_id INTEGER NOT NULL REFERENCES units(unit_id),
    service_date TEXT NOT NULL,
    activity_type TEXT,
    term TEXT
);
CREATE TABLE IF NOT EXISTS enrollment (
    enrollment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    term TEXT NOT NULL,
    dimension TEXT NOT NULL,
    group_name TEXT NOT NULL,
    enrolled INTEGER NOT NULL CHECK (enrolled >= 0),
    UNIQUE (term, dimension, group_name)
);
CREATE TABLE IF NOT EXISTS upload_history (
    upload_id INTEGER PRIMARY KEY AUTOINCREMENT,
    uploaded_by INTEGER REFERENCES users(user_id),
    filename TEXT NOT NULL,
    upload_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status TEXT NOT NULL,
    rows_imported INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS audit_logs (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(user_id),
    action TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_service_date ON service_records(service_date);
CREATE INDEX IF NOT EXISTS idx_service_term ON service_records(term);
CREATE INDEX IF NOT EXISTS idx_service_unit ON service_records(unit_id);
CREATE INDEX IF NOT EXISTS idx_service_student ON service_records(student_key);
CREATE INDEX IF NOT EXISTS idx_enrollment_term ON enrollment(term);
