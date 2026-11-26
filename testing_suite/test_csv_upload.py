
import os
import csv
import time

from playwright.sync_api import sync_playwright

from test_helpers import (
    record,
    save_results,
    begin_feature
)


BASE_URL = "http://127.0.0.1:8000/"
PASSWORD = "Retriever2026!"

RE = "Retriever Essentials"
CARE = "Retriever CARE"

HEADER = ["Student_Key", "Unit", "Date", "Activity_Type"]

RESULTS_DIR = os.path.join("testing_suite", "results_essential")
FILES_DIR = os.path.join(RESULTS_DIR, "files")
os.makedirs(FILES_DIR, exist_ok=True)

# Generate a different group of valid Student_Key values on every run.
BASE_KEY = time.time_ns() & 0xFFFFFFFF


def student_key(number):
    return "S" + format((BASE_KEY + number) & 0xFFFFFFFF, "08x")


def write_csv(filename, header, rows):
    path = os.path.join(FILES_DIR, filename)

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)

    return path


def login(browser, email):
    context = browser.new_context(
        viewport={"width": 1300, "height": 850},
        accept_downloads=True
    )

    page = context.new_page()
    page.goto(BASE_URL)

    page.wait_for_selector("#loginEmail")
    page.fill("#loginEmail", email)
    page.fill("#loginPassword", PASSWORD)
    page.click("#loginBtn")

    page.wait_for_selector("#appShell:not(.hidden-app)", timeout=10000)
    page.wait_for_timeout(500)

    return context, page


def upload(page, filepath, confirm=False):
    page.click("[data-page=upload]")
    page.wait_for_timeout(300)

    page.set_input_files("#csvFile", filepath)
    page.wait_for_timeout(1000)

    result = " ".join(page.text_content("#uploadResult").split())

    if confirm and page.query_selector("#confirmUploadBtn"):
        page.click("#confirmUploadBtn")
        page.wait_for_timeout(1200)
        result = " ".join(page.text_content("#uploadResult").split())

    elif page.query_selector("#cancelUploadBtn"):
        page.click("#cancelUploadBtn")
        page.wait_for_timeout(300)

    return result


def run_tests():

    # Print the feature heading.
    begin_feature("CSV UPLOAD")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)

        try:
            context, page = login(browser, "staff@umbc.edu")

            # TC16: One valid service record.
            file16 = write_csv(
                "TC16_valid_record.csv",
                HEADER,
                [[student_key(1), RE, "2026-10-01", "Pantry Visit"]]
            )

            result = upload(page, file16)

            passed = "1 new" in result and "0 invalid" in result

            record(
                "UC-01", "TC16",
                "Valid: one correct service record",
                "One valid Retriever Essentials record",
                "1 new, 0 invalid",
                result[:250],
                passed
            )

            # TC17: Reject a file that does not have a CSV extension.
            file17 = os.path.join(FILES_DIR, "TC17_records.txt")

            with open(file17, "w", encoding="utf-8") as f:
                f.write(",".join(HEADER) + "\n")
                f.write(
                    f"{student_key(2)},{RE},2026-10-01,Pantry Visit\n"
                )

            result = upload(page, file17)

            passed = "Not a CSV file" in result

            record(
                "UC-01", "TC17",
                "Invalid: file is not .csv",
                "Upload records.txt",
                "Not a CSV file",
                result[:250],
                passed
            )

            # TC18: Reject a CSV containing an Email column.
            file18 = write_csv(
                "TC18_email_column.csv",
                HEADER + ["Email"],
                [[
                    student_key(3),
                    RE,
                    "2026-10-01",
                    "Pantry Visit",
                    "test@umbc.edu"
                ]]
            )

            result = upload(page, file18)

            passed = "personal information" in result.lower()

            record(
                "UC-01", "TC18",
                "Invalid: CSV contains an Email column",
                "Valid service columns plus Email",
                "Rejected because of personal information",
                result[:250],
                passed
            )

            # TC19: Two identical records in the same file.
            duplicate_row = [
                student_key(4),
                RE,
                "2026-10-02",
                "Pantry Visit"
            ]

            file19 = write_csv(
                "TC19_duplicate_rows.csv",
                HEADER,
                [duplicate_row, duplicate_row]
            )

            result = upload(page, file19)

            passed = "1 new" in result and "1 duplicates" in result

            record(
                "UC-01", "TC19",
                "Boundary: same record appears twice in one file",
                "Two identical service records",
                "1 new, 1 duplicate",
                result[:250],
                passed
            )

            # TC20: Upload and save a 61-record dataset.
            rows = []

            # Summer 2026: 12 Retriever Essentials records.
            rows += [
                [
                    student_key(100 + i),
                    RE,
                    "2026-08-15",
                    "Pantry Visit"
                ]
                for i in range(12)
            ]

            # Fall 2026: 30 Retriever Essentials records.
            rows += [
                [
                    student_key(200 + i),
                    RE,
                    "2026-09-10",
                    "Pantry Visit"
                ]
                for i in range(30)
            ]

            # Fall 2026: 9 Retriever CARE records.
            rows += [
                [
                    student_key(200 + i),
                    CARE,
                    "2026-10-05",
                    "Case Meeting"
                ]
                for i in range(9)
            ]

            # Fall 2026: 10 additional Retriever Essentials records.
            rows += [
                [
                    student_key(210 + i),
                    RE,
                    "2026-10-12",
                    "Pantry Visit"
                ]
                for i in range(10)
            ]

            file20 = write_csv("TC20_61_records.csv", HEADER, rows)

            result = upload(page, file20, confirm=True)

            passed = (
                len(rows) == 61
                and "61 new records added" in result
            )

            record(
                "UC-01", "TC20",
                "Valid: upload and confirm a 61-record CSV file",
                "61 valid service records",
                "61 new records added",
                result[:250],
                passed
            )

            context.close()

            # TC21: Contributor cannot upload another department's records.
            contributor_context, contributor_page = login(
                browser,
                "essentials@umbc.edu"
            )

            mixed_rows = [
                [
                    student_key(400),
                    RE,
                    "2026-10-21",
                    "Pantry Visit"
                ],
                [
                    student_key(401),
                    CARE,
                    "2026-10-21",
                    "Case Meeting"
                ]
            ]

            file21 = write_csv(
                "TC21_mixed_department.csv",
                HEADER,
                mixed_rows
            )

            result = upload(contributor_page, file21)

            passed = (
                "Not allowed" in result
                and CARE in result
            )

            record(
                "UC-10", "TC21",
                "Invalid: Contributor uploads a file containing another department",
                "One Retriever Essentials row and one Retriever CARE row",
                "Upload blocked and Retriever CARE identified",
                result[:250],
                passed
            )

            contributor_context.close()

        finally:
            browser.close()

    # Save individual results and update the combined report.
    save_results("test_csv_upload.json")


if __name__ == "__main__":
    run_tests()
