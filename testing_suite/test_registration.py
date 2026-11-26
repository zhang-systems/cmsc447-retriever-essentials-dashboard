
import time

from test_helpers import (
    api_client,
    record,
    save_results,
    begin_feature
)


# Print the feature heading.
begin_feature("REGISTRATION")


# Unique email addresses prevent conflicts when rerunning this test file.
suffix = str(int(time.time() * 1000))

pending_email = f"pending{suffix}@umbc.edu"
short_password_email = f"short{suffix}@umbc.edu"

call = api_client()


# TC04: Valid access request
status, body = call("/api/request-access", {
    "email": pending_email,
    "name": "Registration Test User",
    "unit": "Pride Center",
    "password": "abcdefgh",
    "title": ""
})

message = body.get("message", "")

record(
    "UC-8",
    "TC04",
    "Valid registration request",
    f"{pending_email} / abcdefgh",
    "HTTP 200; request saved as Pending",
    f"HTTP {status}, message = {message}",
    status == 200
)


# TC05: Password below the minimum length
status, body = call("/api/request-access", {
    "email": short_password_email,
    "name": "Short Password Test",
    "unit": "Pride Center",
    "password": "abcdefg",
    "title": ""
})

message = body.get("message", "")

record(
    "UC-8",
    "TC05",
    "Registration rejects a 7-character password",
    f"{short_password_email} / abcdefg",
    "HTTP 400; password is too short",
    f"HTTP {status}, message = {message}",
    status == 400
)


# TC06: Pending user cannot sign in before approval
status, body = call("/api/login", {
    "email": pending_email,
    "password": "abcdefgh"
})

message = body.get("message", "")

record(
    "UC-8",
    "TC06",
    "Pending user cannot log in before Admin approval",
    f"{pending_email} / abcdefgh",
    "HTTP 403; account is waiting for approval",
    f"HTTP {status}, message = {message}",
    status == 403
)


# Save individual results and update the combined report.
save_results("test_registration.json")
