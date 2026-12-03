"""Role hierarchy and account safety validators for RBAC operations."""
from apps.core.permissions import ALL_ROLE_SLUGS


def validate_role_slug(slug: str) -> bool:
    return slug in ALL_ROLE_SLUGS


def can_modify_target_user(actor, target_user) -> tuple[bool, str]:
    if actor.id == target_user.id:
        return False, "Cannot deactivate or delete your own active administrative session."
    if not (actor.is_superuser or (actor.role and actor.role.slug == "super_admin")):
        return False, "Only Super Admin accounts can modify other platform users."
    return True, ""
