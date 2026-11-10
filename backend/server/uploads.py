import csv
from pathlib import Path
from .database import get_connection

def read_csv(path, required_columns):
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"CSV not found: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError(f"{path.name} has no header.")
        missing = set(required_columns) - set(reader.fieldnames)
        if missing:
            raise ValueError(f"Missing columns in {path.name}: {sorted(missing)}")
        return list(reader)

def record_upload(conn, uploaded_by, path, count):
    conn.execute("""
        INSERT INTO upload_history
        (uploaded_by, filename, status, rows_imported)
        VALUES (?, ?, 'Success', ?)
    """, (uploaded_by, Path(path).name, count))

def import_students(path, uploaded_by=None):
    cols = ["Student_Key", "Level", "College", "First_Gen", "Pell_Eligible",
            "Race_Ethnicity", "Residency", "Transfer"]
    rows = read_csv(path, cols)
    with get_connection() as conn:
        for r in rows:
            conn.execute("""
                INSERT INTO students
                (student_key, level, college, first_gen, pell_eligible,
                 race_ethnicity, residency, transfer)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(student_key) DO UPDATE SET
                level=excluded.level, college=excluded.college,
                first_gen=excluded.first_gen, pell_eligible=excluded.pell_eligible,
                race_ethnicity=excluded.race_ethnicity,
                residency=excluded.residency, transfer=excluded.transfer
            """, tuple(r[c].strip() for c in cols))
        record_upload(conn, uploaded_by, path, len(rows))
    return len(rows)

def import_service_records(path, uploaded_by=None):
    cols = ["Student_Key", "Unit", "Date", "Activity_Type"]
    rows = read_csv(path, cols)
    with get_connection() as conn:
        for r in rows:
            key, unit, date, activity = (r[c].strip() for c in cols)
            conn.execute(
                "INSERT OR IGNORE INTO students (student_key) VALUES (?)", (key,)
            )
            conn.execute(
                "INSERT OR IGNORE INTO units (unit_name) VALUES (?)", (unit,)
            )
            unit_id = conn.execute(
                "SELECT unit_id FROM units WHERE unit_name = ?", (unit,)
            ).fetchone()["unit_id"]
            conn.execute("""
                INSERT INTO service_records
                (student_key, unit_id, service_date, activity_type)
                VALUES (?, ?, ?, ?)
            """, (key, unit_id, date, activity))
        record_upload(conn, uploaded_by, path, len(rows))
    return len(rows)

def import_enrollment(path, uploaded_by=None):
    cols = ["Term", "Dimension", "Group", "Enrolled"]
    rows = read_csv(path, cols)
    with get_connection() as conn:
        for r in rows:
            conn.execute("""
                INSERT INTO enrollment (term, dimension, group_name, enrolled)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(term, dimension, group_name)
                DO UPDATE SET enrolled=excluded.enrolled
            """, (r["Term"].strip(), r["Dimension"].strip(),
                  r["Group"].strip(), int(r["Enrolled"])))
        record_upload(conn, uploaded_by, path, len(rows))
    return len(rows)

def import_all(service_csv, students_csv, enrollment_csv, uploaded_by=None):
    return {
        "students": import_students(students_csv, uploaded_by),
        "service_records": import_service_records(service_csv, uploaded_by),
        "enrollment": import_enrollment(enrollment_csv, uploaded_by)
    }


