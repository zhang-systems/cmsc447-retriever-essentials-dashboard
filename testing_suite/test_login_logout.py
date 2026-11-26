

from test_helpers import (
    api_client,
    record,
    save_results,
    signed_in_client,
    PASSWORD,
    start_test_suite,
    begin_feature
)


# Start a fresh combined report for this complete test run.
start_test_suite()

# Print the feature heading.
begin_feature("LOGIN AND LOGOUT")


# TC01: Active Admin can sign in
call = api_client()

status, body = call("/api/login", {
    "email": "staff@umbc.edu",
    "password": PASSWORD
})

role = body.get("user", {}).get("role")

record(
    "UC-7",
    "TC01",
    "Active Admin can log in",
    "staff@umbc.edu / correct password",
    "HTTP 200 and role Admin",
    f"HTTP {status}, role = {role}",
    status == 200 and role == "Admin"
)


# TC02: Incorrect password is rejected
call = api_client()

status, body = call("/api/login", {
    "email": "staff@umbc.edu",
    "password": "WrongPassword!"
})

message = body.get("message", "")

record(
    "UC-7",
    "TC02",
    "Incorrect password is rejected",
    "staff@umbc.edu / WrongPassword!",
    "HTTP 401 and invalid email or password message",
    f"HTTP {status}, message = {message}",
    status == 401 and "Invalid email or password" in message
)


# TC03: Logging out ends the session
call = signed_in_client("viewer@umbc.edu")

logout_status, logout_body = call("/api/logout", {})
session_status, session_body = call("/api/session")

authenticated = session_body.get("authenticated")

record(
    "UC-7",
    "TC03",
    "Logging out ends the session",
    "Sign in as Viewer, sign out, then check the session",
    "Logout succeeds and authenticated is false",
    (
        f"Logout HTTP {logout_status}; "
        f"session HTTP {session_status}; "
        f"authenticated = {authenticated}"
    ),
    logout_status == 200
    and session_status == 200
    and authenticated is False
)


# Save individual results and update the combined report.
save_results("test_login_logout.json")
