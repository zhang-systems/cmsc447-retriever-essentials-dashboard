# Retriever Essentials Dashboard — Sprint 2

**CMSC 447 — Software Engineering I, Fall 2026**  
**Team 8:** Zheng Zhang · Mustabshirah Musarrat · Darren Ho

A centralized staff/admin dashboard for UMBC Retriever Support Services. Sprint 2 moves the project from the Sprint 1 requirements/design prototype into an integrated working dashboard with filtering, visualization, CSV upload, duplicate prevention, history, reporting, search, and access-control demonstration.

> **Demo Data Notice:** All dashboard data is synthetic and used for demonstration purposes only. It does not represent actual UMBC student data.

##  Live Sprint 2 Demo

**Open the current Sprint 2 dashboard:**  
https://cmsc447-retriever-essentials-sprint2.onrender.com/

> **Render note:** This project uses a free Render instance. After a period of inactivity, it may take about 50 seconds or more to wake up.

## Sprint 1 → Sprint 2

| Sprint 1 — Foundation | Sprint 2 — Implementation |
| --- | --- |
| Requirements and stakeholder expectations | Working integrated dashboard |
| User stories and epics | Functional filters and KPI calculations |
| Sample CSV structure | CSV upload and duplicate prevention |
| Dashboard prototype | Dynamic charts and recent-data table |
| UML / ER / architecture design | Search, reports, history, and sign-in/out |
| Initial visualization design | Cross-year data and Year-over-Year comparison |

## Sprint 2 Goals

- Turn the Sprint 1 dashboard prototype into a functional staff/admin demo.
- Centralize synthetic service data for Retriever CARE and Essential Needs & Connections.
- Allow administrators to filter information by date, program, and service type.
- Calculate dashboard KPIs from the currently filtered records.
- Support standardized CSV upload while preventing duplicate records.
- Provide data history, reporting, export, search, and navigation features.
- Improve usability for nontechnical users through clear labels, charts, tables, and help content.

## Implemented Features

- Staff demo **Sign In / Sign Out**
- **Search** with clickable navigation and filter actions
- **Month / Quarter / Year** time views
- **Start Date / End Date** filtering
- **Program** and **Service Type** filtering
- Dynamic KPI cards:
  - Total Services
  - Essential Needs
  - Retriever CARE
  - Service Types
- KPI calculation equations displayed on the dashboard
- Service Type comparison visualization
- Service Usage Over Time visualization
- **Year-over-Year Comparison** for the same period across available years
- Standardized **CSV Upload**
- **Duplicate Prevention** using `Department + Date + Service Type + Count`
- **Data History** with import status and actions
- **Recent Data** table with independent vertical scrolling and sticky header
- **Reports** with current filter summary and CSV export
- **Help** page
- Included synthetic 2025 and 2026 datasets for demonstration/testing

## Dashboard Workflow

```text
Sign In
   ↓
Dashboard Overview
   ↓
Select Time / Date / Program / Service Type
   ↓
Apply Filters
   ↓
KPI Cards + Charts + Recent Data Update
   ↓
Upload CSV
   ↓
Validate + Check Duplicates
   ↓
Data History
   ↓
Reports / Export
   ↓
Sign Out
```

## Sprint 2 User Stories Demonstrated

- **Centralized dashboard:** As an authorized staff member, I want to view service data in one dashboard so that I can understand service activity without accessing multiple systems.
- **CSV upload:** As an authorized staff member, I want to upload standardized CSV data so that new service records can be added to the dashboard.
- **Time filtering:** As an administrator, I want to select a time period so that I can analyze service activity for a specific period.
- **Service comparison:** As a staff member, I want to compare service types so that I can understand differences in service usage.
- **Trend visualization:** As a staff member, I want to view service usage over time so that I can identify trends.
- **Reporting:** As an administrator, I want to export the currently filtered data so that I can use it for reporting.

## Testing Performed

Sprint 2 testing focuses on the integrated user workflow:

- Sign-in / sign-out behavior
- Date, program, and service-type filters
- KPI calculations after all active filters are applied
- Month / Quarter / Year views
- Cross-year data and Year-over-Year comparison
- Valid CSV upload
- Duplicate CSV upload and duplicate skipping
- Data History updates
- Search result navigation/actions
- Recent Data scrolling
- Filtered report export

## Technical Stack

| Component | Technology |
| --- | --- |
| Frontend | HTML + CSS + JavaScript |
| Visualization | Chart.js |
| Backend / Local Server | Python |
| Data Input | CSV |
| Prototype Storage | Browser `localStorage` |
| Deployment | Render |
| Project Management | JIRA + GitHub |
| Communication | Microsoft Teams / Discord |

> **Sprint 2 prototype note:** uploaded records and upload history are currently stored in browser `localStorage`. This is suitable for the Sprint 2 demonstration but is not yet a production persistent database.

## Project Structure

```text
CMSC447-Retriever-Essentials-Sprint2/
├── backend/
│   ├── database/
│   ├── routes/
│   └── server/
│       └── server.py
├── frontend/
│   ├── data/
│   │   ├── umbc_rss_synthetic_12_months_2025.csv
│   │   └── umbc_rss_synthetic_12_months_2026.csv
│   ├── src/
│   │   ├── app.js
│   │   └── styles.css
│   └── index.html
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

Demo account:

```text
Email: staff@umbc.edu
Password: Retriever2026!
```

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

1. Sign in with the demo staff account.
2. Show the Overview page and explain the four KPI cards.
3. Change date, program, and service-type filters and show that KPIs/charts update together.
4. Use Search and click a result to demonstrate navigation/filter actions.
5. Upload the included 2025 synthetic CSV.
6. Upload the same file again to demonstrate duplicate prevention.
7. Open Data History and explain imported vs. skipped records.
8. Return to Overview and demonstrate Year-over-Year comparison.
9. Open Reports and export the current filtered data.
10. Sign out.

## Sprint 2 → Next Sprint

Potential next steps include stakeholder feedback, stronger role/permission enforcement, persistent server-side database storage, additional validation and automated testing, and continued UI/UX refinement based on Sprint 2 demo feedback.
