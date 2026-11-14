

from .database import get_connection


def create_user(
    email,
    password_hash,
    role_name="Viewer",
    name="",
    title="",
    unit_name=None,
    active=1
):
    email = email.strip().lower()

    with get_connection() as conn:
        role = conn.execute(
            "SELECT role_id FROM roles WHERE role_name = ?",
            (role_name,)
        ).fetchone()

        if role is None:
            raise ValueError("Unknown role: " + role_name)

        unit_id = None

        if unit_name and unit_name != "All units":
            unit = conn.execute(
                "SELECT unit_id FROM units WHERE unit_name = ?",
                (unit_name,)
            ).fetchone()

            if unit is None:
                raise ValueError("Unknown unit: " + unit_name)

            unit_id = unit["unit_id"]

        cursor = conn.execute(
            """
            INSERT INTO users
                (email, password_hash, name, title, unit_id, active)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (email, password_hash, name, title, unit_id, active)
        )

        user_id = cursor.lastrowid

        conn.execute(
            "INSERT INTO user_roles (user_id, role_id) VALUES (?, ?)",
            (user_id, role["role_id"])
        )

        return user_id


def get_user_by_email(email):
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT u.user_id, u.email, u.password_hash, u.active,
                   u.name, u.title, u.unit_id, un.unit_name, r.role_name
            FROM users u
            LEFT JOIN user_roles ur ON u.user_id = ur.user_id
            LEFT JOIN roles r ON ur.role_id = r.role_id
            LEFT JOIN units un ON u.unit_id = un.unit_id
            WHERE lower(u.email) = ?
            """,
            (email.strip().lower(),)
        ).fetchone()

        return dict(row) if row else None


def get_all_users():
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT u.user_id, u.email, u.name, u.title, u.active,
                   u.unit_id, un.unit_name, r.role_name
            FROM users u
            LEFT JOIN user_roles ur ON u.user_id = ur.user_id
            LEFT JOIN roles r ON ur.role_id = r.role_id
            LEFT JOIN units un ON u.unit_id = un.unit_id
            ORDER BY u.email
            """
        ).fetchall()

        return [dict(row) for row in rows]


def update_user(user_id, name, title, role_name, unit_name, active=1):
    with get_connection() as conn:
        role = conn.execute(
            "SELECT role_id FROM roles WHERE role_name = ?",
            (role_name,)
        ).fetchone()

        if role is None:
            raise ValueError("Unknown role: " + role_name)

        unit_id = None

        if unit_name and unit_name != "All units":
            unit = conn.execute(
                "SELECT unit_id FROM units WHERE unit_name = ?",
                (unit_name,)
            ).fetchone()

            if unit is None:
                raise ValueError("Unknown unit: " + unit_name)

            unit_id = unit["unit_id"]

        conn.execute(
            """
            UPDATE users
            SET name = ?, title = ?, unit_id = ?, active = ?
            WHERE user_id = ?
            """,
            (name, title, unit_id, active, user_id)
        )

        conn.execute(
            "DELETE FROM user_roles WHERE user_id = ?",
            (user_id,)
        )

        conn.execute(
            "INSERT INTO user_roles (user_id, role_id) VALUES (?, ?)",
            (user_id, role["role_id"])
        )


def set_user_active(user_id, active):
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET active = ? WHERE user_id = ?",
            (active, user_id)
        )


def delete_user(user_id):
    with get_connection() as conn:
        conn.execute(
            "DELETE FROM users WHERE user_id = ?",
            (user_id,)
        )


def get_unit_id(unit_name):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT unit_id FROM units WHERE unit_name = ?",
            (unit_name,)
        ).fetchone()

        return row["unit_id"] if row else None


def get_units():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT unit_name FROM units ORDER BY unit_name"
        ).fetchall()

        return [row["unit_name"] for row in rows]


def add_audit_log(user_id, action):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO audit_logs (user_id, action) VALUES (?, ?)",
            (user_id, action)
        )


def get_unique_students_by_unit():
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT u.unit_name,
                   COUNT(DISTINCT s.student_key) AS total_students
            FROM service_records s
            JOIN units u ON u.unit_id = s.unit_id
            GROUP BY u.unit_id, u.unit_name
            ORDER BY u.unit_name
            """
        ).fetchall()

        return [dict(row) for row in rows]


def get_reach_by_semester(unit_name=None):
    sql = """
        SELECT sr.term,
               COUNT(DISTINCT sr.student_key) AS unique_students
        FROM service_records sr
        JOIN units u ON u.unit_id = sr.unit_id
    """

    params = []

    if unit_name and unit_name != "All":
        sql += " WHERE u.unit_name = ?"
        params.append(unit_name)

    sql += " GROUP BY sr.term ORDER BY sr.term"

    with get_connection() as conn:
        rows = conn.execute(sql, params).fetchall()

        return [dict(row) for row in rows]
