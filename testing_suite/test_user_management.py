
import time

from test_helpers import (
    api_client,
    signed_in_client,
    record,
    save_results,
    PASSWORD,
    begin_feature
)


# Print the feature heading.
begin_feature("USER MANAGEMENT")


suffix = str(int(time.time() * 1000))


# --------------------------------------------------
# TC07: Admin approves a Pending request as Contributor
# --------------------------------------------------

pending_email = f"approve{suffix}@umbc.edu"
admin = signed_in_client("staff@umbc.edu")

# First, create a Pending access request.
request_call = api_client()

request_status, request_body = request_call(
    "/api/request-access",
    {
        "email": pending_email,
        "name": "Approval Test User",
        "unit": "Pride Center",
        "password": "abcdefgh",
        "title": ""
    }
)

# Admin approves the request and assigns the Contributor role.
update_status, update_body = admin(
    "/api/users/update",
    {
        "email": pending_email,
        "role": "Contributor",
        "unit": "Pride Center"
    }
)

# Verify that the approved user can now sign in.
login_call = api_client()

login_status, login_body = login_call(
    "/api/login",
    {
        "email": pending_email,
        "password": "abcdefgh"
    }
)

assigned_role = login_body.get("user", {}).get("role")

record(
    "UC-9",
    "TC07",
    "Admin approves a pending user as Contributor",
    f"Approve {pending_email} as Contributor in Pride Center",
    "Request accepted; approval succeeds; user can sign in as Contributor",
    (
        f"Request HTTP {request_status}; "
        f"approval HTTP {update_status}; "
        f"login HTTP {login_status}; "
        f"role = {assigned_role}"
    ),
    request_status == 200
    and update_status == 200
    and login_status == 200
    and assigned_role == "Contributor"
)


# --------------------------------------------------
# TC08: Admin adds and deletes another user
# --------------------------------------------------

delete_email = f"delete{suffix}@umbc.edu"

admin = signed_in_client("staff@umbc.edu")

# Add a temporary Admin account.
add_status, add_body = admin(
    "/api/users/add",
    {
        "email": delete_email,
        "name": "Temporary Admin",
        "role": "Admin"
    }
)

# Delete the temporary account.
delete_status, delete_body = admin(
    "/api/users/delete",
    {
        "email": delete_email
    }
)

# Verify that the deleted account cannot sign in.
login_call = api_client()

login_status, login_body = login_call(
    "/api/login",
    {
        "email": delete_email,
        "password": PASSWORD
    }
)

record(
    "UC-9",
    "TC08",
    "Admin adds and deletes another user",
    f"Add and then delete {delete_email}",
    "User deletion succeeds and deleted account cannot sign in",
    (
        f"Add HTTP {add_status}; "
        f"delete HTTP {delete_status}; "
        f"login after deletion HTTP {login_status}"
    ),
    add_status == 200
    and delete_status == 200
    and login_status == 401
)


# --------------------------------------------------
# TC09: Contributor cannot add another user
# --------------------------------------------------

contributor = signed_in_client("care@umbc.edu")

status, body = contributor(
    "/api/users/add",
    {
        "email": f"blocked{suffix}@umbc.edu",
        "name": "Unauthorized User",
        "role": "Viewer"
    }
)

message = body.get("message", "")

record(
    "UC-9",
    "TC09",
    "Contributor cannot add users",
    "care@umbc.edu attempts to add a Viewer",
    "HTTP 403; only an Admin can manage users",
    f"HTTP {status}, message = {message}",
    status == 403
)


# Save individual results and update the combined report.
save_results("test_user_management.json")
