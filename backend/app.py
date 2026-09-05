"""
Retriever Essentials Dashboard - Backend

What this file does:
1. Accepts a CSV file upload from a department director
2. Checks the file for student names/IDs (privacy protection - FERPA)
3. Rejects the file if it has any personal info
4. If clean, saves the rows into a database
5. Lets the dashboard ask for data (all departments, or just one)

How to run this locally:
    python app.py
Then visit http://127.0.0.1:5000 in a browser — you should see {"status": "ok"}.

How this runs when deployed (e.g. on Render):
Render assigns a random port and expects the app to listen on 0.0.0.0
at that port, not on 127.0.0.1:5000. See the bottom of this file for
how we handle both cases with one line of code.
"""
from flask import Flask, request, jsonify
from flask_cors import CORS
import pandas as pd
import sqlite3
import os

app = Flask(__name__)
CORS(app)  # allows the smoke test web page and prototype (opened as local files) to call this API

# Where our database file lives (same folder as this script)
DB_PATH = os.path.join(os.path.dirname(__file__), "data.db")

# If a CSV has any column named one of these (lowercase), we reject it.
# This is our privacy check - we never want to store student names/IDs.
PII_COLUMNS = ["student name", "student id", "name", "id", "email", "ssn"]

# Every CSV must have exactly these columns, or we reject it.
REQUIRED_COLUMNS = ["Department", "Date", "Service Type", "Count", "Food Weight"]


def init_db():
    """Create the database table if it doesn't exist yet. Runs once at startup."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS service_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            department TEXT NOT NULL,
            date TEXT NOT NULL,
            service_type TEXT NOT NULL,
            count INTEGER NOT NULL,
            food_weight REAL NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def contains_pii(columns):
    """
    Look at the CSV's column names and check if any of them look like
    they hold personal info (student name, ID, email, etc).
    Returns the bad column name if found, or None if the file is clean.
    """
    lowered = [c.strip().lower() for c in columns]
    for pii_col in PII_COLUMNS:
        if pii_col in lowered:
            return pii_col
    return None


# ============================================================
# ROUTE: POST /upload
# Called by the prototype's Upload screen (Screen 3).
# The frontend sends the raw CSV as multipart form-data under
# the field name "file". This function decides whether to store
# it (200 response) or reject it (400 response), and either way
# the frontend uses this response to decide which screen to show
# next (4a "Rejected" or 4b "Success").
# ============================================================
@app.route("/upload", methods=["POST"])
def upload_csv():
    """
    Handles a CSV upload from the frontend.
    Flow: read file -> check for PII -> check required columns -> save rows.
    """
    # Make sure a file was actually sent
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]

    # Try to read the CSV into a table (pandas DataFrame)
    try:
        df = pd.read_csv(file)
    except Exception as e:
        return jsonify({"error": f"Could not read CSV: {str(e)}"}), 400

    # Step 1: privacy check - block the file if it has student info.
    # This is the FERPA requirement from the SRS made real: a file with
    # a name/ID/email column never even reaches the database.
    bad_col = contains_pii(df.columns)
    if bad_col:
        return jsonify({
            "status": "rejected",
            "reason": f"File contains a '{bad_col}' column. Remove personal identifiers and re-upload."
        }), 400

    # Step 2: make sure the file has the columns we expect
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        return jsonify({
            "status": "rejected",
            "reason": f"Missing required columns: {', '.join(missing)}"
        }), 400

    # Step 3: file is clean - save every row into the database
    conn = sqlite3.connect(DB_PATH)
    rows_inserted = 0
    for _, row in df.iterrows():
        conn.execute(
            "INSERT INTO service_records (department, date, service_type, count, food_weight) VALUES (?, ?, ?, ?, ?)",
            (row["Department"], row["Date"], row["Service Type"], int(row["Count"]), float(row["Food Weight"]))
        )
        rows_inserted += 1
    conn.commit()
    conn.close()

    # Tell the frontend how many rows were saved (used on the "Upload success" screen)
    return jsonify({
        "status": "success",
        "rows_uploaded": rows_inserted
    }), 200


# ============================================================
# ROUTE: GET /data
# Called by the prototype's Dashboard screen (Screen 6) to load
# real numbers for the summary cards and the service-type chart.
#
# Response shape returned here:
#   {
#     "records": [ {id, department, date, service_type, count, food_weight}, ... ],
#     "summary": {
#        "students_served": <int>,
#        "food_distributed_lbs": <float>,
#        "departments_reporting": <int>
#     }
#   }
# NOTE: the row list is under the "records" key, not "data" — if you're
# wiring a new frontend to this endpoint, read response.records, not
# response.data.
# ============================================================
@app.route("/data", methods=["GET"])
def get_data():
    """
    Returns stored data for the dashboard to display.
    Pass ?department=all to get everything, or ?department=CARE for one department.
    """
    department = request.args.get("department", "all")

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # lets us read rows like dictionaries

    if department == "all":
        rows = conn.execute("SELECT * FROM service_records").fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM service_records WHERE department = ?", (department,)
        ).fetchall()

    conn.close()

    # Convert database rows into plain dictionaries for JSON
    result = [dict(r) for r in rows]

    # Calculate the summary numbers shown on the dashboard's top cards
    total_students = sum(r["count"] for r in result)
    total_food = sum(r["food_weight"] for r in result)
    departments = set(r["department"] for r in result)

    return jsonify({
        "records": result,
        "summary": {
            "students_served": total_students,
            "food_distributed_lbs": total_food,
            "departments_reporting": len(departments)
        }
    })


@app.route("/", methods=["GET"])
def health_check():
    """Simple check to confirm the server is running. Visit / in a browser to test."""
    return jsonify({"status": "ok", "message": "Backend is running"})


# ============================================================
# TEMPORARY ROUTE: GET /reset-db
#
# Why this exists: while testing, we uploaded the same sample CSVs
# multiple times, so the database filled up with duplicate/mixed
# test data (multiple departments, inconsistent service type names
# like "SNAP" vs "SNAP Assistance"). This route wipes that test data
# so we can start clean with one final, consistent test upload.
#
# How to use it: after deploying this version, visit
#   <your-backend-url>/reset-db
# once in a browser. You should see {"status": "ok", "message": "Database cleared"}.
#
# IMPORTANT — remove before final submission:
# This route has no password/login check, so anyone who knows the URL
# could wipe the database. It's fine to keep during development, but
# delete this whole route (and redeploy) once we're done testing.
# ============================================================
@app.route("/reset-db", methods=["GET"])
def reset_db():
    conn = sqlite3.connect(DB_PATH)

    # Remove every row from the table, but keep the table itself
    # (its columns/structure stay the same — only the data is gone).
    conn.execute("DELETE FROM service_records")

    # Reset the auto-increment counter so the next row inserted
    # starts back at id = 1, instead of continuing from wherever
    # the old test data left off (e.g. id 64, 65, ...).
    conn.execute("DELETE FROM sqlite_sequence WHERE name='service_records'")

    conn.commit()
    conn.close()
    return jsonify({"status": "ok", "message": "Database cleared"})


if __name__ == "__main__":
    init_db()  # make sure the database table exists before we start

    # ------------------------------------------------------------
    # Local run vs. deployed run (e.g. Render):
    # Locally there's no PORT environment variable, so this defaults
    # to 5000 and behaves exactly like before (127.0.0.1:5000 works
    # the same as it always did for the smoke test and prototype).
    #
    # On Render, the platform sets PORT to whatever it assigns your
    # service, and expects the app to bind to 0.0.0.0 (not 127.0.0.1)
    # so it's reachable from outside the container. Without this,
    # Render's health check can't find an open port and the deploy
    # fails with "No open ports detected".
    # ------------------------------------------------------------
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
