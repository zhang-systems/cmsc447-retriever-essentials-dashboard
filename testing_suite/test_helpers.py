
import json
import os
import datetime
import urllib.request
import urllib.error
import http.cookiejar

BASE_URL = "http://127.0.0.1:8000/"
PASSWORD = "Retriever2026!"

RESULTS_DIR = os.environ.get(
    "TEST_RESULTS_DIR",
    os.path.join("testing_suite", "results_essential")
)

os.makedirs(RESULTS_DIR, exist_ok=True)

RESULTS = []
START_TIME = datetime.datetime.now()

FEATURES = {
    "test_login_logout.json": "LOGIN AND LOGOUT",
    "test_registration.json": "REGISTRATION",
    "test_user_management.json": "USER MANAGEMENT",
    "test_roles_permissions.json": "ROLES AND PERMISSIONS",
    "test_csv_upload.json": "CSV UPLOAD",
    "test_dashboard_privacy.json": "DASHBOARD AND PRIVACY",
    "test_data_exports.json": "DATA EXPORTS"
}

EXPECTED_TEST_IDS = [
    "TC01", "TC02", "TC03",
    "TC04", "TC05", "TC06",
    "TC07", "TC08", "TC09",
    "TC10", "TC11", "TC12", "TC13", "TC14", "TC15",
    "TC16", "TC17", "TC18", "TC19", "TC20", "TC21",
    "TC22", "TC23",
    "TC24", "TC25"
]

SUITE_FILE = os.path.join(RESULTS_DIR, "combined_test_report.json")


def start_test_suite():
    """Start a fresh combined report for a new seven-file test run."""

    output = {
        "start": datetime.datetime.now().isoformat(),
        "tests": []
    }

    with open(SUITE_FILE, "w", encoding="utf-8") as file:
        json.dump(output, file, indent=2)


def begin_feature(feature_name):
    """Print the heading for the current feature."""

    print()
    print("=" * 56)
    print(feature_name)
    print("=" * 56)
    print()


def record(uc, test_id, description, test_input, expected, actual, passed):
    """Record one test and print its result."""

    result = {
        "uc": uc,
        "id": test_id,
        "description": description,
        "input": test_input,
        "expected": expected,
        "actual": actual,
        "result": "Pass" if passed else "Fail"
    }

    RESULTS.append(result)

    print(
        test_id,
        "PASS -" if passed else "FAIL -",
        description
    )

    if not passed:
        print("     Expected:", expected)
        print("     Actual:  ", actual)


def api_client():
    cookie_jar = http.cookiejar.CookieJar()

    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(cookie_jar)
    )

    def call(path, data=None):
        url = BASE_URL + path.lstrip("/")

        body = None
        if data is not None:
            body = json.dumps(data).encode("utf-8")

        request = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST" if data is not None else "GET"
        )

        try:
            response = opener.open(request)
            response_body = response.read()
            result = json.loads(response_body or b"{}")
            return response.status, result

        except urllib.error.HTTPError as error:
            response_body = error.read()

            try:
                result = json.loads(response_body or b"{}")
            except json.JSONDecodeError:
                result = {}

            return error.code, result

    return call


def signed_in_client(email, password=PASSWORD):
    call = api_client()

    call("/api/login", {
        "email": email,
        "password": password
    })

    return call


def save_results(filename):
    """Save individual results and update the combined report."""

    end_time = datetime.datetime.now()

    passed = sum(
        test["result"] == "Pass" for test in RESULTS
    )

    failed = sum(
        test["result"] == "Fail" for test in RESULTS
    )

    output = {
        "tests": RESULTS,
        "start": START_TIME.isoformat(),
        "end": end_time.isoformat(),
        "passed": passed,
        "failed": failed,
        "total": len(RESULTS)
    }

    path = os.path.join(RESULTS_DIR, filename)

    with open(path, "w", encoding="utf-8") as file:
        json.dump(output, file, indent=2)

    feature_name = FEATURES.get(filename, filename)

    print()
    print("-" * 56)
    print(feature_name, "SUMMARY")
    print("-" * 56)
    print("TOTAL: ", output["total"])
    print("PASSED:", output["passed"])
    print("FAILED:", output["failed"])
    print("Results saved to:", path)

    # Add this feature's results to the combined report.
    if os.path.exists(SUITE_FILE):
        with open(SUITE_FILE, "r", encoding="utf-8") as file:
            suite = json.load(file)
    else:
        suite = {
            "start": START_TIME.isoformat(),
            "tests": []
        }

    # Replace earlier results for this feature if it is rerun.
    current_ids = {test["id"] for test in RESULTS}

    suite["tests"] = [
        test for test in suite["tests"]
        if test["id"] not in current_ids
    ]

    for test in RESULTS:
        combined_test = dict(test)
        combined_test["feature"] = feature_name
        suite["tests"].append(combined_test)

    suite["end"] = end_time.isoformat()

    with open(SUITE_FILE, "w", encoding="utf-8") as file:
        json.dump(suite, file, indent=2)

    # The final test file prints the complete report.
    if filename == "test_data_exports.json":
        print_combined_report()


def print_combined_report():
    """Print the complete report for all 25 selected tests."""

    if not os.path.exists(SUITE_FILE):
        print("Combined report is not available.")
        return

    with open(SUITE_FILE, "r", encoding="utf-8") as file:
        suite = json.load(file)

    tests = suite.get("tests", [])

    tests_by_id = {
        test["id"]: test
        for test in tests
    }

    print()
    print("=" * 56)
    print("       UMBC RETRIEVER ESSENTIALS DASHBOARD")
    print("                  TEST REPORT")
    print("=" * 56)

    feature_order = [
        "LOGIN AND LOGOUT",
        "REGISTRATION",
        "USER MANAGEMENT",
        "ROLES AND PERMISSIONS",
        "CSV UPLOAD",
        "DASHBOARD AND PRIVACY",
        "DATA EXPORTS"
    ]

    for feature in feature_order:
        print()
        print(feature)

        feature_tests = [
            test for test in tests
            if test.get("feature") == feature
        ]

        feature_tests.sort(
            key=lambda test: test["id"]
        )

        for test in feature_tests:
            status = (
                "PASS"
                if test["result"] == "Pass"
                else "FAIL"
            )

            print(
                test["id"],
                status + " -",
                test["description"]
            )

    passed = sum(
        test["result"] == "Pass" for test in tests
    )

    failed = sum(
        test["result"] == "Fail" for test in tests
    )

    total = len(tests)

    missing = [
        test_id for test_id in EXPECTED_TEST_IDS
        if test_id not in tests_by_id
    ]

    print()
    print("=" * 56)
    print("TOTAL TESTS:", total)
    print("PASSED:     ", passed)
    print("FAILED:     ", failed)

    if missing:
        print("MISSING:    ", ", ".join(missing))
        print("REPORT INCOMPLETE: Run the missing feature tests.")
    elif total == 25:
        print("REPORT COMPLETE: All 25 selected tests are present.")
    else:
        print("REPORT INCOMPLETE: Check the test IDs.")

    print("=" * 56)
    print("Combined report saved to:", SUITE_FILE)
