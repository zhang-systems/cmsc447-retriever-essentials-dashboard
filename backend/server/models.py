from .database import get_connection

def create_user(email, password_hash, role_name="Viewer"):
    email = email.strip().lower()
    with get_connection() as conn:
        role = conn.execute(
            "SELECT role_id FROM roles WHERE role_name = ?", (role_name,)
        ).fetchone()
        if role is None:
            raise ValueError("Unknown role: " + role_name)
        cur = conn.execute(
            "INSERT INTO users (email, password_hash) VALUES (?, ?)",
            (email, password_hash)
        )
        user_id = cur.lastrowid
        conn.execute(
            "INSERT INTO user_roles (user_id, role_id) VALUES (?, ?)",
            (user_id, role["role_id"])
        )
        return user_id

def get_user_by_email(email):
    with get_connection() as conn:
        row = conn.execute("""
            SELECT u.user_id, u.email, u.password_hash, u.active, r.role_name
            FROM users u
            LEFT JOIN user_roles ur ON ur.user_id = u.user_id
            LEFT JOIN roles r ON r.role_id = ur.role_id
            WHERE lower(u.email) = ?
        """, (email.strip().lower(),)).fetchone()
        return dict(row) if row else None

def add_audit_log(user_id, action):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO audit_logs (user_id, action) VALUES (?, ?)",
            (user_id, action)
        )

def get_unique_students_by_unit():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT u.unit_name, COUNT(DISTINCT s.student_key) AS total_students
            FROM service_records s
            JOIN units u ON u.unit_id = s.unit_id
            GROUP BY u.unit_id, u.unit_name
            ORDER BY u.unit_name
        """).fetchall()
        return [dict(row) for row in rows]

def get_reach_by_semester(unit_name=None):
    sql = """
        SELECT sr.term, COUNT(DISTINCT sr.student_key) AS unique_students
        FROM service_records sr
        JOIN units u ON u.unit_id = sr.unit_id
    """
    params = []
    if unit_name and unit_name != "All":
        sql += " WHERE u.unit_name = ?"
        params.append(unit_name)
    sql += " GROUP BY sr.term ORDER BY sr.term"
    with get_connection() as conn:
        return [dict(row) for row in conn.execute(sql, params).fetchall()]
