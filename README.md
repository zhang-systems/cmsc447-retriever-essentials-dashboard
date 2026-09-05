# Retriever Essentials Dashboard

CMSC 447 — Software Engineering I, Fall 2026

A dashboard for UMBC's Dean of Students office to view service data from departments like Retriever Essentials and CARE in one place — upload CSVs, see charts, and filter by time range.

**Team:** Zheng Zhang · Mustabshirah Musarrat · Darren Ho

---

## Live demo

**Prototype (no setup needed):** https://cmsc447-retriever-essentials-dashboard-1.onrender.com/

Click through all 7 screens right in the browser. Upload and Dashboard are wired to the real backend hosted at Render — try uploading a CSV and it will actually validate, store, and reflect real numbers on the dashboard.

**Backend API:** https://cmsc447-retriever-essentials-dashboard.onrender.com

Note: this is a free Render instance, so it may take 30–60 seconds to wake up if it's been idle. If the prototype's Upload or Dashboard seem stuck the first time, wait a moment and try again.

---

## How to view locally

**Smoke test:** Download `smoke_test/index.html`, double-click to open in browser.

**Prototype:** Download `prototype/index.html`, double-click to open in browser. By default it's already pointed at the live Render backend above, so it works without running anything locally.

---

## Project structure

```
cmsc447-project/
├── backend/         Flask API - handles CSV upload, PII checks, and data storage
├── smoke_test/      Web page to test the backend's upload and validation
└── prototype/       Clickable walkthrough of all 7 UI screens (no backend needed)
```

---

## Backend

The backend accepts a CSV upload, checks it for student names/IDs (FERPA protection), stores clean data in a database, and serves it back to the dashboard.

**Required CSV columns:** `Department, Date, Service Type, Count, Food Weight`

### Setup (running the backend locally, for development)

```
cd backend
pip install -r requirements.txt
python app.py
```

Server runs at `http://127.0.0.1:5000`. Visit that address in a browser — you should see `{"status": "ok"}`.

To point `prototype/index.html` at your local backend instead of the live Render one, change the `API_BASE` line near the bottom of the file's `<script>` section to `http://127.0.0.1:5000`.

### Endpoints

| Endpoint | Method | What it does |
|---|---|---|
| `/` | GET | Health check |
| `/upload` | POST | Upload a CSV file (form field: `file`) |
| `/data?department=all` | GET | Get all records, or filter by department name |

---

## Smoke test

A simple web page for checking that the backend works — no Postman needed.

### How to use

1. Make sure the backend is running (`python app.py`)
2. Open `smoke_test/index.html` in a browser
3. Drag in a CSV, or click **Valid CSV** / **PII CSV** to run the saved test files
4. Check the results against the checklist at the bottom

**What it tests:**
- Backend is reachable
- A clean CSV uploads successfully
- A CSV with student info gets rejected

---

## Prototype

A clickable walkthrough of the full dashboard design — all 7 screens from login to the enhanced dashboard, styled in UMBC's black and gold.

### How to use

1. Open `prototype/index.html` in a browser, or just visit the [live demo link](https://cmsc447-retriever-essentials-dashboard-1.onrender.com/) above. Use the nav bar or the Previous/Next buttons to move through the screens:

1. Login
2. Empty state
3. Upload — **real**, calls `POST /upload` on the backend
4a. Upload rejected (PII detected) — shows the backend's real error message
4b. Upload success — shows the backend's real row count
5. Loading
6. Dashboard (core) — **real**, calls `GET /data?department=all` and computes totals/chart bars from actual uploaded rows
7. Dashboard (enhanced) — export, timestamp, compare-to-last-period *(bonus, not required for v1, still static)*

This is the project skeleton: all 7 screens exist and are wired together, and Upload + Dashboard are connected to the real Flask backend. Login, Empty state, Loading, and the enhanced dashboard extras are still static placeholders — real logic for those comes in later sprints.

---

## Tech stack

- **Frontend:** React (planned) / static HTML for prototype and smoke test
- **Backend:** Flask (Python)
- **Database:** SQLite

**Why:** Python's pandas library makes CSV parsing and PII detection simple, Flask is lightweight for a small API, and SQLite needs no separate setup for development.
