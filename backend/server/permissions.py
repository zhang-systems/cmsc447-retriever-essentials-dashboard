ROLE_PERMISSIONS = {
    "Admin": {"view", "upload", "manage_users", "view_audit"},
    "Contributor": {"view", "upload"},
    "Viewer": {"view"}
}

def has_permission(user, permission):
    if not user:
        return False
    return permission in ROLE_PERMISSIONS.get(user.get("role"), set())

def require_permission(user, permission):
    if not has_permission(user, permission):
        raise PermissionError("You do not have permission for this action.")
    return True
