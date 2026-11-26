
import os
import csv
import time

from playwright.sync_api import sync_playwright
from test_helpers import (
    BASE_URL,
    PASSWORD,
    record,
    save_results,
    begin_feature
)

RE = "Retriever Essentials"

RECORD_HEADER = ["Student_Key", "Unit", "Date", "Activity_Type"]

STUDENT_HEADER = [
    "Student_Key", "Level", "College", "First_Gen",
    "Pell_Eligible", "Race_Ethnicity", "Residency", "Transfer"
]

ENROLLMENT_HEADER = ["Term", "Dimension", "Group", "Enrolled"]

RESULTS_DIR = os.path.join("testing_suite", "results_essential")
FILES_DIR = os.path.join(RESULTS_DIR, "files")
os.makedirs(FILES_DIR, exist_ok=True)

BASE_KEY = time.time_ns() & 0xFFFFFFFF


def student_key(number):
    return "S" + format((BASE_KEY + number) & 0xFFFFFFFF, "08x")


def write_csv(filename, header, rows):
    path = os.path.abspath(os.path.join(FILES_DIR, filename))

    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)

    return path


def login(browser):
    context = browser.new_context(
        viewport={"width": 1300, "height": 850},
        accept_downloads=True
    )

    page = context.new_page()
    page.goto(BASE_URL)

    page.wait_for_selector("#loginEmail")
    page.fill("#loginEmail", "staff@umbc.edu")
    page.fill("#loginPassword", PASSWORD)
    page.click("#loginBtn")

    page.wait_for_selector(
        "#appShell:not(.hidden-app)",
        timeout=10000
    )
    page.wait_for_timeout(500)

    return context, page


def upload_file(page, filepath):
    page.click("[data-page=upload]")
    page.wait_for_timeout(300)

    page.set_input_files("#csvFile", filepath)
    page.wait_for_timeout(1000)

    preview = " ".join(page.text_content("#uploadResult").split())

    if not page.query_selector("#confirmUploadBtn"):
        raise RuntimeError("Upload preview failed: " + preview)

    page.click("#confirmUploadBtn")
    page.wait_for_timeout(1200)

    result = " ".join(page.text_content("#uploadResult").split())

    if "new records added" not in result and "students added" not in result and "loaded for" not in result:
        raise RuntimeError("Upload did not complete successfully: " + result)

    return result


def prepare_data(page):
    # Create 20 new students with two demographic groups.
    records = []
    students = []

    for i in range(20):
        key = student_key(i)

        records.append([
            key,
            RE,
            "2026-09-15",
            "Pantry Visit"
        ])

        students.append([
            key,
            "Graduate" if i < 10 else "Undergraduate",
            "COEIT",
            "No",
            "No",
            "Asian" if i < 10 else "White",
            "Commuter",
            "No"
        ])

    enrollment = [
        ["Fall 2026", "All", "All Students", "13000"],
        ["Fall 2026", "Level", "Graduate", "3000"],
        ["Fall 2026", "Level", "Undergraduate", "10000"],
        ["Fall 2026", "Race_Ethnicity", "Asian", "2000"],
        ["Fall 2026", "Race_Ethnicity", "White", "5000"]
    ]

    records_file = write_csv(
        "TC24_TC25_records.csv",
        RECORD_HEADER,
        records
    )

    students_file = write_csv(
        "TC24_TC25_students.csv",
        STUDENT_HEADER,
        students
    )

    enrollment_file = write_csv(
        "TC24_TC25_enrollment.csv",
        ENROLLMENT_HEADER,
        enrollment
    )

    print("Service Records:", upload_file(page, records_file))
    print("Student Attributes:", upload_file(page, students_file))
    print("Enrollment:", upload_file(page, enrollment_file))


def export_csv(page, button_id, filename):
    with page.expect_download(timeout=15000) as download_info:
        page.click(button_id)

    download = download_info.value
    path = os.path.abspath(os.path.join(FILES_DIR, filename))
    download.save_as(path)

    with open(path, "r", newline="", encoding="utf-8-sig") as file:
        rows = list(csv.reader(file))

    return rows, path


def run_tests():
    begin_feature("DATA EXPORTS")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)

        try:
            context, page = login(browser)

            prepare_data(page)

            # Open the Reports page.
            page.click("[data-page=reports]")
            page.wait_for_timeout(600)

            # TC24: Reach Summary must not expose Student_Key.
            reach_rows, reach_path = export_csv(
                page,
                "#reportExportBtn",
                "TC24_reach_summary.csv"
            )

            reach_header = reach_rows[0] if reach_rows else []

            has_student_key = any(
                "key" in column.lower()
                for column in reach_header
            )

            actual = (
                "CSV header: " + ", ".join(reach_header)
                if reach_header
                else "CSV file is empty"
            )

            record(
                "UC-4",
                "TC24",
                "Valid: Reach Summary export protects student identifiers",
                "Export Reach Summary CSV",
                "CSV contains no Student_Key or other Key column",
                actual,
                bool(reach_header) and not has_student_key
            )

            # TC25: Representation export must contain at least 2 data rows.
            representation_rows, representation_path = export_csv(
                page,
                "#repExportBtn",
                "TC25_representation.csv"
            )

            data_row_count = max(0, len(representation_rows) - 1)

            actual = (
                f"{data_row_count} data rows in Representation CSV"
            )

            record(
                "UC-4",
                "TC25",
                "Valid: Representation export contains demographic groups",
                "Export Representation Table CSV",
                "At least 2 data rows",
                actual,
                data_row_count >= 2
            )

            context.close()

        finally:
            browser.close()

    save_results("test_data_exports.json")


if __name__ == "__main__":
    run_tests()
