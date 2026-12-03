from rest_framework.permissions import BasePermission


ROLE_SUPER_ADMIN = "super_admin"
ROLE_TRAFFIC_CONTROL_ADMIN = "traffic_control_admin"
ROLE_TRAFFIC_OPERATIONS_OFFICER = "traffic_operations_officer"
ROLE_ROAD_SAFETY_ANALYST = "road_safety_analyst"
ROLE_DATA_SCIENTIST = "data_scientist"
ROLE_PUBLIC_USER = "public_user"

ALL_ROLE_SLUGS = [
    ROLE_SUPER_ADMIN,
    ROLE_TRAFFIC_CONTROL_ADMIN,
    ROLE_TRAFFIC_OPERATIONS_OFFICER,
    ROLE_ROAD_SAFETY_ANALYST,
    ROLE_DATA_SCIENTIST,
    ROLE_PUBLIC_USER,
]


def user_has_role(user, allowed_roles):
    if not user or not user.is_authenticated or not user.is_active:
        return False
    if user.is_superuser:
        return True
    if not user.role:
        return False
    if user.role.slug == ROLE_SUPER_ADMIN:
        return True
    return user.role.slug in allowed_roles


def user_has_permission(user, perm_code):
    if not user or not user.is_authenticated or not user.is_active:
        return False
    if user.is_superuser or (user.role and user.role.slug == ROLE_SUPER_ADMIN):
        return True
    if not user.role:
        return False
    return user.role.role_permissions.filter(permission__code=perm_code).exists()


class HasPlatformPermission(BasePermission):
    """
    Enforces action-level and module-level RBAC permission defined on view.required_permission
    or view.required_permissions_by_method.
    """

    message = "You do not have the required role permission to perform this action."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if user.is_superuser or (user.role and user.role.slug == ROLE_SUPER_ADMIN):
            return True

        method_map = getattr(view, "required_permissions_by_method", None)
        if method_map and request.method in method_map:
            perm_or_list = method_map[request.method]
            if isinstance(perm_or_list, (list, tuple)):
                return any(user_has_permission(user, p) for p in perm_or_list)
            return user_has_permission(user, perm_or_list)

        required_perm = getattr(view, "required_permission", None)
        if required_perm:
            if isinstance(required_perm, (list, tuple)):
                return any(user_has_permission(user, p) for p in required_perm)
            return user_has_permission(user, required_perm)

        required_roles = getattr(view, "required_roles", None)
        if required_roles:
            return user_has_role(user, required_roles)

        return True


class IsSuperAdmin(BasePermission):
    message = "Super Admin privileges are required."

    def has_permission(self, request, view):
        return user_has_role(request.user, [ROLE_SUPER_ADMIN])


class IsAllowedRoles(BasePermission):
    def __init__(self, *roles):
        self.roles = roles

    def has_permission(self, request, view):
        return user_has_role(request.user, self.roles)


def require_roles(*roles):
    class RoleGuard(BasePermission):
        message = f"Requires one of roles: {', '.join(roles)}."

        def has_permission(self, request, view):
            return user_has_role(request.user, roles)

    return RoleGuard
