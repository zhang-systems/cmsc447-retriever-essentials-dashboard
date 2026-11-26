
import os
import csv
import time

from playwright.sync_api import sync_playwright

from test_helpers import (
    BASE_URL,
    PASSWORD,
    signed_in_client,
    record,
    save_results,
    begin_feature
)


RE = "Retriever Essentials"
CARE = "Retriever CARE"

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
        raise RuntimeError(
            "Upload preview did not show the Save button: " + preview
        )

    page.click("#confirmUploadBtn")
    page.wait_for_timeout(1200)

    return " ".join(page.text_content("#uploadResult").split())


def get_kpis(page, unit=None):
    page.click("[data-page=overview]")
    page.wait_for_timeout(400)

    page.select_option("#termFilter", value="Fall 2026")

    if unit is not None:
        page.select_option("#unitFilter", label=unit)

    page.click("#applyBtn")
    page.wait_for_timeout(600)

    return {
        "Unique": page.text_content("#kpiUnique").strip(),
        "Visits": page.text_content("#kpiVisits").strip()
    }


def prepare_test_data():
    # Clear dashboard data only from the isolated test database.
    admin = signed_in_client("staff@umbc.edu")
    status, result = admin("/api/data/clear", {})

    if status != 200:
        raise RuntimeError(
            f"Could not clear test database. HTTP {status}: {result}"
        )

    # Build the same 61 service records used by the original test suite.
    rows = [
        [student_key(100 + i), RE, "2026-08-15", "Pantry Visit"]
        for i in range(12)
    ]

    rows += [
        [student_key(200 + i), RE, "2026-09-10", "Pantry Visit"]
        for i in range(30)
    ]

    rows += [
        [student_key(200 + i), CARE, "2026-10-05", "Case Meeting"]
        for i in range(9)
    ]

    rows += [
        [student_key(210 + i), RE, "2026-10-12", "Pantry Visit"]
        for i in range(10)
    ]

    records_file = write_csv(
        "TC22_TC23_service_records.csv",
        RECORD_HEADER,
        rows
    )

    # Student Attributes: 30 Fall students.
    student_rows = [
        [
            student_key(200 + i),
            "Graduate" if i < 9 else "Undergraduate",
            "COEIT",
            "No",
            "No",
            "Asian",
            "Commuter",
            "No"
        ]
        for i in range(30)
    ]

    students_file = write_csv(
        "TC22_TC23_student_attributes.csv",
        STUDENT_HEADER,
        student_rows
    )

    # Enrollment data for Fall 2026.
    enrollment_rows = [
        ["Fall 2026", "All", "All Students", "13000"],
        ["Fall 2026", "Level", "Undergraduate", "10000"],
        ["Fall 2026", "Level", "Graduate", "3000"]
    ]

    enrollment_file = write_csv(
        "TC22_TC23_enrollment.csv",
        ENROLLMENT_HEADER,
        enrollment_rows
    )

    return records_file, students_file, enrollment_file


def run_tests():

    # Print the feature heading.
    begin_feature("DASHBOARD AND PRIVACY")

    records_file, students_file, enrollment_file = prepare_test_data()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)

        try:
            context, page = login(browser)

            # Upload the three datasets needed for the dashboard.
            records_result = upload_file(page, records_file)
            print("Service Records:", records_result)

            if "61 new records added" not in records_result:
                raise RuntimeError(
                    "The 61 service records were not uploaded successfully."
                )

            students_result = upload_file(page, students_file)
            print("Student Attributes:", students_result)

            enrollment_result = upload_file(page, enrollment_file)
            print("Enrollment:", enrollment_result)

            # TC22: Fall 2026 should contain 30 unique students
            # and 49 total service interactions.
            kpis = get_kpis(page)

            actual = (
                f"{kpis['Unique']} unique students, "
                f"{kpis['Visits']} interactions"
            )

            passed = (
                kpis["Unique"] == "30"
                and kpis["Visits"] == "49"
            )

            record(
                "UC-03",
                "TC22",
                "Valid: Fall 2026 dashboard calculations",
                "Select Fall 2026 and All units",
                "30 unique students and 49 interactions",
                actual,
                passed
            )

            # TC23: Retriever CARE has only 9 unique students.
            # The dashboard should suppress the count as <10.
            care_kpis = get_kpis(page, unit=CARE)

            actual = (
                f"{care_kpis['Unique']} unique students, "
                f"{care_kpis['Visits']} interactions"
            )

            passed = care_kpis["Unique"] == "<10"

            record(
                "UC-03",
                "TC23",
                "Boundary: suppress a department with 9 students",
                "Fall 2026, Retriever CARE",
                "Unique student count displayed as <10",
                actual,
                passed
            )

            context.close()

        finally:
            browser.close()

    # Save individual results and update the combined report.
    save_results("test_dashboard_privacy.json")


if __name__ == "__main__":
    run_tests()
