"""Runtime diagnostic checks for database, disk artifacts, and active ML readiness."""
from django.conf import settings
from django.db import connection


def collect_platform_diagnostics() -> dict:
    db_connected = True
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        db_connected = False

    artifacts_dir = settings.ML_ARTIFACTS_DIR
    artifact_count = len(list(artifacts_dir.glob("*.joblib"))) if artifacts_dir.exists() else 0
    return {
        "database_connected": db_connected,
        "database_vendor": connection.vendor,
        "ml_artifact_files": artifact_count,
    }
