"""Preflight environment sanity helper for MySQL/SQLite deployment checks."""
import os


def get_active_db_mode() -> str:
    return os.getenv("DB_ENGINE", "sqlite").lower()
