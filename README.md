# Dean of Students Impact Dashboard — Sprint 2

**CMSC 447 — Software Engineering I, Fall 2026**  
**Team 8:** Zheng Zhang · Mustabshirah Musarrat · Darren Ho

A centralized, privacy-safe staff/admin dashboard for the UMBC Dean of Students portfolio. Sprint 2 moves the project from the Sprint 1 requirements/design prototype into a working dashboard that shows unique student reach, overlap between units, demand over the academic calendar, and representation compared with enrollment. It is built on standardized CSV uploads that departments can keep using after the class ends.

> **Demo Data Notice:** All dashboard data is synthetic and used for demonstration purposes only. It does not represent actual UMBC student data.

## Live Sprint 2 Demo

**Open the current Sprint 2 dashboard:**  
https://cmsc447-retriever-essentials-sprint2.onrender.com/

> **Render note:** This project uses a free Render instance. After a period of inactivity, it may take about 50 seconds or more to wake up.

## Sprint 1 → Sprint 2

| Sprint 1 — Foundation | Sprint 2 — Implementation |
| --- | --- |
| Requirements and stakeholder expectations | Working portfolio dashboard for 7 Dean of Students units |
| User stories and epics | Unique students, multi-unit overlap, and participation rate |
| Sample CSV structure | Three standardized uploads: Service Records, Student Attributes, Enrollment |
| Dashboard prototype | Dynamic charts: reach by unit, reach by semester, first-time vs returning |
| UML / ER / architecture design | Representation vs enrollment with small-cell privacy protection |
| Initial visualization design | Upload validation, duplicate prevention, history, reports, search, sign-in/out |

## Stakeholder Update (October 2026)

After meeting with Dr. Diaz, the stakeholders shared this problem statement:

> The Dean of Students portfolio's seven units serve thousands of students each year, but their data sits in disconnected systems with no shared view of reach, demand, or overlap. The dashboard should provide a single, privacy-safe view of portfolio-level reach and unit-level trends, built on standardized uploads that departments can sustain after the class ends.

We were asked to build our own simulated dataset and keep moving. Here is where each sample question is answered:

| Stakeholder question | Where to look |
| --- | --- |
| 1. How many unique students does the portfolio reach each semester, and how many are served by more than one unit? | KPIs **Unique Students Reached** and **Served by 2+ Units**; **Reach by Semester**; **How Many Units Does Each Student Use?** with the most common unit pairs |
| 2. Which student populations are underrepresented relative to enrollment? | **Representation vs Enrollment** with All units selected. Groups with an index below 0.80 are flagged *Under* |
| 3. Retriever Essentials: unique and repeat students each month, and how demand changes across the academic calendar | **First-time vs Returning Students by Month** with Retriever Essentials selected; semester labels sit under the months |
| 4. What share of students take part in engagement programs, and are Mosaic, Graduate Student Life, and the Pride Center reaching their populations? | Select *All Engagement & Belonging units* to see the **Participation Rate**; select one unit and use **Representation vs Enrollment** |

## Sprint 2 Goals

- Turn the Sprint 1 prototype into a working staff/admin dashboard.
- Answer the stakeholders' four sample questions with simulated data.
- Count **unique students**, not just service totals, while keeping students anonymous.
- Let departments upload standardized CSV files that are validated and checked for duplicates.
- Compare the students served with the students enrolled, by semester and by group.
- Protect privacy: no names or campus IDs, and small groups are hidden.
- Keep the dashboard usable for nontechnical staff with clear labels, charts, and help content.

## Implemented Features

- Staff demo **Sign In / Sign Out**
- **Role-based access** (checked by the server):
  - **Viewer:** sees the dashboard and exports reports
  - **Contributor:** also uploads and removes Service Records for **their own unit only**
  - **Admin:** everything, plus Student Attributes, Enrollment, sample data, Clear All Data, and users
- **Manage Users** page (Admin): add users, change role and unit, delete users, approve or reject access requests
- **Request access** on the sign-in page; the account stays pending until an Admin approves it
- **Month-over-month strip** on the Overview: unique students, interactions, and first-time students for the last full month vs the month before (numbers only, no conclusions)
- **Search** for pages, units, and semesters
- **Semester** filter (Spring / Summer / Fall) plus **Start Date / End Date**
- **Unit** filter: all units, one area (Basic Needs or Engagement & Belonging), or one unit
- KPI cards:
  - Unique Students Reached (with change vs the same dates last year)
  - Served by 2+ Units
  - Participation Rate (unique students ÷ students enrolled that semester)
  - Total Interactions
- **Unique Students by Unit**, with change vs the same dates last year
- **How Many Units Does Each Student Use?** and the most common unit pairs
- **Reach by Semester** with the share of enrolled students reached
- **First-time vs Returning Students by Month** for any unit
- **Representation vs Enrollment** by Level, Race / Ethnicity, First-Generation, Pell, Residency, Transfer, or College
- **Small-cell suppression:** any group under 10 students is shown as `<10`, and one more group is hidden when needed so the hidden number can't be worked out from the total
- Dashboard **starts empty**; three upload types fill it, or **Load Sample Data** fills it in one click
- **One upload box:** drag and drop or browse; the file type is detected from its columns, and a preview shows new, duplicate, updated, invalid, and replaced counts before **Confirm Upload**
- **Downloadable templates** for the three file types
- **Upload validation:** rejects files with name, campus ID, or email columns; checks each row's key, unit, date, and activity
- **Duplicate Prevention** using `Student_Key + Unit + Date + Activity_Type`
- **Data History** with file type, records imported, status, and who uploaded it
- **Reports** with a filter summary and two exports (reach summary and representation table), counts only
- **Help** page
- Data saved in the browser (IndexedDB), with **Clear All Data**

## Data: Three Uploads

| File type | Who provides it | Columns | What happens on upload |
| --- | --- | --- | --- |
| 1. Service Records | Each unit | Student_Key, Unit, Date, Activity_Type | New rows are added; duplicates are skipped |
| 2. Student Attributes | Institutional Research | Student_Key, Level, College, First_Gen, Pell_Eligible, Race_Ethnicity, Residency, Transfer | New students are added; an existing key is updated |
| 3. Enrollment | Institutional Research | Term, Dimension, Group, Enrolled | Replaces the numbers for every term in the file |

- With only Service Records loaded, reach, overlap, and the monthly chart work. Participation rate needs Enrollment. Representation needs Student Attributes and Enrollment. The dashboard says which file is missing instead of showing a misleading 0.
- **Student_Key** is an anonymous ID (for example `S3fa91c0e`). Every unit makes it from the campus ID with the same secret salt using `tools/make_student_key.py`, so the same student gets the same key in every unit's file.

### Sample data (synthetic)

`frontend/data/sample/` (regenerate with `python tools/generate_synthetic_data.py`; the seed is fixed):

- `service_records.csv`: about 8,900 interactions, Jan 2025 – Sep 2026, for a campus of about 2,900 students (20% of UMBC's size)
- `students.csv`: attributes for the about 2,300 students in the records
- `enrollment.csv`: headcount per semester and group (6 semesters)

`sample_uploads/` (for the demo):

- `portfolio_2026-10-01_to_2026-10-09.csv`: new October records (upload once to add, again to see duplicates skipped)
- `test_invalid_rows.csv`: bad key, unknown unit, bad date, empty activity
- `test_contains_pii.csv`: has Student Name and Email columns; the whole file is rejected

## Dashboard Workflow

```text
Sign In
   ↓
Upload Data (Service Records → Student Attributes → Enrollment)
   ↓
Validate + Check Duplicates
   ↓
Portfolio Overview
   ↓
Select Semester / Dates / Unit
   ↓
KPI Cards + Unit, Overlap, Semester, Monthly, and Representation Charts Update
   ↓
Data History
   ↓
Reports / Export
   ↓
Sign Out
```

## Sprint 2 User Stories Demonstrated

- **Portfolio reach:** As the Dean of Students, I want to see how many unique students our units reach each semester so that I can report the portfolio's impact.
- **Overlap:** As the Dean of Students, I want to see how many students use more than one unit so that I can understand shared need and coordinate services.
- **Demand over time:** As the Retriever Essentials director, I want to see first-time and returning students by month so that I can plan staffing and supplies around the academic calendar.
- **Representation:** As an administrator, I want to compare the students we serve with enrollment so that I can find underrepresented populations.
- **Standardized upload:** As a unit staff member, I want to upload a standard CSV without student names or IDs so that our data is added safely and is not counted twice.
- **Privacy-safe reporting:** As an administrator, I want to export summary counts with small groups hidden so that I can share reports without exposing individual students.

## Testing Performed

Sprint 2 testing focuses on the integrated user workflow:

- Sign-in / sign-out behavior
- Roles: a Contributor's file with another unit's rows is rejected; a Contributor cannot upload Student Attributes or Enrollment; a Viewer has no Upload page; Manage Users is Admin-only
- Access request → pending sign-in blocked → Admin approves as Contributor → user signs in
- Empty start: all KPIs show 0 and each chart shows an upload message
- Uploading each of the three file types with automatic type detection, preview, and confirm; rejecting a file whose columns match no type
- Missing-file messages (for example, Participation Rate before Enrollment is uploaded)
- Rejecting files with personal information columns
- Rejecting invalid rows (campus-ID-like key, unknown unit, bad date, empty activity)
- Duplicate upload and duplicate skipping
- Data persists after a page reload; Clear All Data empties the dashboard
- Semester, date, and unit filters
- KPI values checked against an independent Python calculation (unique students, multi-unit students, interactions)
- Small-cell suppression (`<10`)
- Search navigation, Data History, and both report exports

## Technical Stack

| Component | Technology |
| --- | --- |
| Frontend | HTML + CSS + JavaScript |
| Visualization | Custom HTML/CSS charts |
| Backend / Local Server | Python (standard library only) |
| Data Input | CSV (three standardized file types) |
| Prototype Storage | Browser IndexedDB |
| Synthetic Data / Key Tools | Python scripts in `tools/` |
| Deployment | Render |
| Project Management | JIRA + GitHub |
| Communication | Microsoft Teams / Discord |

> **Sprint 2 prototype note:** data is stored in the browser's IndexedDB, so each browser keeps its own copy and data is not shared between users. This is suitable for the Sprint 2 demonstration but is not yet a production shared database.

## Project Structure

```text
cmsc447-retriever-essentials-dashboard/
├── backend/
│   ├── app.py                         Sprint 1 Flask prototype (old schema, not used)
│   └── server/
│       └── server.py                  Serves the dashboard, sign-in, roles, and users
├── frontend/
│   ├── data/
│   │   └── sample/
│   │       ├── service_records.csv
│   │       ├── students.csv
│   │       └── enrollment.csv
│   ├── src/
│   │   ├── app.js
│   │   └── styles.css
│   └── index.html
├── sample_uploads/                    Demo and test upload files
├── tools/
│   ├── generate_synthetic_data.py     Rebuilds the sample data
│   └── make_student_key.py            Turns campus IDs into anonymous keys
├── render.yaml
├── requirements.txt
└── README.md
```

## Run Locally

From the project root:

```powershell
python backend/server/server.py
```

Open:

```text
http://127.0.0.1:8000
```

Demo accounts (password for all: `Retriever2026!`; click one on the sign-in page to fill it):

| Role | Email | Unit |
| --- | --- | --- |
| Admin | staff@umbc.edu | All units |
| Contributor | essentials@umbc.edu | Retriever Essentials |
| Contributor | care@umbc.edu | Retriever CARE |
| Viewer | viewer@umbc.edu | All units |

Users are demo accounts kept in server memory. Added users and approved requests reset when the server restarts.

## Make an Upload File from a Unit's Export

```powershell
python tools/make_student_key.py unit_export.csv upload.csv --id-column "Campus ID" --salt-file salt.txt
```

`unit_export.csv` needs a campus ID column plus `Unit`, `Date`, and `Activity_Type`. The ID column is replaced by `Student_Key`. Keep `salt.txt` private and never commit it.

## Deploy to Render

The repository includes `render.yaml` and is prepared for a Render Web Service.

Manual configuration:

- **Runtime:** Python
- **Build Command:** `echo No external Python packages required`
- **Start Command:** `python backend/server/server.py`
- **Health Check Path:** `/api/session`

The server reads Render's `PORT` environment variable and binds to `0.0.0.0`.

### Previous Sprint

**Sprint 1 Prototype:**  
https://cmsc447-retriever-essentials-dashboard-1.onrender.com/

**Sprint 1 Backend API:**  
https://cmsc447-retriever-essentials-dashboard.onrender.com/

Sprint 1 is preserved as the earlier prototype/foundation version, while `main` contains the current Sprint 2 implementation.

## Suggested Sprint 2 Demo Flow

1. Sign in with the demo staff account. Show that the dashboard starts empty.
2. On Upload Data, drop `service_records.csv` in the upload box. Show that it is detected as **Service Records**, review the preview counts, and click **Confirm Upload**. Reach and overlap appear, but Participation Rate asks for Enrollment.
3. Drop `students.csv` and `enrollment.csv` the same way; each is detected automatically. Uploading `enrollment.csv` again shows a "Will replace" warning.
4. On the Overview, explain the four KPI cards for the current semester (Question 1).
5. Show **Representation vs Enrollment** for All units (Question 2).
6. Select Retriever Essentials and show **First-time vs Returning by Month** (Question 3).
7. Select Graduate Student Life or Mosaic Center and show its representation table (Question 4).
8. Upload `sample_uploads/portfolio_2026-10-01_to_2026-10-09.csv`, then upload it again to show duplicates skipped.
9. Upload `test_contains_pii.csv` and `test_invalid_rows.csv` to show the privacy and row checks.
10. Open Data History, then Reports, and export the reach summary.
11. Open **Manage Users** and show the three roles.
12. Sign out, sign in as `essentials@umbc.edu`, and upload `portfolio_2026-10-01_to_2026-10-09.csv`. It is rejected because it has other units' rows. Show that Student Attributes is also rejected.
13. Sign in as `viewer@umbc.edu` and show that Upload Data is hidden.

## Assumptions to Confirm with Stakeholders

- **The seven units.** We used Retriever Essentials, Retriever CARE, Off-Campus Student Services, Mosaic Center, Pride Center, Graduate Student Life, and Student Organizations. The list is in `UNITS` at the top of `frontend/src/app.js`.
- **Semester dates:** Spring = Jan 1 – May 31, Summer = Jun 1 – Aug 15, Fall = Aug 16 – Dec 31.
- **Anonymous key:** all units agree to use the same secret salt.
- **Pride Center:** the institution does not hold sexual orientation or gender identity data, so the dashboard cannot measure whether the Pride Center reaches LGBTQ+ students.

## Sprint 2 → Next Sprint

Next steps include confirming the unit list and data fields with stakeholders, replacing browser storage with a shared server-side database (so role checks also protect the stored data, and users are saved), letting users edit their own profile, more automated testing, and continued UI/UX refinement based on demo feedback.
