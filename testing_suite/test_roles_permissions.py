
from test_helpers import (
    signed_in_client,
    record,
    save_results,
    begin_feature
)

from playwright.sync_api import sync_playwright


BASE_URL = "http://127.0.0.1:8000/"
RE = "Retriever Essentials"
CARE = "Retriever CARE"
PASSWORD = "Retriever2026!"


# Print the feature heading.
begin_feature("ROLES AND PERMISSIONS")


# --------------------------------------------------
# TC10, TC11, TC12: Contributor permissions
# --------------------------------------------------

contributor = signed_in_client("essentials@umbc.edu")


# TC10: Contributor can upload their own department's records
status, body = contributor(
    "/api/authorize",
    {
        "action": "upload",
        "type": "records",
        "units": [RE]
    }
)

record(
    "UC-10",
    "TC10",
    "Contributor can upload records for their own department",
    "Contributor = Retriever Essentials; upload unit = Retriever Essentials",
    "HTTP 200; upload is authorized",
    f"HTTP {status}, message = {body.get('message', '')}",
    status == 200
)


# TC11: Contributor cannot upload another department's records
status, body = contributor(
    "/api/authorize",
    {
        "action": "upload",
        "type": "records",
        "units": [RE, CARE]
    }
)

message = body.get("message", "")

record(
    "UC-10",
    "TC11",
    "Contributor cannot upload records belonging to another department",
    "Contributor = Retriever Essentials; file contains Retriever Essentials and Retriever CARE",
    "HTTP 403; message identifies Retriever CARE",
    f"HTTP {status}, message = {message}",
    status == 403 and CARE in message
)


# TC12: Contributor cannot upload Student Attributes
status, body = contributor(
    "/api/authorize",
    {
        "action": "upload",
        "type": "students",
        "units": []
    }
)

record(
    "UC-10",
    "TC12",
    "Contributor cannot upload Student Attributes",
    "Contributor attempts to upload a students file",
    "HTTP 403; Admin permission required",
    f"HTTP {status}, message = {body.get('message', '')}",
    status == 403
)


# --------------------------------------------------
# TC13, TC14: Viewer permissions
# --------------------------------------------------

viewer = signed_in_client("viewer@umbc.edu")


# TC13: Viewer cannot upload data
status, body = viewer(
    "/api/authorize",
    {
        "action": "upload",
        "type": "records",
        "units": [RE]
    }
)

record(
    "UC-11",
    "TC13",
    "Viewer cannot upload dashboard data",
    "Viewer attempts to upload Retriever Essentials records",
    "HTTP 403; upload is denied",
    f"HTTP {status}, message = {body.get('message', '')}",
    status == 403
)


# TC14: Viewer cannot access the user-management API
status, body = viewer("/api/users")

record(
    "UC-11",
    "TC14",
    "Viewer cannot access the user-management API",
    "Viewer sends GET /api/users",
    "HTTP 403; only Admin can manage users",
    f"HTTP {status}, message = {body.get('message', '')}",
    status == 403
)


# --------------------------------------------------
# TC15: Viewer cannot see editing and Admin menus
# --------------------------------------------------

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()

    context = browser.new_context(
        viewport={"width": 1300, "height": 850}
    )

    page = context.new_page()

    page.goto(BASE_URL)
    page.wait_for_selector("#loginEmail")

    page.fill("#loginEmail", "viewer@umbc.edu")
    page.fill("#loginPassword", PASSWORD)
    page.click("#loginBtn")

    page.wait_for_selector(
        "#appShell:not(.hidden-app)",
        timeout=8000
    )

    page.wait_for_timeout(600)

    hidden = page.evaluate("""
        [...document.querySelectorAll(
            '[data-editor-only], [data-admin-only]'
        )].every(element => element.offsetParent === null)
    """)

    record(
        "UC-11",
        "TC15",
        "Viewer does not see Upload Data or Manage Users menus",
        "Sign in to the dashboard as viewer@umbc.edu",
        "Upload Data and Manage Users menus are hidden",
        f"All editor-only and Admin-only elements hidden = {hidden}",
        hidden
    )

    context.close()
    browser.close()


# Save individual results and update the combined report.
save_results("test_roles_permissions.json")
