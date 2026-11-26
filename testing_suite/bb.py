"""Black-box test suite for the Testing Report (equivalence partitions + boundary values)."""
import json, os, sys, time, datetime, urllib.request, http.cookiejar, csv
from playwright.sync_api import sync_playwright
U = "http://127.0.0.1:8000/"; PW = "Retriever2026!"
OUT = sys.argv[1]; F = os.path.join(OUT, "files"); os.makedirs(F, exist_ok=True)
R = []; T0 = datetime.datetime.now()

def rec(uc, tid, part, inp, exp, act, ok):
    R.append(dict(uc=uc, id=tid, part=part, input=inp, expected=exp, actual=act, result="Pass" if ok else "Fail"))
    print(tid, "PASS" if ok else "FAIL", part, "|", act)

def client():
    cj = http.cookiejar.CookieJar(); op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    def call(path, data=None):
        req = urllib.request.Request(U + path.lstrip("/"), data=json.dumps(data).encode() if data is not None else None,
                                     headers={"Content-Type": "application/json"}, method="POST" if data is not None else "GET")
        try: r = op.open(req); return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b"{}")
    return call
def signed(email, pw=PW):
    c = client(); c("/api/login", {"email": email, "password": pw}); return c
def key(i): return "S" + format(i, "08x")
def write(name, header, rows):
    p = os.path.join(F, name)
    with open(p, "w", newline="") as f: w = csv.writer(f); w.writerow(header); w.writerows(rows)
    return p
RH = ["Student_Key", "Unit", "Date", "Activity_Type"]
SH = ["Student_Key", "Level", "College", "First_Gen", "Pell_Eligible", "Race_Ethnicity", "Residency", "Transfer"]
EH = ["Term", "Dimension", "Group", "Enrolled"]
RE, CARE = "Retriever Essentials", "Retriever CARE"

# ======================= UC-7 Sign In (API)
st, b = client()("/api/login", {"email": "staff@umbc.edu", "password": PW})
rec("UC-7", "TC01", "Valid: active account, right password", "staff@umbc.edu / Retriever2026!", "HTTP 200, role Admin", f"HTTP {st}, role {b.get('user',{}).get('role')}", st == 200)
st, b = client()("/api/login", {"email": "STAFF@UMBC.EDU", "password": PW})
rec("UC-7", "TC02", "Valid: email in capital letters", "STAFF@UMBC.EDU / Retriever2026!", "HTTP 200 (email is not case sensitive)", f"HTTP {st}", st == 200)
st, b = client()("/api/login", {"email": "staff@umbc.edu", "password": "Retriever2026"})
rec("UC-7", "TC03", "Invalid: wrong password (one character short)", "staff@umbc.edu / Retriever2026", "HTTP 401, \"Invalid email or password.\"", f"HTTP {st}, \"{b.get('message')}\"", st == 401)
st, b = client()("/api/login", {"email": "nobody@umbc.edu", "password": PW})
rec("UC-7", "TC04", "Invalid: email has no account", "nobody@umbc.edu", "HTTP 401", f"HTTP {st}, \"{b.get('message')}\"", st == 401)
st, b = client()("/api/login", {"email": "", "password": ""})
rec("UC-7", "TC05", "Invalid: empty email and password", "(blank) / (blank)", "HTTP 401", f"HTTP {st}", st == 401)
c = signed("viewer@umbc.edu"); c("/api/logout", {}); st, b = c("/api/session")
rec("UC-7", "TC06", "Valid: sign out ends the session", "Sign in, Sign Out, then GET /api/session", "authenticated = false", f"authenticated = {b.get('authenticated')}", b.get("authenticated") is False)

# ======================= UC-8 Request Access (API)
def req(email, pw="abcdefgh", name="Test User", unit="Pride Center"):
    return client()("/api/request-access", {"email": email, "name": name, "unit": unit, "password": pw, "title": ""})
st, b = req("tuser1@umbc.edu"); rec("UC-8", "TC07", "Valid: @umbc.edu email, 8-character password", "tuser1@umbc.edu / abcdefgh", "HTTP 200, saved as Pending", f"HTTP {st}, \"{b.get('message')}\"", st == 200)
st, b = req("tuser2@umbc.edu", pw="abcdefg"); rec("UC-8", "TC08", "Boundary: 7-character password", "tuser2@umbc.edu / abcdefg", "HTTP 400, password too short", f"HTTP {st}, \"{b.get('message')}\"", st == 400)
st, b = req("tuser3@gmail.com"); rec("UC-8", "TC09", "Invalid: non-UMBC email", "tuser3@gmail.com", "HTTP 400, \"Use your @umbc.edu email.\"", f"HTTP {st}, \"{b.get('message')}\"", st == 400)
st, b = req("tuser4@umbc.edu.com"); rec("UC-8", "TC10", "Boundary: domain that only starts with umbc.edu", "tuser4@umbc.edu.com", "HTTP 400", f"HTTP {st}, \"{b.get('message')}\"", st == 400)
st, b = req("tuser5@umbc.edu", name=""); rec("UC-8", "TC11", "Invalid: empty name", "name = (blank)", "HTTP 400, \"Enter your name.\"", f"HTTP {st}, \"{b.get('message')}\"", st == 400)
st, b = req("tuser6@umbc.edu", unit="Library"); rec("UC-8", "TC12", "Invalid: unit not in the list", "unit = Library", "HTTP 400, \"Choose your unit.\"", f"HTTP {st}, \"{b.get('message')}\"", st == 400)
st, b = req("tuser1@umbc.edu"); rec("UC-8", "TC13", "Invalid: email already requested", "tuser1@umbc.edu again", "HTTP 409", f"HTTP {st}, \"{b.get('message')}\"", st == 409)
st, b = client()("/api/login", {"email": "tuser1@umbc.edu", "password": "abcdefgh"})
rec("UC-8", "TC14", "Invalid: Pending user signs in", "tuser1@umbc.edu before approval", "HTTP 403, waiting for approval", f"HTTP {st}, \"{b.get('message')}\"", st == 403)

# ======================= UC-9 Manage Users (API)
A = signed("staff@umbc.edu")
st, b = A("/api/users/update", {"email": "tuser1@umbc.edu", "role": "Contributor", "unit": "Pride Center"})
st2, _ = client()("/api/login", {"email": "tuser1@umbc.edu", "password": "abcdefgh"})
rec("UC-9", "TC15", "Valid: approve a Pending request as Contributor", "tuser1@umbc.edu -> Contributor, Pride Center", "HTTP 200; user can sign in", f"update HTTP {st}; sign-in HTTP {st2}", st == 200 and st2 == 200)
st, b = A("/api/users/add", {"email": "newadmin@umbc.edu", "name": "New Admin", "role": "Admin"})
rec("UC-9", "TC16", "Valid: add an Admin", "newadmin@umbc.edu, Admin", "HTTP 200", f"HTTP {st}, \"{b.get('message','')[:40]}\"", st == 200)
st, b = A("/api/users/add", {"email": "c2@umbc.edu", "name": "C Two", "role": "Contributor"})
rec("UC-9", "TC17", "Invalid: Contributor with no unit", "c2@umbc.edu, Contributor, unit blank", "HTTP 400, \"A Contributor needs one unit.\"", f"HTTP {st}, \"{b.get('message')}\"", st == 400)
st, b = A("/api/users/add", {"email": "x@yahoo.com", "name": "X", "role": "Viewer"})
rec("UC-9", "TC18", "Invalid: non-UMBC email", "x@yahoo.com", "HTTP 400", f"HTTP {st}, \"{b.get('message')}\"", st == 400)
st, b = A("/api/users/add", {"email": "viewer@umbc.edu", "name": "Dup", "role": "Viewer"})
rec("UC-9", "TC19", "Invalid: email already exists", "viewer@umbc.edu", "HTTP 409", f"HTTP {st}, \"{b.get('message')}\"", st == 409)
st, b = A("/api/users/add", {"email": "r@umbc.edu", "name": "R", "role": "Owner"})
rec("UC-9", "TC20", "Invalid: role not in the list", "role = Owner", "HTTP 400, \"Choose a role.\"", f"HTTP {st}, \"{b.get('message')}\"", st == 400)
st, b = A("/api/users/delete", {"email": "staff@umbc.edu"})
rec("UC-9", "TC21", "Invalid: Admin deletes own account", "staff@umbc.edu deletes staff@umbc.edu", "HTTP 400", f"HTTP {st}, \"{b.get('message')}\"", st == 400)
st, b = A("/api/users/delete", {"email": "newadmin@umbc.edu"}); st2, _ = client()("/api/login", {"email": "newadmin@umbc.edu", "password": PW})
rec("UC-9", "TC22", "Valid: delete another user", "delete newadmin@umbc.edu", "HTTP 200; user cannot sign in", f"delete HTTP {st}; sign-in HTTP {st2}", st == 200 and st2 == 401)
st, b = signed("care@umbc.edu")("/api/users/add", {"email": "z@umbc.edu", "name": "Z", "role": "Viewer"})
rec("UC-9", "TC23", "Invalid: Contributor tries to add a user", "care@umbc.edu adds z@umbc.edu", "HTTP 403", f"HTTP {st}, \"{b.get('message')}\"", st == 403)

# ======================= UC-10 / UC-11 role checks (API)
C = signed("essentials@umbc.edu")
st, b = C("/api/authorize", {"action": "upload", "type": "records", "units": [RE]})
rec("UC-10", "TC24", "Valid: Contributor uploads own unit only", "units = [Retriever Essentials]", "HTTP 200", f"HTTP {st}", st == 200)
st, b = C("/api/authorize", {"action": "upload", "type": "records", "units": [RE, CARE]})
rec("UC-10", "TC25", "Invalid: file also has another unit", "units = [Retriever Essentials, Retriever CARE]", "HTTP 403, names Retriever CARE", f"HTTP {st}, \"{b.get('message')}\"", st == 403 and CARE in b.get("message", ""))
st, b = C("/api/authorize", {"action": "upload", "type": "students", "units": []})
rec("UC-10", "TC26", "Invalid: Contributor uploads Student Attributes", "type = students", "HTTP 403, Admin only", f"HTTP {st}, \"{b.get('message')}\"", st == 403)
st, b = C("/api/authorize", {"action": "clear_unit", "type": None, "units": []})
rec("UC-10", "TC27", "Valid: Contributor deletes own unit's records", "action = clear_unit", "HTTP 200", f"HTTP {st}", st == 200)
V = signed("viewer@umbc.edu")
st, b = V("/api/authorize", {"action": "upload", "type": "records", "units": [RE]})
rec("UC-11", "TC28", "Invalid: Viewer uploads", "viewer, upload records", "HTTP 403", f"HTTP {st}, \"{b.get('message')}\"", st == 403)
st, b = V("/api/users")
rec("UC-11", "TC29", "Invalid: Viewer opens user list", "viewer, GET /api/users", "HTTP 403", f"HTTP {st}", st == 403)

# ======================= Browser tests
with sync_playwright() as pw:
    br = pw.chromium.launch()
    def page(email, w=1300):
        ctx = br.new_context(viewport={"width": w, "height": 850}, accept_downloads=True); p = ctx.new_page()
        p.on("dialog", lambda d: d.accept()); p.goto(U); p.wait_for_selector("#loginEmail")
        p.fill("#loginEmail", email); p.fill("#loginPassword", PW); p.click("#loginBtn")
        p.wait_for_selector("#appShell:not(.hidden)", timeout=8000); p.wait_for_timeout(600); return p
    def up(p, path, confirm=False):
        p.click("[data-page=upload]"); p.wait_for_timeout(250)
        p.set_input_files("#csvFile", path); p.wait_for_timeout(900)
        txt = " ".join(p.text_content("#uploadResult").split())
        if confirm and p.query_selector("#confirmUploadBtn"): p.click("#confirmUploadBtn"); p.wait_for_timeout(900)
        elif p.query_selector("#cancelUploadBtn"): p.click("#cancelUploadBtn"); p.wait_for_timeout(200)
        return txt
    def kpi(p, term=None, start=None, end=None, unit=None):
        p.click("[data-page=overview]"); p.wait_for_timeout(300)
        if unit is not None: p.select_option("#unitFilter", label=unit)
        if term: p.select_option("#termFilter", value=term); p.wait_for_timeout(300)
        if start is not None: p.fill("#startDate", start); p.fill("#endDate", end)
        p.click("#applyBtn"); p.wait_for_timeout(500)
        return {k: p.text_content(f"#kpi{k}").strip() for k in ("Unique", "Multi", "Visits")}

    # -------- UC-11 Viewer menus (UI)
    vp = page("viewer@umbc.edu")
    hidden = vp.evaluate("[...document.querySelectorAll('[data-editor-only],[data-admin-only]')].every(e=>e.offsetParent===null)")
    rec("UC-11", "TC30", "Valid: Viewer sees no edit menus", "Sign in as viewer@umbc.edu", "Upload Data and Manage Users hidden", f"hidden = {hidden}", hidden)
    vp.context.close()

    # -------- UC-7 sign-in page messages (UI). Errors are shown in a browser pop-up.
    def ui_login(email, pwd):
        ctx = br.new_context(); lp = ctx.new_page(); msgs = []
        lp.on("dialog", lambda d: (msgs.append(d.message), d.accept()))
        lp.goto(U); lp.wait_for_selector("#loginEmail")
        lp.fill("#loginEmail", email); lp.fill("#loginPassword", pwd); lp.click("#loginBtn"); lp.wait_for_timeout(800)
        shown = lp.is_visible("#appShell"); ctx.close(); return (msgs[0] if msgs else ""), shown
    m, shown = ui_login("staff@umbc.edu", "wrong")
    rec("UC-7", "TC31", "Invalid: wrong password on the sign-in page", "staff@umbc.edu / wrong", "Pop-up \"Invalid email or password.\"; dashboard not shown", f"pop-up \"{m}\"; dashboard shown = {shown}", m == "Invalid email or password." and not shown)
    m, shown = ui_login("staff@gmail.com", PW)
    rec("UC-7", "TC31b", "Invalid: non-UMBC email on the sign-in page", "staff@gmail.com", "Pop-up asks for a UMBC email; no server call", f"pop-up \"{m}\"; dashboard shown = {shown}", "UMBC" in m and not shown)

    # -------- Admin: clear, empty state
    p = page("staff@umbc.edu")
    p.click("[data-page=upload]"); p.wait_for_timeout(300); p.click("#clearDataBtn"); p.wait_for_timeout(800)
    p.click("[data-page=overview]"); p.wait_for_timeout(400)
    empty = p.is_visible("#emptyState")
    rec("UC-2", "TC32", "Boundary: no data at all", "Delete all data, open Overview", "Empty state with upload help", f"empty state shown = {empty}", empty)

    # -------- UC-1 upload partitions
    good = write("good_records.csv", RH, [[key(1), RE, "2026-10-01", "Pantry Visit"]])
    def one(tid, part, row, exp_sub, inp):
        t = up(p, write(f"{tid}.csv", RH, [row]))
        rec("UC-1", tid, part, inp, exp_sub, t[:150], exp_sub.lower() in t.lower())
    t = up(p, good); rec("UC-1", "TC33", "Valid: one correct service record", f"{key(1)}, {RE}, 2026-10-01, Pantry Visit", "1 new · 0 duplicates · 0 invalid", t[:150], "1 new" in t and "0 invalid" in t)
    tx = os.path.join(F, "records.txt"); open(tx, "w").write(open(good).read())
    t = up(p, tx); rec("UC-1", "TC34", "Invalid: file is not .csv", "records.txt", "Not a CSV file", t[:150], "Not a CSV" in t)
    t = up(p, write("UPPER.CSV", RH, [[key(1), RE, "2026-10-01", "Pantry Visit"]])); rec("UC-1", "TC35", "Boundary: extension in capital letters", "UPPER.CSV", "Accepted as CSV (1 new)", t[:150], "1 new" in t)
    t = up(p, write("pii_email.csv", RH + ["Email"], [[key(1), RE, "2026-10-01", "Pantry Visit", "a@umbc.edu"]])); rec("UC-1", "TC36", "Invalid: has an Email column", "columns + Email", "Rejected, personal information", t[:150], "personal information" in t)
    t = up(p, write("pii_sid.csv", RH + ["student_id"], [[key(1), RE, "2026-10-01", "Pantry Visit", "AB12345"]])); rec("UC-1", "TC37", "Invalid: column student_id (underscore)", "columns + student_id", "Rejected, personal information", t[:150], "personal information" in t)
    t = up(p, write("unknown.csv", ["Key", "Office", "When"], [["x", "y", "z"]])); rec("UC-1", "TC38", "Invalid: columns match no file type", "Key, Office, When", "Couldn't match this file", t[:150], "match" in t)
    t = up(p, write("header_only.csv", RH, [])); rec("UC-1", "TC39", "Boundary: header row but no data rows", "header only", "0 rows; nothing to add", t[:150], "Nothing to add" in t)
    one("TC40", "Boundary: Student_Key with 7 hex characters", ["S1234567", RE, "2026-10-01", "Pantry Visit"], "1 invalid", "S1234567")
    one("TC41", "Boundary: Student_Key with 9 hex characters", ["S123456789", RE, "2026-10-01", "Pantry Visit"], "1 invalid", "S123456789")
    one("TC42", "Invalid: Student_Key with capital hex letters", ["S1A2B3C4D", RE, "2026-10-01", "Pantry Visit"], "1 invalid", "S1A2B3C4D")
    one("TC43", "Invalid: campus-ID-style key", ["AB12345", RE, "2026-10-01", "Pantry Visit"], "looks like a campus ID", "AB12345")
    one("TC44", "Invalid: unit not in the list", [key(1), "Retriever Essential", "2026-10-01", "Pantry Visit"], "not one of the dashboard", "Retriever Essential (missing s)")
    one("TC45", "Boundary: Feb 29 in a non-leap year", [key(1), RE, "2026-02-29", "Pantry Visit"], "not a valid date", "2026-02-29")
    one("TC46", "Boundary: Feb 29 in a leap year", [key(1), RE, "2028-02-29", "Pantry Visit"], "1 new", "2028-02-29")
    one("TC47", "Valid: M/D/YYYY date format", [key(1), RE, "10/1/2026", "Pantry Visit"], "1 new", "10/1/2026")
    one("TC48", "Invalid: month 13", [key(1), RE, "13/01/2026", "Pantry Visit"], "not a valid date", "13/01/2026")
    one("TC49", "Invalid: empty Activity_Type", [key(1), RE, "2026-10-01", ""], "Activity_Type is empty", "Activity_Type blank")
    t = up(p, write("dup_in_file.csv", RH, [[key(2), RE, "2026-10-02", "Pantry Visit"]] * 2)); rec("UC-1", "TC50", "Boundary: same record twice in one file", "2 identical rows", "1 new · 1 duplicate", t[:150], "1 new" in t and "1 duplicates" in t)
    t = up(p, write("enr_bad.csv", EH, [["Fall 2026", "All", "All Students", "-5"], ["Fall 2026", "All", "All Students", "12.5"], ["fall 2026", "All", "All Students", "100"]]))
    rec("UC-1", "TC51", "Invalid: Enrolled -5 and 12.5; term \"fall 2026\"", "3 bad enrollment rows", "3 invalid", t[:150], "3 invalid" in t)

    # -------- Build the test dataset (D1)
    rows = [[key(100 + i), RE, "2026-08-15", "Pantry Visit"] for i in range(12)]                # Summer 2026: 12 students
    rows += [[key(200 + i), RE, "2026-09-10", "Pantry Visit"] for i in range(30)]               # Fall: 30 students, Sep
    rows += [[key(200 + i), CARE, "2026-10-05", "Case Meeting"] for i in range(9)]              # 9 also use CARE in Oct
    rows += [[key(210 + i), RE, "2026-10-12", "Pantry Visit"] for i in range(10)]               # 10 return to RE in Oct
    t = up(p, write("D1_records.csv", RH, rows), confirm=True)
    rec("UC-1", "TC52", "Valid: 61-row file, confirm Save", "D1_records.csv (61 rows)", "61 new records saved", " ".join(p.text_content("#uploadResult").split())[:150], "61 new records added" in p.text_content("#uploadResult"))
    srows = [[key(200 + i), "Graduate" if i < 9 else "Undergraduate", "COEIT", "No", "No", "Asian", "Commuter", "No"] for i in range(30)]
    up(p, write("D1_students.csv", SH, srows), confirm=True)
    up(p, write("D1_enroll.csv", EH, [["Fall 2026", "All", "All Students", "13000"], ["Fall 2026", "Level", "Undergraduate", "10000"], ["Fall 2026", "Level", "Graduate", "3000"]]), confirm=True)

    # -------- UC-3 filters (partitions + boundaries)
    k = kpi(p, term="Summer 2026", unit="All units")
    rec("UC-3", "TC53", "Boundary: Aug 15 is the last day of Summer", "Semester = Summer 2026", "12 students, 12 visits", f"{k['Unique']} students, {k['Visits']} visits", k["Unique"] == "12" and k["Visits"] == "12")
    k = kpi(p, term="Fall 2026")
    rec("UC-3", "TC54", "Valid: Fall 2026 (starts Aug 16)", "Semester = Fall 2026", "30 students, 49 visits", f"{k['Unique']} students, {k['Visits']} visits", k["Unique"] == "30" and k["Visits"] == "49")
    k = kpi(p, start="2026-08-15", end="2026-08-15")
    rec("UC-3", "TC55", "Boundary: start date = end date", "2026-08-15 to 2026-08-15", "12 visits", f"{k['Visits']} visits", k["Visits"] == "12")
    k = kpi(p, start="2026-08-16", end="2026-09-09")
    rec("UC-3", "TC56", "Boundary: range with no records", "2026-08-16 to 2026-09-09", "0 students, 0 visits", f"{k['Unique']} students, {k['Visits']} visits", k["Unique"] == "0" and k["Visits"] == "0")
    k = kpi(p, start="2026-10-31", end="2026-09-01")
    rec("UC-3", "TC57", "Invalid order: start after end", "2026-10-31 to 2026-09-01", "Dates swapped: 30 students, 49 visits", f"{k['Unique']} students, {k['Visits']} visits", k["Unique"] == "30" and k["Visits"] == "49")
    k = kpi(p, term="Fall 2026", unit=CARE)
    rec("UC-3", "TC58", "Boundary: unit with 9 students", "Fall 2026, Retriever CARE", "Unique Students \"<10\"", f"Unique = {k['Unique']}", k["Unique"] == "<10")
    k = kpi(p, term="Fall 2026", unit="All units")
    rec("UC-2", "TC59", "Boundary: 9 students used 2+ units", "Fall 2026, all units", "Served by 2+ Units \"<10\"", f"Served by 2+ = {k['Multi']}", k["Multi"] == "<10")
    up(p, write("D2_one_more.csv", RH, [[key(209), CARE, "2026-10-06", "Case Meeting"]]), confirm=True)
    k = kpi(p, term="Fall 2026", unit="All units")
    rec("UC-2", "TC60", "Boundary: 10 students used 2+ units", "Add 1 more CARE visit (10th student)", "Served by 2+ Units \"10\"", f"Served by 2+ = {k['Multi']}", k["Multi"] == "10")

    # -------- UC-12 trends
    p.click("[data-page=overview]"); p.wait_for_timeout(300)
    p.select_option("#monthlyUnit", label=RE); p.wait_for_timeout(400)
    titles = p.eval_on_selector_all("#monthlyChart .col", "c=>c.map(x=>x.title)")
    oct_t = next((x for x in titles if x.startswith("Oct 2026")), ""); sep_t = next((x for x in titles if x.startswith("Sep 2026")), "")
    rec("UC-12", "TC61", "Valid: first-time vs returning by month", "Sep: 30 new students; Oct: 20 of them return", "Sep 30 first-time; Oct 0 first-time, 20 returning", f"{sep_t[:60]} | {oct_t[:60]}", "30 first-time" in sep_t and "0 first-time, 20 returning" in oct_t)
    p.select_option("#monthlyUnit", label=CARE); p.wait_for_timeout(400)
    sep_c = next((x for x in p.eval_on_selector_all("#monthlyChart .col", "c=>c.map(x=>x.title)") if x.startswith("Sep 2026")), "")
    rec("UC-12", "TC61b", "Boundary: month with 0 students for a unit", "Monthly chart, Retriever CARE, Sep 2026", "Tooltip shows 0 students with no percent", sep_c[:90], "NaN" not in sep_c)

    # -------- UC-5 representation suppression
    def rep():
        p.click("[data-page=overview]"); p.wait_for_timeout(200)
        opt = p.eval_on_selector_all("#repDimension option", "o=>o.map(x=>[x.value,x.textContent])")
        p.select_option("#repDimension", next(v for v, l in opt if "Level" in l or v == "Level")); p.wait_for_timeout(400)
        return " ".join(p.text_content("#repTable").split())
    k = kpi(p, term="Fall 2026", unit="All units"); t = rep()
    rec("UC-5", "TC62", "Boundary: group of 9 (Graduate)", "Fall 2026, Level: 9 Graduate, 21 Undergraduate", "Both groups hidden as \"<10\" (one more hidden)", t[:150], t.count("<10") >= 1 and "21" not in t)
    up(p, write("D3_students.csv", SH, [[key(209), "Graduate", "COEIT", "No", "No", "Asian", "Commuter", "No"]]), confirm=True)
    k = kpi(p, term="Fall 2026", unit="All units"); t = rep()
    rec("UC-5", "TC63", "Boundary: group of 10 (Graduate)", "Change 1 student to Graduate (10 vs 20)", "Both groups shown with counts", t[:150], "<10" not in t and "10" in t)

    # -------- UC-4 export
    p.click("[data-page=reports]"); p.wait_for_timeout(300)
    with p.expect_download() as d: p.click("#reportExportBtn")
    path = os.path.join(F, d.value.suggested_filename); d.value.save_as(path); rows_x = list(csv.reader(open(path, encoding="utf-8-sig")))
    head = rows_x[0]; care = next((r for r in rows_x if CARE in r), [])
    rec("UC-4", "TC64", "Valid: export reach summary", "Fall 2026, Export Reach Summary", "CSV with no Student_Key column", f"header: {', '.join(head)}", not any("Key" in h for h in head))
    rec("UC-4", "TC65", "Boundary: unit with 10 students in export", "Retriever CARE row", "Unique Students = 10 (shown)", f"CARE row: {', '.join(care[:4])}", len(care) > 2 and care[2] == "10")
    with p.expect_download() as d: p.click("#repExportBtn")
    path2 = os.path.join(F, d.value.suggested_filename); d.value.save_as(path2); r2 = list(csv.reader(open(path2, encoding="utf-8-sig")))
    rec("UC-4", "TC66", "Valid: export representation table", "Export Representation Table", "CSV with one row per group", f"{d.value.suggested_filename}: {len(r2)-1} rows", len(r2) - 1 >= 2)

    # -------- UC-6 manage data (Data History)
    p.click("[data-page=history]"); p.wait_for_timeout(300)
    n1 = p.eval_on_selector_all(".delete-history-btn", "b=>b.length")
    p.click(".delete-history-btn"); p.wait_for_timeout(500); n2 = p.eval_on_selector_all(".delete-history-btn", "b=>b.length")
    k = kpi(p, term="Fall 2026", unit="All units")
    rec("UC-6", "TC67", "Valid: delete one Data History entry", "Click Delete on the newest entry, confirm", "One fewer entry; data unchanged (49+1 visits)", f"entries {n1} -> {n2}; visits {k['Visits']}", n2 == n1 - 1 and k["Visits"] == "50")
    p.context.close()

    cp = page("essentials@umbc.edu")
    up(cp, write("C_re.csv", RH, [[key(300 + i), RE, "2026-10-20", "Pantry Visit"] for i in range(15)]), confirm=True)
    t = up(cp, write("C_mixed.csv", RH, [[key(400), RE, "2026-10-21", "Pantry Visit"], [key(401), CARE, "2026-10-21", "Case Meeting"]]))
    rec("UC-10", "TC68", "Invalid: Contributor file with another unit (UI)", "1 RE row + 1 CARE row", "Blocked; names Retriever CARE", t[:150], "Not allowed" in t and CARE in t)
    before = kpi(cp, term="Fall 2026")["Visits"]
    cp.click("[data-page=upload]"); cp.wait_for_timeout(300); cp.click("#clearUnitBtn"); cp.wait_for_timeout(800)
    cp.click("[data-page=overview]"); cp.wait_for_timeout(400); after = cp.is_visible("#emptyState")
    rec("UC-6", "TC69", "Valid: Contributor deletes own unit's records", "Delete my unit's records, confirm", "15 visits before; no records after (empty state)", f"visits before {before}; empty state after = {after}", before == "15" and after)
    cp.context.close()
    br.close()

T1 = datetime.datetime.now()
json.dump({"tests": R, "start": T0.isoformat(), "end": T1.isoformat()}, open(os.path.join(OUT, "bb.json"), "w"), indent=1)
print(sum(r["result"] == "Pass" for r in R), "/", len(R), "passed", T0, T1)
