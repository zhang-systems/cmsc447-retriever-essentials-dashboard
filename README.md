# Dean of Students Impact Dashboard — Final Version (Sprint 3)

**CMSC 447 — Software Engineering I, Fall 2026**  
**Team 8:** Zheng Zhang · Mustabshirah Musarrat · Darren Ho

A shared, privacy-safe dashboard for the seven units of the UMBC Dean of Students portfolio. Units upload de-identified CSV files. The dashboard puts them in one place, draws simple charts, and lets users change the time range. These are the three must-have features the stakeholders asked for: **compiling, visualizing, and toggling time ranges**. Every user sees the same data on any computer. Each user's role decides what they can change.

> **Demo data notice:** All data in this project is synthetic. It does not represent real UMBC students.

## Live Demo

**https://cmsc447-retriever-essentials-sprint2.onrender.com/**

> **Render notes:**
> - The free Render instance sleeps when idle. The first visit can take about 50 seconds to wake it up.
> - Render's free tier resets `dashboard.db` on every redeploy. After a push, all added users, uploaded data, and history are gone. Sign in as Admin and click **Load sample data** before a demo.

## Sprint 1 → Sprint 2 → Sprint 3

| Sprint 1: Foundation | Sprint 2: Working dashboard | Sprint 3: Shared and secure |
| --- | --- | --- |
| Requirements and stakeholder meetings | Dashboard for 7 units with KPI cards and charts | Data, history, and users saved in a SQLite database on the server |
| User stories and epics | Three standard CSV uploads with checks | Every user on every computer sees the same data |
| Sample CSV structure | Semester, date, and unit filters | Roles checked on the server for every change |
| Dashboard prototype | Representation vs enrollment with `<10` hiding | Request access and Manage Users (Admin) |
| UML, ER, and architecture design | Duplicate check, history, reports, search | Password 8–30 characters, upload up to 500 MB |
| First chart designs | Data saved in each browser (IndexedDB) | Upload times shown in each user's own time zone |
| | | A 25-test suite (API and Playwright), 25 / 25 passed |

## Stakeholder Questions

After meeting with Dr. Diaz, the stakeholders asked us to answer these questions with simulated data:

| Stakeholder question | Where to look |
| --- | --- |
| 1. How many unique students does the portfolio reach each semester, and how many use more than one unit? | KPI cards **Unique Students Reached** and **Served by 2+ Units**; **Reach by Semester**; **How Many Units Does Each Student Use?** |
| 2. Which student groups are underrepresented compared with enrollment? | **Representation vs Enrollment** with All units selected. Paired bars show each group's share of service users and of enrollment, with the gap in percentage points. |
| 3. Retriever Essentials: unique and repeat students each month, and how demand changes over the year | **First-time vs Returning Students by Month** with Retriever Essentials selected |
| 4. What share of students take part in engagement programs, and are Mosaic, Graduate Student Life, and the Pride Center reaching their populations? | Select *All Engagement & Belonging units* for the **Participation Rate**; select one unit and open **Representation vs Enrollment** |

The dashboard shows numbers and gaps only. It does not label groups or write conclusions, because the stakeholders want leaders to read the charts themselves.

## Features

**Sign-in and access**
- Sign in and sign out with a @umbc.edu account
- **Request access** on the sign-in page; the account stays Pending until an Admin approves it
- Passwords must be 8 to 30 characters and are stored as salted PBKDF2 hashes

**Roles** (checked by the server)

| Role | Can do | Menus hidden |
| --- | --- | --- |
| Admin | Everything: all three file types, sample data, Clear All Data, delete history entries, approve requests, add, edit, and remove users | None |
| Contributor | Upload and delete Service Records for **their own unit only**; view, filter, search, and export | Manage Users |
| Viewer | View, filter, search, and export | Upload Data, Manage Users |

**Dashboard**
- KPI cards: Unique Students Reached, Served by 2+ Units, Participation Rate, Total Interactions
- Month-over-month summary: the last full month compared with the month before
- Unique Students by Unit, with change from the same dates last year
- How Many Units Does Each Student Use?, with the most common unit pairs
- Reach by Semester, with the share of enrolled students reached
- First-time vs Returning Students by Month, for any unit
- Representation vs Enrollment by Level, Race / Ethnicity, First-Generation, Pell, Residency, Transfer, or College
- Filters: semester (Spring / Summer / Fall), start and end date, and unit (all units, one area, or one unit). Every card, chart, table, and export follows the same filters.
- Search for pages, units, and semesters
- An empty state that tells the user which file to upload

**Upload and data**
- One upload box: drag and drop or browse. The file type is found from its columns.
- Checks before saving: .csv only, 500 MB at most, no personal-information columns, each row's key, unit, date, and activity, and duplicates
- For a Contributor, the preview names the department and blocks a file that has another unit's rows
- A preview shows new, duplicate, updated, invalid, and replaced counts; nothing is saved until **Confirm Upload**
- Download templates for the three file types
- **Data History** (shared by all users): file type, records, status, who uploaded it, and the time in the user's own time zone

**Privacy**
- Files with name, campus ID, email, or other personal columns are rejected
- Any group under 10 students shows as `<10`, and one more group is hidden when needed so the number can't be worked out from the total
- Exports have counts only, with no Student_Key

**Reports**
- A summary of the current filters
- Two CSV exports: Reach Summary and Representation Table

## Data: Three Uploads

| File type | Who provides it | Columns | What happens on upload |
| --- | --- | --- | --- |
| 1. Service Records | Each unit | Student_Key, Unit, Date, Activity_Type | New rows are added; duplicates are skipped |
| 2. Student Attributes | Institutional Research (Admin only) | Student_Key, Level, College, First_Gen, Pell_Eligible, Race_Ethnicity, Residency, Transfer | New students are added; an existing key is updated |
| 3. Enrollment | Institutional Research (Admin only) | Term, Dimension, Group, Enrolled | Replaces the numbers for every term in the file |

- A duplicate service record has the same `Student_Key + Unit + Date + Activity_Type`.
- **Student_Key** is an anonymous ID (for example `S3fa91c0e`). Every unit makes it from the campus ID with the same secret salt using `tools/make_student_key.py`, so the same student gets the same key in every unit's file.
- With only Service Records, reach, overlap, and the monthly chart work. Participation Rate needs Enrollment. Representation needs Student Attributes and Enrollment. The dashboard says which file is missing instead of showing 0.

### Sample data (synthetic)

`frontend/data/sample/`:
- `service_records.csv`, `students.csv`, `enrollment.csv`: the full sample set used by **Load sample data** (rebuild with `python tools/generate_synthetic_data.py`; the seed is fixed)
- `retriever_essentials_fall2026.csv`, `retriever_care_fall2026.csv`, `pride_center_fall2026.csv`: one Fall 2026 file per department, for showing Contributor uploads

`sample_uploads/`:
- `portfolio_2026-10-01_to_2026-10-09.csv`: new October records (upload it twice to see duplicates skipped)
- `test_invalid_rows.csv`: bad key, unknown unit, bad date, empty activity
- `test_contains_pii.csv`: has Student Name and Email columns; the whole file is rejected

## Architecture

| Part | What it is |
| --- | --- |
| Frontend | HTML, CSS, and JavaScript. `index.html` holds the page shell. `load-pages.js` loads `login.html`, `upload.html`, and `user-roles.html`, then `login.js` and `app.js`. Charts are built with HTML and CSS. |
| Server | `backend/server/server.py`, Python standard library only. It serves the pages and the `/api` routes, and checks the user's role on every request that reads users or changes data. |
| Storage | One SQLite file, `backend/server/dashboard.db`, created on first start. Tables: `users`, `datasets` (records, students, enrollment), and `upload_history` (times in UTC). Sessions are kept in server memory. |
| Hosting | Render web service; it redeploys on every commit to `main`. |

**API routes**

| Route | Who |
| --- | --- |
| `POST /api/login`, `POST /api/logout`, `GET /api/session` | Everyone |
| `POST /api/request-access` | New users |
| `GET /api/data`, `GET /api/history` | Signed-in users |
| `POST /api/data`, `POST /api/history`, `POST /api/authorize` | Admin; Contributor for their own unit |
| `POST /api/data/clear`, `POST /api/history/delete` | Admin |
| `GET /api/users`, `POST /api/users/add`, `/update`, `/delete` | Admin |

## Testing

The suite is in `testing_suite/`: seven Python files, one per feature, plus `test_helpers.py`.

| File | Tests | Feature |
| --- | --- | --- |
| `test_login_logout.py` | TC01–TC03 | Sign in, wrong password, sign out |
| `test_registration.py` | TC04–TC06 | Request access, 7-character password, Pending user |
| `test_user_management.py` | TC07–TC09 | Approve, add and delete users, Contributor blocked |
| `test_roles_permissions.py` | TC10–TC15 | Own unit only, Admin-only files, Viewer limits |
| `test_csv_upload.py` | TC16–TC21 | Valid file, .txt, Email column, duplicates, 61 records, other unit |
| `test_dashboard_privacy.py` | TC22–TC23 | Fall 2026 counts, `<10` for 9 students |
| `test_data_exports.py` | TC24–TC25 | Reach Summary has no keys, Representation rows |

API tests send requests to the `/api` routes. Browser tests use Playwright. Each file saves its results as JSON in `testing_suite/results_essential/`, and `combined_test_report.json` collects all 25.

**Results:** 25 of 25 passed on 11/26/2026. The suite passed 25 of 25 again on `main` on 12/03/2026.

**Run the tests**

```powershell
pip install playwright
python -m playwright install chromium

# terminal 1
python backend/server/server.py

# terminal 2
python testing_suite/test_login_logout.py
python testing_suite/test_registration.py
python testing_suite/test_user_management.py
python testing_suite/test_roles_permissions.py
python testing_suite/test_csv_upload.py
python testing_suite/test_dashboard_privacy.py
python testing_suite/test_data_exports.py
```

The dashboard tests clear the data and load their own test files, so run them on a local server, not on the live site.

## Technical Stack

| Component | Technology |
| --- | --- |
| Frontend | HTML + CSS + JavaScript |
| Charts | Custom HTML/CSS charts |
| Server | Python (standard library only) |
| Database | SQLite (`dashboard.db`) |
| Data input | CSV (three standard file types) |
| Testing | Python, Playwright |
| Key and sample tools | Python scripts in `tools/` |
| Hosting | Render |
| Project management | Jira + GitHub |
| Communication | Microsoft Teams / Discord |

## Project Structure

```text
cmsc447-retriever-essentials-dashboard/
├── backend/
│   ├── app.py                     Sprint 1 Flask prototype (not used)
│   └── server/
│       ├── server.py              The server: pages, /api routes, SQLite storage
│       ├── database.py, auth.py,  SQLite modules (schema in DATABASE/);
│       │   models.py,             not imported by server.py yet
│       │   permissions.py, uploads.py
│       └── dashboard.db           Created on first start (not in Git)
├── DATABASE/
│   ├── schema.sql
│   └── seed.sql
├── frontend/
│   ├── index.html
│   ├── data/sample/               Synthetic sample and department files
│   └── src/
│       ├── load-pages.js          Loads the page parts and scripts
│       ├── login.html, login.js
│       ├── upload.html
│       ├── user-roles.html
│       ├── app.js                 Dashboard, upload checks, charts, filters, users
│       └── styles.css
├── sample_uploads/                Demo and test upload files
├── testing_suite/                 25-test suite and results
├── tools/
│   ├── generate_synthetic_data.py Rebuilds the sample data
│   └── make_student_key.py        Turns campus IDs into anonymous keys
├── report/                        Sprint reports, SRS, SDD, presentations
├── render.yaml
├── requirements.txt
└── README.md
```

## Run Locally

From the project folder:

```powershell
python backend/server/server.py
```

Open http://127.0.0.1:8000

The server creates `backend/server/dashboard.db` with the demo accounts on first start. To start over, stop the server and delete that file.

Demo accounts (password for all: `Retriever2026!`; click one on the sign-in page to fill it):

| Role | Email | Unit |
| --- | --- | --- |
| Admin | staff@umbc.edu | All units |
| Contributor | essentials@umbc.edu | Retriever Essentials |
| Contributor | care@umbc.edu | Retriever CARE |
| Viewer | viewer@umbc.edu | All units |

## Make an Upload File from a Unit's Export

```powershell
python tools/make_student_key.py unit_export.csv upload.csv --id-column "Campus ID" --salt-file salt.txt
```

`unit_export.csv` needs a campus ID column plus `Unit`, `Date`, and `Activity_Type`. The ID column is replaced by `Student_Key`. Keep `salt.txt` private and never commit it.

## Deploy to Render

The repository includes `render.yaml`:

- **Runtime:** Python
- **Build command:** `echo No external Python packages required`
- **Start command:** `python backend/server/server.py`
- **Health check path:** `/api/session`

The server reads Render's `PORT` variable and binds to `0.0.0.0`. Every commit to `main` starts a new deploy.

## Final Demo Flow

1. Sign in as `staff@umbc.edu` (Admin). Click **Load sample data**. Data History logs it.
2. On the Overview, explain the four KPI cards (Question 1). Change the semester and the unit.
3. Show **Representation vs Enrollment** for All units (Question 2).
4. Select Retriever Essentials and show **First-time vs Returning by Month** (Question 3).
5. Upload `sample_uploads/portfolio_2026-10-01_to_2026-10-09.csv`, then upload it again to show duplicates skipped.
6. Upload `test_contains_pii.csv` (rejected) and `test_invalid_rows.csv` (bad rows listed).
7. In a second browser, sign in as `essentials@umbc.edu`. It shows the same data and history. Upload `retriever_essentials_fall2026.csv` (department matches). Then upload `pride_center_fall2026.csv` (blocked).
8. In a third browser, sign in as `viewer@umbc.edu`. It shows the same data, with no Upload Data or Manage Users menu.
9. On the sign-in page, request access as a new user. As Admin, approve it in **Manage Users**.
10. Open Reports and export the Reach Summary CSV.

## Known Issues

- On the Render free tier, `dashboard.db` is reset on every redeploy.
- If two users save at the same moment, the last save wins.
- Sessions are kept in server memory, so users sign in again after a restart.
- The demo accounts and password are shown on the sign-in page.
- The monthly chart tooltip shows "NaN%" for a month with 0 students (open bug D-1).
- The note on the Users page still says users are kept in server memory. They are saved in SQLite.
- The SQLite modules in `backend/server/` (`database.py`, `auth.py`, and others) are not connected to `server.py` yet.

## Assumptions to Confirm with Stakeholders

- **The seven units:** Retriever Essentials, Retriever CARE, Off-Campus Student Services, Mosaic Center, Pride Center, Graduate Student Life, and Student Organizations. The list is in `UNITS` at the top of `frontend/src/app.js`.
- **Semester dates:** Spring = Jan 1 – May 31, Summer = Jun 1 – Aug 15, Fall = Aug 16 – Dec 31.
- **Anonymous key:** all units agree to use the same secret salt.
- **Pride Center:** the university does not hold sexual orientation or gender identity data, so the dashboard cannot measure whether the Pride Center reaches LGBTQ+ students.

## Future Work

- Fix bug D-1 and add tests for the parts the 25 tests do not cover (trend charts, reversed dates, search, Data History across computers).
- Run the test suite on every deploy (for example, GitHub Actions).
- Use a hosted database or a paid Render disk so data survives redeploys.
- Use UMBC single sign-on instead of demo passwords.
- Let an Admin approve a Contributor's upload before it is saved.
- Chart notes for events such as midterm week, and a print-friendly report page.

## Previous Versions

- **Sprint 1 prototype:** https://cmsc447-retriever-essentials-dashboard-1.onrender.com/
- **Sprint 1 backend API:** https://cmsc447-retriever-essentials-dashboard.onrender.com/
