"""Dean of Students Impact Dashboard server for local development and Render deployment.

Sprint 2 adds role-based access:
  Admin        can upload every file type, load sample data, clear data, and manage users
  Contributor  can upload and remove Service Records for their own unit only
  Viewer       can only look at the dashboard and export reports
Sprint 3: users are saved in a SQLite database (dashboard.db), so they stay after a restart.
Passwords are stored as salted PBKDF2 hashes, not plain text.
Shared data: service records, student attributes, enrollment, and the upload history are also saved
in dashboard.db, so every user on every device sees the same dashboard (like a shared drive).
"""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from http.cookies import SimpleCookie
from urllib.parse import urlparse
import json, os, re, secrets, threading, sqlite3, hashlib, hmac, datetime

ROOT = Path(__file__).resolve().parents[2] / "frontend"
DB_PATH = Path(os.environ.get("DB_PATH", Path(__file__).resolve().parent / "dashboard.db"))
os.chdir(ROOT)

DEMO_PASSWORD = "Retriever2026!"
ROLES = ("Admin", "Contributor", "Viewer")
UNITS = ("Retriever Essentials", "Retriever CARE", "Off-Campus Student Services",
         "Mosaic Center", "Pride Center", "Graduate Student Life", "Student Organizations")
EMAIL_RE = re.compile(r"^[^@\s]+@umbc\.edu$")
MIN_PASSWORD, MAX_PASSWORD = 8, 30

def hash_password(pw, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 100_000).hex()
    return f"{salt}${digest}"

def check_password(pw, stored):
    salt = stored.split("$", 1)[0]
    return hmac.compare_digest(hash_password(pw, salt), stored)

def _user(name, title, role, unit, status="Active", password=DEMO_PASSWORD):
    return {"name": name, "title": title, "role": role, "unit": unit, "status": status, "password": hash_password(password)}

# Demo accounts (fictional people). All use the demo password.
USERS = {
    "staff@umbc.edu":      _user("Demo Admin", "Dean of Students Office", "Admin", "All units"),
    "essentials@umbc.edu": _user("Demo Contributor", "Assistant Director", "Contributor", "Retriever Essentials"),
    "care@umbc.edu":       _user("Demo Case Manager", "Case Manager", "Contributor", "Retriever CARE"),
    "viewer@umbc.edu":     _user("Demo Viewer", "Director", "Viewer", "All units"),
}
SESSIONS = {}          # session id -> email (sign in again after a restart)
LOCK = threading.Lock()
FIELDS = ("name", "title", "role", "unit", "status", "password")


def db():
    return sqlite3.connect(DB_PATH)

def save_user(email):
    u = USERS[email]
    with db() as con:
        con.execute("INSERT OR REPLACE INTO users (email, name, title, role, unit, status, password) VALUES (?,?,?,?,?,?,?)",
                    (email, *[u[f] for f in FIELDS]))

def delete_user(email):
    with db() as con:
        con.execute("DELETE FROM users WHERE email = ?", (email,))

def init_db():
    """Create the users table. Add the demo accounts the first time. Then load all users."""
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users (
            email TEXT PRIMARY KEY, name TEXT NOT NULL, title TEXT, role TEXT NOT NULL,
            unit TEXT NOT NULL, status TEXT NOT NULL, password TEXT NOT NULL)""")
        con.execute("""CREATE TABLE IF NOT EXISTS datasets (
            name TEXT PRIMARY KEY, rows TEXT NOT NULL, updated_at TEXT NOT NULL, updated_by TEXT NOT NULL)""")
        con.execute("""CREATE TABLE IF NOT EXISTS upload_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT NOT NULL, type TEXT, name TEXT,
            records INTEGER, status TEXT, by_email TEXT NOT NULL)""")
        empty = con.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
    if empty:
        for email in USERS: save_user(email)
    with db() as con:
        rows = con.execute("SELECT email, name, title, role, unit, status, password FROM users").fetchall()
    USERS.clear()
    for r in rows: USERS[r[0]] = dict(zip(FIELDS, r[1:]))


DATASETS = ("records", "students", "enrollment")


def load_datasets():
    with db() as con:
        rows = con.execute("SELECT name, rows FROM datasets").fetchall()
    out = {n: [] for n in DATASETS}
    for n, r in rows: out[n] = json.loads(r)
    return out


def save_dataset(name, rows, email):
    with db() as con:
        con.execute("INSERT OR REPLACE INTO datasets (name, rows, updated_at, updated_by) VALUES (?,?,?,?)",
                    (name, json.dumps(rows), datetime.datetime.now().isoformat(timespec="seconds"), email))


def list_history():
    with db() as con:
        rows = con.execute("SELECT id, date, type, name, records, status, by_email FROM upload_history ORDER BY id DESC").fetchall()
    return [dict(zip(("id", "date", "type", "name", "records", "status", "by"), r)) for r in rows]


def check_records_change(me, new_rows):
    """A Contributor may only change rows for their own unit. Other units' rows must stay the same."""
    if me["role"] == "Admin": return True, ""
    if me["role"] != "Contributor": return False, "Viewers can look at the dashboard but cannot change data."
    old = load_datasets()["records"]
    other = lambda rows: sorted(tuple(r) for r in rows if r[1] != me["unit"])
    if other(old) != other(new_rows):
        return False, f"You can only change records for {me['unit']}."
    return True, ""


def public(email):
    u = USERS[email]
    return {"email": email, "name": u["name"], "title": u["title"], "role": u["role"], "unit": u["unit"], "status": u["status"]}


def can(user, action, file_type=None, units=()):
    """Server-side permission rule. Returns (allowed, message)."""
    role = user["role"]
    if role == "Admin":
        return True, ""
    if role == "Viewer":
        return False, "Viewers can look at the dashboard but cannot change data."
    # Contributor
    if action == "upload" and file_type == "records":
        other = sorted(set(units) - {user["unit"]})
        if other:
            return False, f"You can only upload records for {user['unit']}. This file also has: {', '.join(other)}."
        return True, ""
    if action == "clear_unit":
        return True, ""
    if action == "upload":
        return False, "Only an Admin can upload Student Attributes or Enrollment (they come from Institutional Research)."
    return False, "Only an Admin can do this."


class Handler(SimpleHTTPRequestHandler):
    def _json(self, status, payload, cookie=None):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        if cookie: self.send_header("Set-Cookie", cookie)
        self.end_headers(); self.wfile.write(body)

    def _email(self):
        cookie = SimpleCookie(self.headers.get("Cookie"))
        sid = cookie.get("retriever_session")
        email = SESSIONS.get(sid.value) if sid else None
        return email if email in USERS and USERS[email]["status"] == "Active" else None

    def end_headers(self):
        # Avoid stale JS/CSS while iterating on the prototype.
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.send_header("Pragma", "no-cache")
        super().end_headers()

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/session":
            email = self._email()
            return self._json(200, {"authenticated": bool(email), "user": public(email) if email else None})
        if path in ("/api/data", "/api/history"):
            email = self._email()
            if not email: return self._json(401, {"ok": False, "message": "Please sign in."})
            if path == "/api/data": return self._json(200, {"ok": True, **load_datasets()})
            return self._json(200, {"ok": True, "history": list_history()})
        if path == "/api/users":
            email = self._email()
            if not email: return self._json(401, {"ok": False, "message": "Please sign in."})
            # Everyone signed in can see the user list (read-only). Pending requests are shown only to Admins.
            admin = USERS[email]["role"] == "Admin"
            users = [public(e) for e in USERS if admin or USERS[e]["status"] == "Active"]
            return self._json(200, {"ok": True, "users": users, "roles": ROLES, "units": UNITS})
        return super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length", 0)); raw = self.rfile.read(length)
        try: data = json.loads(raw or b"{}")
        except Exception: return self._json(400, {"ok": False, "message": "Invalid request."})

        if path == "/api/login":
            email = str(data.get("email", "")).strip().lower()
            u = USERS.get(email)
            pw = str(data.get("password", ""))
            if len(pw) > MAX_PASSWORD:
                return self._json(400, {"ok": False, "message": f"Password must be {MAX_PASSWORD} characters or fewer."})
            if not u or not check_password(pw, u["password"]):
                return self._json(401, {"ok": False, "message": "Invalid email or password."})
            if u["status"] != "Active":
                return self._json(403, {"ok": False, "message": "Your access request is waiting for Admin approval."})
            sid = secrets.token_urlsafe(24); SESSIONS[sid] = email
            return self._json(200, {"ok": True, "user": public(email)}, f"retriever_session={sid}; Path=/; HttpOnly; SameSite=Lax")

        if path == "/api/logout":
            cookie = SimpleCookie(self.headers.get("Cookie")); sid = cookie.get("retriever_session")
            if sid: SESSIONS.pop(sid.value, None)
            return self._json(200, {"ok": True}, "retriever_session=; Path=/; Max-Age=0; Expires=Thu, 01 Jan 1970 00:00:00 GMT; HttpOnly; SameSite=Lax")

        if path == "/api/request-access":
            email = str(data.get("email", "")).strip().lower()
            name, unit, pw = str(data.get("name", "")).strip(), data.get("unit"), str(data.get("password", ""))
            if not EMAIL_RE.match(email): return self._json(400, {"ok": False, "message": "Use your @umbc.edu email."})
            if not name: return self._json(400, {"ok": False, "message": "Enter your name."})
            if unit not in UNITS: return self._json(400, {"ok": False, "message": "Choose your unit."})
            if not MIN_PASSWORD <= len(pw) <= MAX_PASSWORD:
                return self._json(400, {"ok": False, "message": f"Password must be {MIN_PASSWORD} to {MAX_PASSWORD} characters."})
            with LOCK:
                if email in USERS: return self._json(409, {"ok": False, "message": "This email already has an account or a request."})
                USERS[email] = _user(name, str(data.get("title", "")).strip(), "Viewer", unit, status="Pending", password=pw)
                save_user(email)
            return self._json(200, {"ok": True, "message": "Request sent. An Admin will approve it."})

        # Everything below needs a signed-in user.
        email = self._email()
        if not email: return self._json(401, {"ok": False, "message": "Please sign in."})
        me = USERS[email]

        if path == "/api/authorize":
            ok, msg = can(me, data.get("action"), data.get("type"), data.get("units") or [])
            return self._json(200 if ok else 403, {"ok": ok, "message": msg})

        if path == "/api/data":
            name, rows = data.get("name"), data.get("rows")
            if name not in DATASETS or not isinstance(rows, list):
                return self._json(400, {"ok": False, "message": "Unknown data set."})
            if name == "records": ok, msg = check_records_change(me, rows)
            else: ok, msg = (me["role"] == "Admin", "Only an Admin can change Student Attributes or Enrollment.")
            if not ok: return self._json(403, {"ok": False, "message": msg})
            with LOCK: save_dataset(name, rows, email)
            return self._json(200, {"ok": True})

        if path == "/api/data/clear":
            if me["role"] != "Admin": return self._json(403, {"ok": False, "message": "Only an Admin can delete all data."})
            with LOCK, db() as con: con.execute("DELETE FROM datasets")
            return self._json(200, {"ok": True})

        if path == "/api/history":
            if me["role"] == "Viewer": return self._json(403, {"ok": False, "message": "Viewers cannot upload."})
            with LOCK, db() as con:
                con.execute("INSERT INTO upload_history (date, type, name, records, status, by_email) VALUES (?,?,?,?,?,?)",
                            (datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), str(data.get("type", ""))[:60],
                             str(data.get("name", ""))[:200], int(data.get("records") or 0), str(data.get("status", ""))[:200], email))
            return self._json(200, {"ok": True, "history": list_history()})

        if path == "/api/history/delete":
            if me["role"] != "Admin": return self._json(403, {"ok": False, "message": "Only an Admin can delete history entries."})
            with LOCK, db() as con: con.execute("DELETE FROM upload_history WHERE id = ?", (int(data.get("id") or 0),))
            return self._json(200, {"ok": True, "history": list_history()})

        if not path.startswith("/api/users"):
            return self._json(404, {"ok": False})
        if me["role"] != "Admin":
            return self._json(403, {"ok": False, "message": "Only an Admin can manage users."})

        target = str(data.get("email", "")).strip().lower()
        role, unit = data.get("role"), data.get("unit")
        with LOCK:
            if path == "/api/users/add":
                if not EMAIL_RE.match(target): return self._json(400, {"ok": False, "message": "Use an @umbc.edu email."})
                if target in USERS: return self._json(409, {"ok": False, "message": "This email already exists."})
                if not str(data.get("name", "")).strip(): return self._json(400, {"ok": False, "message": "Enter a name."})
                if role not in ROLES: return self._json(400, {"ok": False, "message": "Choose a role."})
                if role == "Contributor" and unit not in UNITS: return self._json(400, {"ok": False, "message": "A Contributor needs one unit."})
                USERS[target] = _user(data["name"].strip(), str(data.get("title", "")).strip(), role,
                                      unit if role == "Contributor" else "All units")
                save_user(target)
                return self._json(200, {"ok": True, "message": f"Added {target}. Demo password: {DEMO_PASSWORD}"})
            if target not in USERS: return self._json(404, {"ok": False, "message": "User not found."})
            if target == email: return self._json(400, {"ok": False, "message": "You cannot change or delete your own account here."})
            if path == "/api/users/update":
                if role not in ROLES: return self._json(400, {"ok": False, "message": "Choose a role."})
                if role == "Contributor" and unit not in UNITS: return self._json(400, {"ok": False, "message": "A Contributor needs one unit."})
                u = USERS[target]; u["role"] = role; u["unit"] = unit if role == "Contributor" else "All units"; u["status"] = "Active"
                save_user(target)
                return self._json(200, {"ok": True, "message": f"Updated {target}."})
            if path == "/api/users/delete":
                del USERS[target]; delete_user(target)
                for sid in [s for s, e in SESSIONS.items() if e == target]: SESSIONS.pop(sid)
                return self._json(200, {"ok": True, "message": f"Removed {target}."})
        return self._json(404, {"ok": False})


def get_port():
    # Render provides PORT. Locally, use 8000 unless the user overrides it.
    try:
        return int(os.environ.get("PORT", "8000"))
    except ValueError:
        return 8000

if __name__ == "__main__":
    port = get_port()
    init_db()
    print("=" * 58)
    print("Dean of Students Impact Dashboard server is running")
    print(f"Local URL: http://127.0.0.1:{port}")
    print(f"Demo password for all accounts: {DEMO_PASSWORD}")
    print(f"User database: {DB_PATH}")
    for e, u in USERS.items(): print(f"  {u['role']:<12} {e}  ({u['unit']})")
    print("Press Ctrl+C to stop the server.")
    print("=" * 58)
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
