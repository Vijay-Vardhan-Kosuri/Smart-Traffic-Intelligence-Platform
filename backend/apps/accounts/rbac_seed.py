from django.contrib.auth.models import Group
from apps.accounts.models import Role, Permission, RolePermission

PERMISSIONS_CATALOG = [
    # User & RBAC
    ("users.view", "View users", "accounts", "view"),
    ("users.manage", "Create, edit, activate/deactivate, delete users", "accounts", "manage"),
    ("roles.manage", "Create and manage roles and permissions", "accounts", "manage"),
    # Geospatial & Cities
    ("cities.view", "View cities and road segments", "geospatial", "view"),
    ("cities.manage", "Configure cities, geographical boundaries and road network", "geospatial", "manage"),
    # Traffic Intelligence
    ("traffic.view_public", "View public traffic conditions and search", "traffic", "view"),
    ("traffic.view_detailed", "View detailed corridor & segment traffic analytics", "traffic", "view"),
    ("traffic.predict", "Run traffic congestion predictions", "predictions", "predict"),
    ("forecast.view", "View peak traffic forecasts", "forecasting", "view"),
    # Accidents & Safety
    ("accidents.view_public", "View public accident-prone areas summary", "accidents", "view"),
    ("accidents.view_detailed", "View historical accident records & sensitive details", "accidents", "view"),
    ("accidents.analyze", "Run accident hotspot detection & safety analysis", "accidents", "analyze"),
    ("accidents.predict", "Run accident risk classification predictions", "predictions", "predict"),
    # Routing & Maps
    ("routes.recommend", "Generate alternative route recommendations", "routing", "recommend"),
    ("maps.view_operational", "View operational geospatial map layers", "geospatial", "view"),
    # Datasets
    ("datasets.view", "View dataset metadata and quality reports", "datasets", "view"),
    ("datasets.upload", "Upload, clean, transform and validate datasets", "datasets", "upload"),
    ("datasets.manage", "Manage and delete datasets", "datasets", "manage"),
    # ML Models
    ("ml.view", "View ML models, metrics, and training logs", "ml_models", "view"),
    ("ml.train", "Train, evaluate, compare, and submit ML models", "ml_models", "train"),
    ("ml.approve", "Approve, deploy, activate, or deactivate ML models", "ml_models", "approve"),
    # Alerts & Incidents
    ("alerts.view", "View traffic and accident alerts", "alerts", "view"),
    ("incidents.report_public", "Submit public road incident reports", "alerts", "report"),
    ("incidents.operate", "Update status, add operational notes, track resolution", "alerts", "operate"),
    ("incidents.assign", "Assign incidents to operational officers", "alerts", "assign"),
    # Reports
    ("reports.generate", "Generate and download PDF, CSV, Excel reports", "reports", "generate"),
    # Audit & System
    ("audit.view", "View system audit logs and activity monitoring", "audit", "view"),
    ("system.configure", "Configure system settings and API integrations", "system", "configure"),
]

ROLE_DEFINITIONS = [
    {
        "slug": "super_admin",
        "name": "Super Admin",
        "hierarchy_level": 1,
        "description": "Highest platform authority with unrestricted administration, RBAC, dataset, ML deployment, and audit access.",
        "permissions": [p[0] for p in PERMISSIONS_CATALOG],
    },
    {
        "slug": "traffic_control_admin",
        "name": "Traffic Control Administrator",
        "hierarchy_level": 2,
        "description": "City traffic management authority monitoring congestion, peak hours, road-segment performance, alerts, routes, and traffic reports.",
        "permissions": [
            "cities.view",
            "traffic.view_public",
            "traffic.view_detailed",
            "traffic.predict",
            "forecast.view",
            "accidents.view_public",
            "routes.recommend",
            "maps.view_operational",
            "alerts.view",
            "incidents.assign",
            "incidents.operate",
            "reports.generate",
        ],
    },
    {
        "slug": "traffic_operations_officer",
        "name": "Traffic Operations Officer",
        "hierarchy_level": 3,
        "description": "Operational traffic personnel monitoring assigned zones, congestion/accident alerts, incident updates, notes, and route suggestions.",
        "permissions": [
            "cities.view",
            "traffic.view_public",
            "traffic.view_detailed",
            "accidents.view_public",
            "routes.recommend",
            "maps.view_operational",
            "alerts.view",
            "incidents.report_public",
            "incidents.operate",
        ],
    },
    {
        "slug": "road_safety_analyst",
        "name": "Road Safety & Accident Analyst",
        "hierarchy_level": 4,
        "description": "Analyzes accident frequency, severity, hotspots, risk classifications, and generates road safety reports.",
        "permissions": [
            "cities.view",
            "traffic.view_public",
            "traffic.view_detailed",
            "accidents.view_public",
            "accidents.view_detailed",
            "accidents.analyze",
            "accidents.predict",
            "maps.view_operational",
            "alerts.view",
            "reports.generate",
        ],
    },
    {
        "slug": "data_scientist",
        "name": "Data Scientist / ML Engineer",
        "hierarchy_level": 5,
        "description": "Uploads datasets, performs cleaning/feature engineering, trains/evaluates ML models, and submits models for Super Admin approval.",
        "permissions": [
            "cities.view",
            "traffic.view_public",
            "traffic.view_detailed",
            "traffic.predict",
            "forecast.view",
            "accidents.view_public",
            "accidents.view_detailed",
            "accidents.analyze",
            "accidents.predict",
            "maps.view_operational",
            "datasets.view",
            "datasets.upload",
            "ml.view",
            "ml.train",
            "reports.generate",
        ],
    },
    {
        "slug": "public_user",
        "name": "Public User / Citizen",
        "hierarchy_level": 6,
        "description": "Public citizen access to view traffic conditions, predicted congestion, peak hours, public accident-prone zones, routes, and report incidents.",
        "permissions": [
            "cities.view",
            "traffic.view_public",
            "traffic.predict",
            "forecast.view",
            "accidents.view_public",
            "routes.recommend",
            "alerts.view",
            "incidents.report_public",
        ],
    },
]


def sync_rbac_roles_and_permissions():
    perm_objs = {}
    for code, name, module, action in PERMISSIONS_CATALOG:
        perm, _ = Permission.objects.update_or_create(
            code=code,
            defaults={"name": name, "module": module, "action": action},
        )
        perm_objs[code] = perm

    for role_def in ROLE_DEFINITIONS:
        role, _ = Role.objects.update_or_create(
            slug=role_def["slug"],
            defaults={
                "name": role_def["name"],
                "hierarchy_level": role_def["hierarchy_level"],
                "description": role_def["description"],
                "is_system_role": True,
            },
        )
        Group.objects.get_or_create(name=role.slug)
        desired_codes = set(role_def["permissions"])
        RolePermission.objects.filter(role=role).exclude(
            permission__code__in=desired_codes
        ).delete()
        for code in desired_codes:
            RolePermission.objects.get_or_create(role=role, permission=perm_objs[code])
