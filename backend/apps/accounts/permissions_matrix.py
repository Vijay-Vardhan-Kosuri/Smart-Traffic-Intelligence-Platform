"""Structured helper exporting the 6-role RBAC permission matrix for API inspection."""
from apps.accounts.rbac_seed import ROLE_DEFINITIONS, PERMISSIONS_CATALOG


def get_rbac_matrix_summary() -> dict:
    return {
        "total_permissions": len(PERMISSIONS_CATALOG),
        "roles": [
            {
                "slug": r["slug"],
                "name": r["name"],
                "hierarchy_level": r["hierarchy_level"],
                "permission_count": len(r["permissions"]),
            }
            for r in ROLE_DEFINITIONS
        ],
    }
