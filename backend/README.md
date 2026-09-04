# Backend Setup

## Install
```
pip install -r requirements.txt
```

## Run
```
python app.py
```
Server runs at http://127.0.0.1:5000

## Endpoints
- `POST /upload` — upload a CSV file (field name: `file`)
- `GET /data?department=all` — get all records, or filter by department name
- `GET /` — health check

## CSV format required
Columns: Department, Date, Service Type, Count, Food Weight

Files with columns like "Student Name", "Student ID", "Email" will be rejected automatically.
